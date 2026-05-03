"""
深度思考聊天模式模块 - 推理严谨的深度响应
"""
from collections.abc import AsyncGenerator
from typing import Any

from .base import BaseChatMode, get_current_time_str
from .config import DEEP_MODE_CONFIG, FULL_TOOLS, SYSTEM_PROMPTS


class DeepChatMode(BaseChatMode):
    """深度思考聊天模式实现类"""

    def __init__(self) -> None:
        super().__init__(config=DEEP_MODE_CONFIG, tools=FULL_TOOLS)

    def get_system_prompt(self, **kwargs) -> str:
        """获取深度思考模式的系统提示词"""
        current_time = kwargs.get("current_time", get_current_time_str())
        return SYSTEM_PROMPTS["deep"].format(current_time=current_time)

    async def chat(
            self,
            model: str,
            api_key: str,
            thread_id: str,
            user_id: str,
            question: str,
            **kwargs,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """重写聊天方法，注入当前时间"""
        kwargs["current_time"] = get_current_time_str()
        async for msg in super().chat(model, api_key, thread_id, user_id, question, **kwargs):
            yield msg


async def deep_chat_tongyi(
        model: str,
        api_key: str,
        thread_id: str,
        user_id: str,
        question: str,
) -> AsyncGenerator[dict[str, Any], None]:
    """
    深度思考聊天模式对外接口

    Args:
        model: 模型名称
        api_key: API 密钥
        thread_id: 对话线程ID
        user_id: 用户ID
        question: 用户问题

    Yields:
        响应字典
    """
    mode = DeepChatMode()
    async for msg in mode.chat(model, api_key, thread_id, user_id, question):
        yield msg
