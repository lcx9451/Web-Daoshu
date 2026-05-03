"""
用户 Schema 模块
============

定义用户相关的数据验证和序列化
"""

from pydantic import BaseModel, EmailStr, Field, ConfigDict
from datetime import datetime
from typing import Optional


class UserBase(BaseModel):
    """
    用户基础 Schema
    """
    email: EmailStr = Field(..., description="用户邮箱")
    username: str = Field(..., min_length=2, max_length=50, description="用户名")


class UserCreate(UserBase):
    """
    用户创建 Schema
    """
    password: str = Field(..., min_length=6, max_length=128, description="用户密码")


class UserUpdate(BaseModel):
    """
    用户更新 Schema
    """
    email: Optional[EmailStr] = Field(None, description="用户邮箱")
    username: Optional[str] = Field(None, min_length=2, max_length=50, description="用户名")
    password: Optional[str] = Field(None, min_length=6, max_length=128, description="用户密码")


class UserResponse(UserBase):
    """
    用户响应 Schema
    """
    id: int = Field(..., description="用户 ID")
    is_active: bool = Field(..., description="是否激活")
    is_superuser: bool = Field(..., description="是否超级管理员")
    last_login: Optional[datetime] = Field(None, description="最后登录时间")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")

    model_config = ConfigDict(from_attributes=True)


class UserStats(BaseModel):
    """
    用户统计 Schema
    """
    knowledge_base_count: int = Field(..., description="知识库数量")
    mcp_config_count: int = Field(..., description="MCP 配置数量")


class UserDetailResponse(UserResponse):
    """
    用户详细信息响应 Schema
    """
    stats: UserStats = Field(..., description="用户统计数据")

    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    """
    登录请求 Schema
    """
    email: EmailStr = Field(..., description="用户邮箱")
    password: str = Field(..., min_length=6, description="用户密码")


class TokenResponse(BaseModel):
    """
    Token 响应 Schema
    """
    access_token: str = Field(..., description="访问令牌")
    token_type: str = Field("bearer", description="令牌类型")
