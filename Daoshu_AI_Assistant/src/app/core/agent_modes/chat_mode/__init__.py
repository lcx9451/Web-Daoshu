"""
聊天模式模块包
提供三种聊天模式的统一接口
"""
from .base import AgentExecutionError, BaseChatMode, ChatModeError, ModelCreationError, get_current_time_str
from .config import (
    AGENT_CONFIGS,
    DEEP_MODE_CONFIG,
    EXPERT_AGENT_SYSTEM_PROMPTS,
    EXPERT_MODE_CONFIG,
    FAST_MODE_CONFIG,
    FULL_TOOLS,
    LIGHTWEIGHT_TOOLS,
    NO_TOOLS,
    SYSTEM_PROMPTS,
    AgentConfig,
    ChatModeConfig,
    ExpertAgentPrompts,
)
from .expert_chat import ExpertChatMode, expert_mode_stream
from .fast_chat import FastChatMode, fast_chat_tongyi
from .reasoning_chat import DeepChatMode, deep_chat_tongyi


__all__ = [
    # 聊天模式
    "AGENT_CONFIGS",
    "DEEP_MODE_CONFIG",
    "EXPERT_AGENT_SYSTEM_PROMPTS",
    "EXPERT_MODE_CONFIG",
    "FAST_MODE_CONFIG",
    "FULL_TOOLS",
    "LIGHTWEIGHT_TOOLS",
    "NO_TOOLS",
    "SYSTEM_PROMPTS",
    "AgentConfig",
    "AgentExecutionError",
    "BaseChatMode",
    "ChatModeConfig",
    "ChatModeError",
    "DeepChatMode",
    "ExpertAgentPrompts",
    "ExpertChatMode",
    "FastChatMode",
    "ModelCreationError",
    "deep_chat_tongyi",
    "expert_mode_stream",
    "fast_chat_tongyi",
    "get_current_time_str",
]
