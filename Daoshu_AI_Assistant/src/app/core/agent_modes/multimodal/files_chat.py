"""
文档RAG聊天模块
企业级优化版本
"""
import os
import uuid
from pathlib import Path
from typing import AsyncGenerator, Dict, Any

# 设置 unstructured 使用中文模型，阻止自动下载英文模型
os.environ["SPACY_MODEL"] = "zh_core_web_sm"
from langchain.agents import create_agent
from langchain_chroma import Chroma
from langchain_community.document_loaders import (
    PyPDFLoader, Docx2txtLoader, TextLoader, CSVLoader,
    JSONLoader, UnstructuredHTMLLoader, UnstructuredMarkdownLoader
)
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import settings
from app.core import create_model_instance, create_embedding_instance
from app.core.components import get_postgres_checkpointer, get_postgres_store, get_redis_cache
from app.core.middleware import trim_messages
from app.schemas import CustomAgentState
from app.utils import StreamProcessor
from app.utils import get_logger
from .config import (
    RAG_CONFIG,
    RAGFileConfig,
    RAG_SYSTEM_PROMPT,
    CHINESE_SEPARATORS
)
from .utils import (
    DocumentProcessingError,
    get_file_format_from_path,
    format_document_context,
    safe_delete_file
)

try:
    import spacy

    spacy.load("zh_core_web_sm")
except Exception:
    import warnings

    warnings.warn(
        "未找到中文 spaCy 模型 zh_core_web_sm，请运行: python -m spacy download zh_core_web_sm"
    )

logger = get_logger(__name__)

# ====================== 向量存储初始化（单例） ======================
try:
    embeddings = create_embedding_instance(
        provider="dashscope",
        model=settings.EMBEDDING_MODEL,
        dashscope_api_key=settings.EMBEDDING_API_KEY
    )
    vector_store = Chroma(
        embedding_function=embeddings,
        persist_directory=str(RAGFileConfig.EMBEDDINGS_DB_DIR)
    )
    logger.info("✅ 向量存储初始化成功")
except Exception as e:
    logger.error(f"❌ 向量存储初始化失败: {e}")
    vector_store = None


# ====================== 文档加载器工具 ======================
def get_loader_for_format(file_format: str, file_path: str):
    """根据文件格式获取对应加载器"""
    loaders = {
        'pdf': PyPDFLoader,
        'docx': Docx2txtLoader,
        'txt': TextLoader,
        'csv': CSVLoader,
        'json': JSONLoader,
        'html': UnstructuredHTMLLoader,
        'md': UnstructuredMarkdownLoader,
        'markdown': UnstructuredMarkdownLoader
    }
    if file_format not in loaders:
        raise DocumentProcessingError(
            f"不支持的文件格式: {file_format}，支持格式：{list(loaders.keys())}"
        )

    if file_format == 'json':
        return JSONLoader(
            file_path=file_path,
            text_content=True,
            jq_schema='.'
        )

    # 对于 unstructured 加载器（HTML/Markdown），设置中文语言
    if file_format in ['html', 'md', 'markdown']:
        try:
            return loaders[file_format](file_path, language="zh")
        except TypeError:
            pass

    # 其他加载器直接使用
    return loaders[file_format](file_path)


def safe_flatten(items):
    """安全展平嵌套列表"""
    result = []
    for item in items:
        if isinstance(item, list):
            result.extend(safe_flatten(item))
        elif isinstance(item, Document):
            result.append(item)
    return result


def get_chinese_text_splitter():
    """中文文档专属智能分割器"""
    return RecursiveCharacterTextSplitter(
        chunk_size=RAGFileConfig.CHUNK_SIZE,
        chunk_overlap=RAGFileConfig.CHUNK_OVERLAP,
        separators=CHINESE_SEPARATORS,
        strip_whitespace=True,
        keep_separator=True
    )


# ====================== 文档处理核心函数 ======================
async def process_local_document(file_path: str, file_format: str) -> bool:
    """
    本地文档处理：加载→分割→入库
    """
    if not vector_store:
        raise DocumentProcessingError("向量存储未初始化")

    try:
        # 清空历史向量数据
        all_ids = vector_store.get()["ids"]
        if all_ids:
            vector_store.delete(ids=all_ids)
            logger.debug(f"已清空 {len(all_ids)} 个历史向量")

        loader = get_loader_for_format(file_format, file_path)
        logger.info(f"📄 正在加载文档...")
        docs = loader.load()
        docs = safe_flatten(docs)

        if not docs:
            logger.warning("⚠️ 文档内容为空")
            return False

        logger.info(f"✅ 文档加载完成，共{len(docs)}个文档")

        splitter = get_chinese_text_splitter()
        split_docs = splitter.split_documents(docs)
        vector_store.add_documents(split_docs)

        logger.info(f"✅ 文档处理完成：{file_path}，共生成{len(split_docs)}个文本块")
        return True

    except Exception as e:
        logger.error(f"❌ 文档处理失败：{str(e)}", exc_info=True)
        raise DocumentProcessingError(f"文档处理失败: {str(e)}") from e


async def retrieve_document_context(question: str) -> str:
    """异步检索文档上下文"""
    if not vector_store:
        return "向量存储未初始化"

    try:
        retriever = vector_store.as_retriever(search_kwargs={"k": RAGFileConfig.RETRIEVE_K})
        docs = await retriever.ainvoke(question)

        if not isinstance(docs, list):
            docs = [docs]

        logger.debug(f"🔍 检索到{len(docs)}个相关文档片段")
        return format_document_context(docs) if docs else "未找到任何相关文档内容"

    except Exception as e:
        logger.error(f"检索文档失败：{str(e)}")
        return "文档检索异常"


# ====================== 核心对话函数 ======================
async def files_tongyi(
        model: str,
        api_key: str,
        thread_id: str,
        user_id: str,
        question: str,
        file_path: str | Path
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    文档RAG聊天核心函数
    """
    processor = StreamProcessor()
    temp_file_path = str(file_path)
    checkpointer = await get_postgres_checkpointer()
    store = await get_postgres_store()
    cache = await get_redis_cache()

    try:
        # 1. 获取并校验文件格式
        file_format = get_file_format_from_path(temp_file_path)
        supported_formats = list(RAGFileConfig.SUPPORTED_FORMATS.keys())
        if file_format not in supported_formats:
            raise DocumentProcessingError(f"不支持格式：{file_format}，支持：{supported_formats}")

        logger.debug(f"✅ 识别格式：{file_format}，路径：{temp_file_path}")

        # 2. 处理文档
        await process_local_document(temp_file_path, file_format)

        # 3. 检索上下文
        context = await retrieve_document_context(question)

        # 4. 初始化模型
        rag_model = create_model_instance(
            model=model,
            provider=RAG_CONFIG.provider,
            streaming=RAG_CONFIG.streaming,
            api_key=api_key,
            model_kwargs={"incremental_output": True}
        )

        # 5. 创建智能体
        agent = create_agent(
            model=rag_model,
            name=RAG_CONFIG.agent_name,
            system_prompt=RAG_SYSTEM_PROMPT,
            middleware=[trim_messages],
            state_schema=CustomAgentState,
            checkpointer=checkpointer,
            store=store,
            cache=cache
        )

        # 使用随机的 thread_id 来避免历史记录中的特殊消息问题
        safe_thread_id = f"{thread_id}_{uuid.uuid4().hex[:8]}"

        # 6. 准备输入
        final_input = f"文档参考内容：\n{context}\n\n用户问题：{question}"
        inputs = {"messages": [{"role": "user", "content": final_input}]}
        run_config = {"configurable": {"thread_id": safe_thread_id}}
        run_context = {"user_id": user_id}

        # 7. 流式输出
        async for chunk in agent.astream(
                input=inputs,
                stream_mode=["messages"],
                config=run_config,
                context=run_context
        ):
            async for msg in processor.rag_process_chunk(chunk):
                yield msg

    except DocumentProcessingError as e:
        logger.error(f"文档处理异常: {e}")
        yield {"type": "error", "content": f"处理失败：{str(e)[:150]}"}
    except Exception as e:
        raw_error = str(e)
        logger.error(f"RAG聊天异常: {raw_error}", exc_info=True)
        yield {"type": "error", "content": f"处理失败：{raw_error[:150]}"}
    finally:
        # 安全删除临时文件
        if safe_delete_file(temp_file_path):
            logger.debug(f"已清理临时文件: {temp_file_path}")


if __name__ == "__main__":
    import asyncio
    from app.config import settings


    async def main():
        thread_id = "rag_test_001"
        user_id = "user_10201"
        model = "qwen2.5-32b-instruct"
        api_key = settings.MODEL_API_KEY

        test_file_path = Path(__file__).parent.parent.parent.parent.parent / "1.md"
        question = "文档说了啥？"

        print("\n🤖 AI正在回答：")
        async for data in files_tongyi(
                model=model,
                api_key=api_key,
                thread_id=thread_id,
                user_id=user_id,
                question=question,
                file_path=test_file_path
        ):
            print(f"\n✅ 输出: {data}")


    try:
        asyncio.run(main())
    except Exception as e:
        print(f"主程序运行失败：{str(e)}")
