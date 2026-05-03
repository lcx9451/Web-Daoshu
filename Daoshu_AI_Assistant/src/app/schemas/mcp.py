from typing import Dict, Optional
from pydantic import BaseModel, Field


class MCPConfigItem(BaseModel):
    server_name: str = Field(..., description="MCP服务器名称")
    transport: str = Field(default="http", description="传输类型")
    url: str = Field(..., description="MCP服务器地址")
    api_key: str = Field(..., description="API密钥")
    extra_headers: Optional[Dict[str, str]] = Field(default=None, description="自定义请求头")


class MCPValidateRequest(BaseModel):
    server_name: str = Field(..., description="MCP服务器名称")
    transport: str = Field(default="http", description="传输类型")
    url: str = Field(..., description="MCP服务器地址")
    api_key: Optional[str] = Field(default="", description="API密钥")
    extra_headers: Optional[Dict[str, str]] = Field(default=None, description="自定义请求头")


class AgentRunRequest(BaseModel):
    user_query: str = Field(..., description="用户查询")
