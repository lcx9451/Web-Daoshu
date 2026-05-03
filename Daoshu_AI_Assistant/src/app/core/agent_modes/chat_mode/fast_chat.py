"""
快速聊天模式模块 - 简洁高效的快速响应
"""
from collections.abc import AsyncGenerator
from typing import Any

from .base import BaseChatMode
from .config import FAST_MODE_CONFIG, LIGHTWEIGHT_TOOLS, SYSTEM_PROMPTS


class FastChatMode(BaseChatMode):
    """快速聊天模式实现类"""

    def __init__(self) -> None:
        super().__init__(config=FAST_MODE_CONFIG, tools=LIGHTWEIGHT_TOOLS)

    def get_system_prompt(self, **kwargs) -> str:
        """获取快速模式的系统提示词"""
        return SYSTEM_PROMPTS["fast"]


async def fast_chat_tongyi(
        model: str,
        api_key: str,
        thread_id: str,
        user_id: str,
        question: str,
) -> AsyncGenerator[dict[str, Any], None]:
    """
    快速聊天模式对外接口

    Args:
        model: 模型名称
        api_key: API 密钥
        thread_id: 对话线程ID
        user_id: 用户ID
        question: 用户问题

    Yields:
        响应字典
    """
    mode = FastChatMode()
    async for msg in mode.chat(model, api_key, thread_id, user_id, question):
        yield msg
