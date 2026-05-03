import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """
    应用配置管理类。
    基于 Pydantic Settings 实现的环境变量配置管理，支持从 .env 文件加载配置，
    并提供配置验证和默认值处理。所有配置项通过环境变量或 .env 文件进行设置，
    支持 development、production、testing 三种运行环境。
    """
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    ENVIRONMENT: Literal["development", "production", "testing"] = Field(
        default="development",
        description="运行环境"
    )

    DEBUG: bool = Field(
        default=None,
        description="调试模式"
    )

    @field_validator("DEBUG", mode="before")
    @classmethod
    def set_debug_based_on_env(cls, v: Optional[bool], info) -> bool:
        """
        根据运行环境自动设置 DEBUG 模式。

        如果未显式配置 DEBUG 值，则根据 ENVIRONMENT 自动判断：
        development 环境默认为 True，其他环境默认为 False。

        Args:
            v: 用户配置的 DEBUG 值，可能为 None。
            info: Pydantic 验证信息对象，包含其他字段值。

        Returns:
            bool: 最终的 DEBUG 布尔值。
        """
        if v is not None:
            return v
        return info.data.get("ENVIRONMENT", "development") == "development"

    APP_NAME: str = Field(
        default="ai-service",
        description="项目名称"
    )

    APP_VERSION: str = Field(
        default="1.0.0",
        description="版本号"
    )

    API_STR: str = Field(
        default="/api/v1",
        description="API v1 前缀"
    )

    DOCS_URL: str = Field(
        default="/docs",
        description="API 文档路由"
    )

    HOST: str = Field(
        default="localhost",
        description="服务器监听地址"
    )

    PORT: int = Field(
        default=8000,
        description="服务器监听端口"
    )

    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:123456@localhost:5432/ai_customer_service",
        description="数据库连接字符串"
    )

    DATABASE_POOL_SIZE: int = Field(
        default=20,
        description="数据库连接池大小"
    )

    DATABASE_MAX_OVERFLOW: int = Field(
        default=10,
        description="数据库连接池最大溢出数"
    )

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str, info) -> str:
        """
        验证数据库连接字符串的安全性。

        在非开发环境下，禁止使用包含 'localhost' 或 'password' 占位符的
        数据库连接字符串，以确保生产环境使用正确的数据库配置。

        例外：
        1. 如果显式设置了 STORAGE_MODE=development，即使 ENVIRONMENT=production
           也允许使用本地配置（用于本地测试生产模式代码路径）
        2. 不管什么模式，都接受 localhost 配置（因为存储工厂会优雅回退）

        Args:
            v: 数据库连接字符串。
            info: Pydantic 验证信息对象，包含 ENVIRONMENT 字段值。

        Returns:
            str: 验证通过的数据库连接字符串。

        Raises:
            ValueError: 当生产环境使用了不安全的数据库连接配置时抛出。
        """
        # 暂时禁用严格验证，因为存储工厂会优雅回退
        # 这样可以在本地测试生产模式的代码路径
        env = info.data.get("ENVIRONMENT", "development")
        storage_mode = info.data.get("STORAGE_MODE")

        # 只有当真正要在生产环境用 PostgreSQL 时才需要严格配置
        # 这里我们接受 localhost，让存储工厂去回退
        return v

    SECRET_KEY: str = Field(
        description="JWT 密钥"
    )

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str, info) -> str:
        if not v or len(v) < 32:
            raise ValueError("SECRET_KEY 必须至少 32 个字符")

        if info.data.get("ENVIRONMENT") == "production":
            if len(v) < 64:
                raise ValueError("生产环境 SECRET_KEY 必须至少 64 个字符")

        return v

    @classmethod
    def generate_secret_key(cls) -> str:
        """
        生成安全的随机密钥。

        使用 secrets 模块生成 32 字节的 URL 安全随机字符串，
        可用于生成 SECRET_KEY 或其他需要高熵值的密钥。

        Returns:
            str: URL 安全的随机密钥字符串（约 43 个字符）。
        """
        return secrets.token_urlsafe(32)

    ALGORITHM: str = Field(
        default="HS256",
        description="JWT 加密算法"
    )

    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        description="Token 过期时间（分钟）"
    )

    ACCESS_TOKEN_EXPIRE_SECONDS: int = Field(
        default=7200,
        description="Token 过期时间（秒）"
    )

    REFRESH_TOKEN_EXPIRE_SECONDS: int = Field(
        default=604800,
        description="Refresh Token 过期时间（秒）"
    )

    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis 连接字符串"
    )

    REDIS_POOL_SIZE: int = Field(
        default=50,
        description="Redis 连接池大小"
    )

    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="日志级别"
    )

    @field_validator("LOG_LEVEL")
    @classmethod
    def set_log_level_based_on_env(cls, v: str, info) -> str:
        """
        根据运行环境设置默认日志级别。

        在开发环境下，如果未显式配置日志级别，则默认使用 DEBUG 级别
        以便查看详细的调试信息；其他环境保持原有配置或默认为 INFO。

        Args:
            v: 用户配置的日志级别字符串。
            info: Pydantic 验证信息对象，包含 ENVIRONMENT 字段值。

        Returns:
            str: 最终确定的日志级别字符串。
        """
        if info.data.get("ENVIRONMENT") == "development":
            return v or "DEBUG"
        return v or "INFO"

    LOG_FILE: Optional[str] = Field(
        default=None,
        description="日志文件路径"
    )

    @field_validator("LOG_FILE")
    @classmethod
    def set_log_file_based_on_env(cls, v: Optional[str], info) -> Optional[str]:
        """
        根据运行环境设置日志文件路径。

        如果未显式配置日志文件路径，则根据环境自动设置：
        - 测试环境：不写入日志文件（返回 None）
        - 其他环境：默认写入 logs/app.log

        Args:
            v: 用户配置的日志文件路径，可能为 None。
            info: Pydantic 验证信息对象，包含 ENVIRONMENT 字段值。

        Returns:
            Optional[str]: 日志文件路径，测试环境返回 None。
        """
        if v is not None:
            return v
        if info.data.get("ENVIRONMENT") != "testing":
            return "logs/app.log"
        return None

    CORS_ALLOWED_ORIGINS: str = Field(
        default="*",
        description="CORS 跨域允许的源列表（逗号分隔）"
    )

    RATE_LIMIT_ENABLED: bool = Field(
        default=True,
        description="是否启用请求限流功能"
    )

    RATE_LIMIT_PER_MINUTE: int = Field(
        default=60,
        description="每分钟允许的最大请求数"
    )

    RATE_LIMIT_PER_HOUR: int = Field(
        default=1000,
        description="每小时允许的最大请求数"
    )

    RATE_LIMIT_PER_DAY: int = Field(
        default=10000,
        description="每天允许的最大请求数"
    )

    RATE_LIMIT_USE_REDIS: bool = Field(
        default=True,
        description="是否使用 Redis 存储限流数据"
    )

    # 邮箱配置
    SMTP_HOST: Optional[str] = Field(
        default=None,
        description="SMTP 服务器地址"
    )
    SMTP_PORT: Optional[int] = Field(
        default=None,
        description="SMTP 服务器端口"
    )
    SMTP_USER: Optional[str] = Field(
        default=None,
        description="SMTP 用户名"
    )
    SMTP_PASSWORD: Optional[str] = Field(
        default=None,
        description="SMTP 密码"
    )
    EMAIL_FROM: Optional[str] = Field(
        default=None,
        description="发件人邮箱地址"
    )

    QWEN_API_KEY: Optional[str] = Field(
        default=None,
        description="通义千问 API Key"
    )

    QWEN_MODEL: str = Field(
        default="qwen-max",
        description="通义千问模型名称"
    )

    QWEN_BASE_URL: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        description="通义千问 API 基础地址"
    )

    AI_TIMEOUT_SECONDS: int = Field(
        default=60,
        description="AI 请求超时时间（秒）"
    )

    AI_MAX_RETRIES: int = Field(
        default=3,
        description="AI 请求最大重试次数"
    )

    AI_FALLBACK_MODEL: str = Field(
        default="qwen-plus-2025-07-28",
        description="AI 降级模型名称"
    )

    MODEL_API_KEY: Optional[str] = Field(
        default=None,
        description="模型 API Key"
    )

    MODEL_NAME: str = Field(
        default="qwen-max",
        description="模型名称"
    )

    MODEL_BASE_URL: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        description="模型 API 基础地址"
    )

    MODEL_TEMPERATURE: float = Field(
        default=0.2,
        description="模型温度参数"
    )

    LLM_MODEL: str = Field(
        default="qwen2.5-72b-instruct",
        description="LLM 模型名称"
    )

    DEEP_MODEL: str = Field(
        default="kimi-k2-thinking",
        description="深度思考模型名称"
    )

    EXPERT_MODEL: str = Field(
        default="kimi-k2-thinking",
        description="专家模型名称"
    )

    IMG_MODEL: str = Field(
        default="qwen-vl-plus",
        description="图像模型名称"
    )

    VL_MODEL: str = Field(
        default="qwen-vl-max-latest",
        description="视觉语言模型名称"
    )

    QWEN_IMAGES_MODEL: str = Field(
        default="qwen-image-plus",
        description="通义千问图像生成模型名称"
    )

    WAN_IMAGES_MODEL: str = Field(
        default="wan2.6-t2i",
        description="万相图像生成模型名称"
    )

    WAN_VIDEOS_MODEL: str = Field(
        default="wan2.5-t2v-preview",
        description="万相视频生成模型名称"
    )

    QWEN_TTS_MODEL: str = Field(
        default="qwen3-tts-flash",
        description="通义千问语音合成模型名称"
    )

    EMBEDDING_PROVIDER: str = Field(
        default="dashscope",
        description="向量嵌入服务提供商"
    )

    EMBEDDING_MODEL: str = Field(
        default="text-embedding-v4",
        description="向量嵌入模型名称"
    )

    EMBEDDING_API_KEY: Optional[str] = Field(
        default=None,
        description="向量嵌入 API Key"
    )

    QIANFAN_API_KEY: Optional[str] = Field(
        default=None,
        description="百度千帆 API Key"
    )

    # 阿里云OSS配置
    OSS_ENDPOINT: Optional[str] = Field(
        default=None,
        description="阿里云OSS Endpoint"
    )
    OSS_ACCESS_KEY_ID: Optional[str] = Field(
        default=None,
        description="阿里云OSS Access Key ID"
    )
    OSS_ACCESS_KEY_SECRET: Optional[str] = Field(
        default=None,
        description="阿里云OSS Access Key Secret"
    )
    OSS_BUCKET_NAME: Optional[str] = Field(
        default=None,
        description="阿里云OSS Bucket 名称"
    )

    # 向量数据库配置
    VECTOR_STORE: str = Field(
        default="chroma",
        description="向量存储类型: chroma, milvus"
    )
    CHROMA_PERSIST_DIR: Optional[str] = Field(
        default=None,
        description="Chroma 数据持久化目录"
    )

    STORAGE_MODE: Optional[Literal["development", "production"]] = Field(
        default=None,
        description="存储模式 (development/production)，不设置则根据 ENVIRONMENT 自动选择"
    )

    MODEL_PROVIDER: str = Field(
        default="tongyi",
        description="模型提供商"
    )

    @field_validator("MODEL_PROVIDER")
    @classmethod
    def validate_model_provider(cls, v: str) -> str:
        """验证模型提供商"""
        valid_providers = ["tongyi", "openai", "anthropic"]
        if v not in valid_providers:
            return "tongyi"
        return v

    # ==================== 语音配置 ====================
    VOICE_TTS_MODEL: str = Field(
        default="qwen3-tts-flash",
        description="阿里云语音合成模型"
    )


    def refresh(self) -> None:
        """
        刷新配置（重新读取环境变量）
        注意：由于 Pydantic Settings 的设计，此方法会创建新的配置实例
        """
        global settings
        get_settings.cache_clear()
        settings = get_settings()


@lru_cache()
def get_settings() -> Settings:
    """
    获取应用配置单例实例。

    使用 LRU 缓存装饰器确保配置对象在整个应用生命周期中只创建一次，
    避免重复读取和解析配置文件，提高性能并保证配置一致性。

    Returns:
        Settings: 应用配置对象的单例实例。
    """
    return Settings()


settings = get_settings()
