from typing import Optional, List, Dict, Any, TypedDict

from langchain_core.messages import BaseMessage
from pydantic import BaseModel, Field, ConfigDict, field_validator


class ModelConfigBase(BaseModel):
    """模型配置基础模型（复用基类）"""
    model_provider: Optional[str] = Field(None, description="模型提供商（如openai/anthropic/local）")
    model_name: Optional[str] = Field(None, description="模型名称（如qwen3-max/llama3）")
    model_api_key: Optional[str] = Field(None, description="模型API密钥")
    model_base_url: Optional[str] = Field(None, description="模型API基础URL")

    model_config = ConfigDict(
        populate_by_name=True,  # 允许通过字段名或别名赋值
        from_attributes=True,  # 支持从 ORM 对象等属性映射数据源读取数据
        str_strip_whitespace=True,  # 自动去除字符串首尾空格
    )


class ModelTemperatureUpdate(BaseModel):
    """单独更新温度的验证模型（核心拆分点）"""
    model_temperature: float = Field(..., ge=0.0, le=1.0, description="模型温度值，范围0.0-1.0")

    @field_validator("model_temperature")
    def validate_temperature_precision(cls, v):
        """额外验证：保留两位小数，避免无效精度"""
        return round(v, 2)


class ModelConfigResponse(BaseModel):
    """配置响应模型（脱敏）"""
    model_provider: str
    model_name: str
    model_base_url: str
    model_api_key: Optional[str] = None  # 敏感信息完全脱敏
    model_temperature: float


class AgentContext(BaseModel):
    customer_id: str = Field(default="test666", description="客户ID")
    customer_name: str = Field(default="张三", description="客户姓名")
    language: str = Field(default="zh", description="语言")
    input: str = Field(description="用户输入")
    output: str | None = Field(default=None)
    agent_name: str | None = Field(default=None)
    history: List[Dict[str, Any]] = Field(default_factory=list)
    error: str | None = Field(default=None)

class CustomAgentState(TypedDict):
    messages: list[BaseMessage]
    user_id: str

# ===================== 新增：向量模型配置Schema =====================
class EmbeddingConfigBase(BaseModel):
    embedding_provider: Optional[str] = None
    embedding_model: Optional[str] = None
    embedding_api_key: Optional[str] = None

class EmbeddingConfigResponse(BaseModel):
    embedding_provider: Optional[str] = None
    embedding_model: Optional[str] = None
    embedding_api_key: Optional[str] = None

# ===================== 新增：多模态模型配置Schema =====================
class MultimodalConfigBase(BaseModel):
    qwen_images_base_url: Optional[str] = None
    qwen_api_key: Optional[str] = None
    llm_model: Optional[str] = None
    deep_model: Optional[str] = None
    expert_model: Optional[str] = None
    img_model: Optional[str] = None
    vl_model: Optional[str] = None
    qwen_images_model: Optional[str] = None
    wan_images_model: Optional[str] = None
    wan_videos_model: Optional[str] = None
    qwen_tts_model: Optional[str] = None

class MultimodalConfigResponse(MultimodalConfigBase):
    pass

# ===================== 新增：搜索工具API配置Schema =====================
class SearchConfigBase(BaseModel):
    tavily_api_key: Optional[str] = None
    qianfan_api_key: Optional[str] = None

class SearchConfigResponse(BaseModel):
    tavily_api_key: Optional[str] = None
    qianfan_api_key: Optional[str] = None

# ===================== 新增：邮箱配置Schema =====================
class EmailConfigBase(BaseModel):
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    email_from: Optional[str] = None

class EmailConfigResponse(BaseModel):
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None  # 会脱敏
    email_from: Optional[str] = None
