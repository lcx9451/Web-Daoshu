"""
语音聊天 Schema
=============

定义语音聊天相关的请求和响应模型
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from enum import Enum


class VoiceType(str, Enum):
    """
    语音类型枚举
    """
    ZHIXIAOBAI = "zhixiaobai-v3"
    ZHIMAI = "zhimai-v3"
    ZHIXIAOMENG = "zhixiaomeng-v3"
    ZHIXIAOLUAN = "zhixiaoluan-v3"
    ZHIXIAOYA = "zhixiaoya-v3"
    ZHIXIAOYI = "zhixiaoyi-v3"


class VoiceChatTextRequest(BaseModel):
    """
    语音聊天文本请求
    """
    query: str = Field(..., description="用户的文本查询")
    thread_id: Optional[str] = Field(None, description="对话线程ID，用于保持上下文")
    return_audio: bool = Field(True, description="是否返回合成的语音")
    voice: Optional[VoiceType] = Field(None, description="合成语音的音色")
    speed: Optional[float] = Field(None, description="语速 0.5-2.0")
    volume: Optional[float] = Field(None, description="音量 0.1-1.0")


class VoiceChatResponse(BaseModel):
    """
    语音聊天响应
    """
    type: str = Field(..., description="消息类型: status, asr, llm, tts, error")
    status: Optional[str] = Field(None, description="状态: listening, thinking, speaking, done")
    message: Optional[str] = Field(None, description="状态消息")
    text: Optional[str] = Field(None, description="文本内容")
    audio_path: Optional[str] = Field(None, description="音频文件路径")
    is_complete: Optional[bool] = Field(None, description="LLM输出是否完成")
    voice: Optional[str] = Field(None, description="使用的音色")
