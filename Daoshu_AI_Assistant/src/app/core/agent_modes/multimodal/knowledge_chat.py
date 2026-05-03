"""
知识库聊天模块
基于知识库进行RAG问答
"""
from typing import AsyncGenerator, Dict, Any, Optional

from app.core import create_model_instance
from app.core.components import get_vector_store
from app.utils import get_logger
from .config import (
    KNOWLEDGE_CHAT_CONFIG,
    KNOWLEDGE_SYSTEM_PROMPT
)

logger = get_logger(__name__)


class KnowledgeChatError(Exception):
    """知识库聊天异常"""
    pass


def format_knowledge_context(search_results: list) -> str:
    """
    格式化知识库检索结果为上下文
    
    Args:
        search_results: 向量检索结果列表
        
    Returns:
        格式化的上下文字符串
    """
    if not search_results:
        return "未检索到相关知识库内容"

    context_parts = []
    for idx, result in enumerate(search_results, 1):
        content = result.get("content", "")
        metadata = result.get("metadata", {})
        doc_name = metadata.get("document_name", f"文档{idx}")
        relevance = result.get("score", 0.0)

        context_parts.append(
            f"[来源{idx}] {doc_name}\n"
            f"相关度: {relevance:.2f}\n"
            f"内容片段:\n{content}\n"
        )

    return "\n" + "\n---\n".join(context_parts)


async def retrieve_knowledge_context(
        question: str,
        knowledge_base_id: int,
        top_k: int = 5,
        document_ids: Optional[list] = None
) -> tuple[str, list]:
    """
    检索知识库上下文
    
    Args:
        question: 用户问题
        knowledge_base_id: 知识库ID
        top_k: 返回结果数量
        document_ids: 限制检索的文档ID列表
        
    Returns:
        (格式化的上下文字符串, 原始检索结果列表)
    """
    try:
        vector_store = get_vector_store()

        # 执行检索
        search_results = await vector_store.similarity_search(
            knowledge_base_id=str(knowledge_base_id),
            query=question,
            k=top_k
        )

        # 格式化上下文
        context = format_knowledge_context(search_results)
        logger.info(f"🔍 知识库检索完成，找到 {len(search_results)} 个相关片段")

        return context, search_results

    except Exception as e:
        logger.error(f"知识库检索失败: {e}", exc_info=True)
        return f"知识库检索异常: {str(e)}", []


async def knowledge_chat_tongyi(
        model: str,
        api_key: str,
        thread_id: str,
        user_id: str,
        question: str,
        knowledge_base_id: int,
        document_ids: Optional[list] = None,
        top_k: int = 5,
        temperature: float = 0.7
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    知识库聊天核心函数
    
    Args:
        model: 模型名称
        api_key: API密钥
        thread_id: 对话线程ID
        user_id: 用户ID
        question: 用户问题
        knowledge_base_id: 知识库ID
        document_ids: 限制使用的文档ID列表
        top_k: 检索结果数量
        temperature: 模型温度
        
    Yields:
        流式响应字典
    """
    try:
        # 1. 验证知识库ID
        if not knowledge_base_id:
            raise KnowledgeChatError("请指定知识库ID")

        # 2. 检索知识库
        context, search_results = await retrieve_knowledge_context(
            question=question,
            knowledge_base_id=knowledge_base_id,
            top_k=top_k,
            document_ids=document_ids
        )

        logger.debug(f"知识库检索上下文长度: {len(context)} 字符")

        # 3. 初始化模型 - 使用create_model_instance
        chat_model = create_model_instance(
            model=model,
            provider=KNOWLEDGE_CHAT_CONFIG.provider,
            temperature=temperature,
            streaming=KNOWLEDGE_CHAT_CONFIG.streaming,
            api_key=api_key,
            model_kwargs={"incremental_output": True}
        )

        # 4. 准备输入 - 整合知识库上下文
        final_input = (
            f"{KNOWLEDGE_SYSTEM_PROMPT}\n\n"
            f"以下是知识库中的相关内容：\n{context}\n\n"
            f"请根据以上知识库内容回答问题：{question}"
        )

        # 5. 流式输出 - 直接从模型获取
        from langchain_core.messages import HumanMessage
        
        async for chunk in chat_model.astream([HumanMessage(content=final_input)]):
            if chunk.content:
                yield {"type": "content", "content": chunk.content}

        # 6. 输出来源信息
        if search_results:
            sources_list = [
                {
                    "document_name": r.get("metadata", {}).get("document_name", ""),
                    "relevance_score": r.get("score", 0.0)
                }
                for r in search_results
            ]
            yield {
                "type": "sources",
                "content": sources_list,
                "mode": "knowledge_chat"
            }

    except KnowledgeChatError as e:
        logger.error(f"知识库聊天异常: {e}")
        yield {"type": "error", "content": f"处理失败：{str(e)}", "mode": "knowledge_chat"}
    except Exception as e:
        raw_error = str(e)
        logger.error(f"知识库聊天异常: {raw_error}", exc_info=True)
        yield {"type": "error", "content": f"处理失败：{raw_error[:150]}", "mode": "knowledge_chat"}


async def quick_knowledge_search(
        question: str,
        knowledge_base_id: int,
        top_k: int = 3
) -> Dict[str, Any]:
    """
    快速知识库检索（不调用LLM，仅返回检索结果）
    
    Args:
        question: 搜索问题
        knowledge_base_id: 知识库ID
        top_k: 返回结果数量
        
    Returns:
        检索结果字典
    """
    try:
        _, search_results = await retrieve_knowledge_context(
            question=question,
            knowledge_base_id=knowledge_base_id,
            top_k=top_k
        )

        return {
            "success": True,
            "question": question,
            "total_results": len(search_results),
            "results": search_results
        }
    except Exception as e:
        logger.error(f"快速检索失败: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e),
            "results": []
        }


if __name__ == "__main__":
    import asyncio
    from app.config import settings


    async def main():
        """测试知识库聊天"""
        thread_id = "knowledge_test_001"
        user_id = "user_10201"
        model = "qwen2.5-72b-instruct"
        api_key = settings.MODEL_API_KEY
        knowledge_base_id = 1
        question = "这个知识库讲了什么内容？"

        print("\n🤖 知识库测试开始：")
        print(f"问题: {question}")
        print(f"知识库ID: {knowledge_base_id}")
        print("\n" + "=" * 50)

        try:
            async for data in knowledge_chat_tongyi(
                    model=model,
                    api_key=api_key,
                    thread_id=thread_id,
                    user_id=user_id,
                    question=question,
                    knowledge_base_id=knowledge_base_id
            ):
                print(f"\n✅ 输出: {data}")
        except Exception as e:
            print(f"\n❌ 测试失败: {e}")


    try:
        asyncio.run(main())
    except Exception as e:
        print(f"主程序运行失败：{str(e)}")
