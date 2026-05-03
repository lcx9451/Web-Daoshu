"""
聊天历史记录的Schema定义
企业级实现
"""
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


# ==================== 附件Schema ====================
class AttachmentBase(BaseModel):
    """附件基础Schema"""
    type: str = Field(..., description='附件类型: image, video, audio, file')
    url: str = Field(..., description='附件URL')
    description: Optional[str] = Field(None, description='附件描述')
    filename: Optional[str] = Field(None, description='文件名')
    size: Optional[int] = Field(None, description='文件大小(字节)')


class AttachmentResponse(AttachmentBase):
    """附件响应Schema"""
    pass


# ==================== 引用来源Schema ====================
class CitationBase(BaseModel):
    """引用来源基础Schema"""
    title: str = Field(..., description='文档标题')
    content: str = Field(..., description='引用内容')
    score: float = Field(..., description='相关性得分')
    source: str = Field(..., description='来源信息')


class CitationResponse(CitationBase):
    """引用来源响应Schema"""
    pass


# ==================== MCP工具调用Schema ====================
class MCPToolCallBase(BaseModel):
    """MCP工具调用基础Schema"""
    tool: str = Field(..., description='工具名称')
    query: str = Field(..., description='查询内容')
    result: Optional[Any] = Field(None, description='工具调用结果')


class MCPToolCallResponse(MCPToolCallBase):
    """MCP工具调用响应Schema"""
    pass


# ==================== 消息Schema ====================
class MessageBase(BaseModel):
    """消息基础Schema"""
    role: str = Field(..., description='消息角色: user, assistant, system, tool')
    content: str = Field(..., description='消息内容')


class MessageCreate(MessageBase):
    """创建消息Schema"""
    attachments: Optional[List[Dict[str, Any]]] = Field(None, description='附件信息')
    prompt_tokens: Optional[int] = Field(0, description='提示词Token数量')
    completion_tokens: Optional[int] = Field(0, description='补全Token数量')
    finish_reason: Optional[str] = Field(None, description='完成原因')
    reasoning_steps: Optional[List[str]] = Field(None, description='推理步骤')
    mcp_tool_calls: Optional[List[Dict[str, Any]]] = Field(None, description='MCP工具调用记录')
    citations: Optional[List[Dict[str, Any]]] = Field(None, description='引用来源')


class MessageUpdate(BaseModel):
    """更新消息Schema"""
    content: Optional[str] = Field(None, description='消息内容')
    attachments: Optional[List[Dict[str, Any]]] = Field(None, description='附件信息')


class MessageResponse(MessageBase):
    """消息响应Schema"""
    id: int = Field(..., description='消息ID')
    chat_id: int = Field(..., description='聊天会话ID')
    attachments: Optional[List[Dict[str, Any]]] = Field(None, description='附件信息')
    prompt_tokens: int = Field(0, description='提示词Token数量')
    completion_tokens: int = Field(0, description='补全Token数量')
    finish_reason: Optional[str] = Field(None, description='完成原因')
    reasoning_steps: Optional[List[Any]] = Field(None, description='推理步骤')
    mcp_tool_calls: Optional[List[Any]] = Field(None, description='MCP工具调用记录')
    citations: Optional[List[Any]] = Field(None, description='引用来源')
    created_at: datetime = Field(..., description='创建时间')
    updated_at: datetime = Field(..., description='更新时间')

    model_config = {'from_attributes': True}


# ==================== 聊天会话Schema ====================
class ChatBase(BaseModel):
    """聊天会话基础Schema"""
    title: str = Field('新对话', description='会话标题')
    mode: str = Field('fast', description='聊天模式: fast, deep, expert')
    model_name: Optional[str] = Field(None, description='使用的模型名称')
    knowledge_base_id: Optional[int] = Field(None, description='关联的知识库ID')


class ChatCreate(ChatBase):
    """创建聊天会话Schema"""
    pass


class ChatUpdate(BaseModel):
    """更新聊天会话Schema"""
    title: Optional[str] = Field(None, description='会话标题')
    is_pinned: Optional[bool] = Field(None, description='是否置顶')
    is_archived: Optional[bool] = Field(None, description='是否归档')
    model_name: Optional[str] = Field(None, description='使用的模型名称')


class ChatResponse(ChatBase):
    """聊天会话响应Schema"""
    id: int = Field(..., description='聊天会话ID')
    user_id: int = Field(..., description='用户ID')
    is_pinned: bool = Field(False, description='是否置顶')
    is_archived: bool = Field(False, description='是否归档')
    message_count: int = Field(0, description='消息数量')
    prompt_tokens: int = Field(0, description='提示词Token数量')
    completion_tokens: int = Field(0, description='补全Token数量')
    created_at: datetime = Field(..., description='创建时间')
    updated_at: datetime = Field(..., description='更新时间')

    model_config = {'from_attributes': True}


class ChatDetailResponse(ChatResponse):
    """聊天会话详情响应Schema（包含消息列表）"""
    messages: List[MessageResponse] = Field(default_factory=list, description='消息列表')
