"""
图片视觉聊天模块
企业级优化版本
"""
import uuid
from typing import AsyncGenerator, Any, Dict, List

from langchain.agents import create_agent

from app.core import create_model_instance
from app.core.components import get_postgres_checkpointer, get_postgres_store, get_redis_cache
from app.core.middleware import trim_messages
from app.schemas import CustomAgentState
from app.utils import StreamProcessor
from app.utils import get_logger
from .config import IMAGE_VL_CONFIG, IMAGE_SYSTEM_PROMPT

logger = get_logger(__name__)


async def images_vl_tongyi(
        model: str,
        api_key: str,
        thread_id: str,
        user_id: str,
        question: List[Dict[str, Any]]
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    图片视觉聊天核心函数
    支持单图/多图 + 文本输入
    """
    processor = StreamProcessor()
    checkpointer = await get_postgres_checkpointer()
    store = await get_postgres_store()
    cache = await get_redis_cache()

    try:
        # 使用随机的 thread_id 来避免历史记录中的特殊消息问题
        # 如果用户提供了 thread_id，在后面加一个随机后缀
        safe_thread_id = f"{thread_id}_{uuid.uuid4().hex[:8]}"

        # 获取模型实例
        vl_model = create_model_instance(
            model=model,
            provider=IMAGE_VL_CONFIG.provider,
            streaming=IMAGE_VL_CONFIG.streaming,
            api_key=api_key,
            model_kwargs={"incremental_output": True}
        )

        # 创建智能体
        agent = create_agent(
            model=vl_model,
            name=IMAGE_VL_CONFIG.agent_name,
            system_prompt=IMAGE_SYSTEM_PROMPT,
            middleware=[trim_messages],
            state_schema=CustomAgentState,
            checkpointer=checkpointer,
            store=store,
            cache=cache
        )

        # 执行配置
        run_config = {"configurable": {"thread_id": safe_thread_id}}
        context = {"user_id": user_id}
        inputs = {"messages": [{"role": "user", "content": question}]}

        # 流式执行
        async for chunk in agent.astream(
                input=inputs,
                stream_mode=["updates", "messages", "custom"],
                subgraphs=True,
                version="v2",
                config=run_config,
                context=context
        ):
            async for msg in processor.vl_process_chunk(chunk):
                yield msg

    except Exception as e:
        error_str = str(e)
        if "DataInspection" in error_str:
            error_msg = "[图片解析异常] 图片格式不支持/链接无效"
            logger.warning(f"图片解析错误: {error_str}")
        else:
            error_msg = f"[系统异常] {error_str}"
            logger.error(f"图片聊天异常: {error_str}", exc_info=True)
        yield {"type": "error", "content": error_msg}


if __name__ == "__main__":
    import asyncio
    from app.config import settings


    async def main():
        thread_id = "deep_think_222"
        user_id = "user_10201"
        api_key = settings.model_api_key
        model = "qwen-vl-plus"

        question = [
            {"type": "image", "image": "https://dashscope.oss-cn-beijing.aliyuncs.com/images/dog_and_girl.jpeg"},
            {"type": "text", "text": "请描述这张图片"},
        ]

        async for data in images_vl_tongyi(
                model=model,
                api_key=api_key,
                thread_id=thread_id,
                user_id=user_id,
                question=question
        ):
            print("\ndata:", data)


    try:
        asyncio.run(main())
    except Exception as e:
        print(f"主程序运行失败：{str(e)}")
