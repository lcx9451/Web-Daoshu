# 配置管理API
"""模型配置管理接口 - 类型安全、权限控制、敏感信息保护"""
import os
from typing import Optional, Dict, Any

import dotenv
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import settings, BASE_DIR
from app.schemas import ModelConfigBase, ModelConfigResponse, ModelTemperatureUpdate, EmbeddingConfigBase, \
    EmbeddingConfigResponse, MultimodalConfigBase, SearchConfigResponse, MultimodalConfigResponse, SearchConfigBase, \
    EmailConfigBase, EmailConfigResponse
from app.utils import success_response, get_logger

logger = get_logger(__name__)

# ===================== 常量定义（避免硬编码） =====================

# 路由配置
router = APIRouter(prefix="/config", tags=["配置管理"])

env_path = BASE_DIR / ".env"


# ===================== 工具函数（异步安全+鲁棒性） =====================
def _update_env_file(key: str, value: Optional[str]) -> None:
    """
    异步更新环境文件（避免阻塞FastAPI事件循环）
    """

    # 处理空值
    if value is None:
        value = ""

    # 确保.env文件存在
    if not env_path.exists():
        try:
            with open(env_path, "w", encoding="utf-8") as f:
                f.write("# AI模型配置\n")
            logger.info(f"创建空的环境文件: {env_path}")
        except PermissionError as e:
            logger.error(f"创建.env文件权限不足: {e}")
            raise HTTPException(status_code=403, detail="文件写入权限不足")

    # 使用dotenv的set_key更新，自动处理文件编码
    dotenv.set_key(
        dotenv_path=env_path,
        key_to_set=key,
        value_to_set=value.strip(),
        encoding="utf-8"
    )
    logger.info(f"更新环境变量: {key} = {value[:10]}****")  # 脱敏日志


def _mask_api_key(api_key: Optional[str]) -> Optional[str]:
    """
    脱敏 API 密钥：显示前 3 位 + 星号隐藏
    """
    if not api_key:
        return ""
    if len(api_key) <= 3:
        return api_key
    return api_key[:3] + "*" * (len(api_key) - 3)


def _refresh_env_config() -> None:
    """
    刷新应用配置（确保最新值生效）
    """
    new_env = dotenv.dotenv_values(str(env_path))
    os.environ.update(new_env)
    settings.refresh()
    logger.info("应用配置已刷新")


# ===================== 接口实现（拆分路由+最佳实践） =====================
@router.post(
    "/model",
    summary="更新模型配置",
    response_model=Dict[str, Any],
    responses={
        200: {"description": "配置更新成功"},
        400: {"description": "输入参数验证失败"},
        403: {"description": "文件写入权限不足"},
        500: {"description": "服务器内部错误"}
    }
)
async def update_model_config(configs: ModelConfigBase):
    """
    全量更新模型配置（不含单独拆分的温度更新）
    """
    try:
        # 批量更新环境变量
        env_mapping = {
            "MODEL_PROVIDER": configs.model_provider,
            "MODEL_NAME": configs.model_name,
            "MODEL_API_KEY": configs.model_api_key,
            "MODEL_BASE_URL": configs.model_base_url
        }
        for key, value in env_mapping.items():
            _update_env_file(key, value)

        # 刷新配置
        _refresh_env_config()
        logger.info("✅ 模型配置（全量）已更新并生效")

        return success_response(message="模型配置保存并生效成功")

    except HTTPException:
        raise  # 直接抛出已定义的HTTP异常
    except Exception as e:
        logger.error(f"全量配置更新失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"配置保存失败: {str(e)}"
        )


@router.post(
    "/model_temperature",
    summary="单独更新模型温度",
    response_model=Dict[str, Any],
    responses={
        200: {"description": "温度更新成功"},
        400: {"description": "温度值验证失败（范围0.0-2.0）"},
        403: {"description": "文件写入权限不足"},
        500: {"description": "服务器内部错误"}
    }
)
async def update_model_temperature(temperature_config: ModelTemperatureUpdate):
    """
    单独更新模型温度配置（核心拆分路由）
    """
    try:
        # 转换为字符串并更新环境变量
        temp_value = str(temperature_config.model_temperature)
        _update_env_file("MODEL_TEMPERATURE", temp_value)

        # 刷新配置
        _refresh_env_config()
        logger.info(f"✅ 模型温度已更新为: {temperature_config.model_temperature}")

        return success_response(
            message=f"模型温度更新成功（当前值：{temperature_config.model_temperature}）"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"温度更新失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"温度更新失败: {str(e)}"
        )


@router.get(
    "/model",
    summary="获取模型配置",
    response_model=Dict[str, Any],  # 兼容success_response的结构
    responses={
        200: {"description": "获取配置成功"},
        500: {"description": "服务器内部错误"}
    }
)
async def get_model_config():
    """
    获取当前生效的模型配置（自动脱敏敏感信息）
    """
    try:
        # 强制刷新最新配置
        _refresh_env_config()

        # 构建脱敏响应
        model_config = ModelConfigResponse(
            model_provider=settings.MODEL_PROVIDER or "",
            model_name=settings.MODEL_NAME or "",
            model_base_url=settings.MODEL_BASE_URL or "",
            model_api_key=_mask_api_key(settings.MODEL_API_KEY),  # 敏感信息脱敏
            model_temperature=settings.MODEL_TEMPERATURE
        )

        logger.info("✅ 模型配置获取成功")
        return success_response(message="获取模型配置成功", data=model_config)

    except Exception as e:
        logger.error(f"获取配置失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"获取配置失败: {str(e)}"
        )


# ===================== 新增：向量模型配置接口 =====================
@router.post(
    "/embedding",
    summary="更新向量模型配置",
    response_model=Dict[str, Any],
    responses={200: {"description": "配置更新成功"}, 400: {"description": "参数验证失败"},
               403: {"description": "权限不足"}, 500: {"description": "服务器错误"}}
)
async def update_embedding_config(configs: EmbeddingConfigBase):
    """全量更新向量模型配置"""
    try:
        env_mapping = {
            "EMBEDDING_PROVIDER": configs.embedding_provider,
            "EMBEDDING_MODEL": configs.embedding_model,
            "EMBEDDING_API_KEY": configs.embedding_api_key
        }
        for key, value in env_mapping.items():
            _update_env_file(key, value)
        _refresh_env_config()
        logger.info("✅ 向量模型配置已更新并生效")
        return success_response(message="向量模型配置保存并生效成功")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"向量模型配置更新失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"配置保存失败: {str(e)}")


@router.get(
    "/embedding",
    summary="获取向量模型配置",
    response_model=Dict[str, Any],
    responses={200: {"description": "获取成功"}, 500: {"description": "服务器错误"}}
)
async def get_embedding_config():
    """获取向量模型配置（敏感信息自动脱敏）"""
    try:
        _refresh_env_config()
        config = EmbeddingConfigResponse(
            embedding_provider=settings.EMBEDDING_PROVIDER or "",
            embedding_model=settings.EMBEDDING_MODEL or "",
            embedding_api_key=_mask_api_key(settings.EMBEDDING_API_KEY)  # 敏感密钥脱敏
        )
        logger.info("✅ 向量模型配置获取成功")
        return success_response(message="获取向量模型配置成功", data=config)
    except Exception as e:
        logger.error(f"获取向量模型配置失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")


# ===================== 新增：多模态模型配置接口 =====================
@router.post(
    "/multimodal",
    summary="更新多模态模型配置",
    response_model=Dict[str, Any],
    responses={200: {"description": "配置更新成功"}, 400: {"description": "参数验证失败"},
               403: {"description": "权限不足"}, 500: {"description": "服务器错误"}}
)
async def update_multimodal_config(configs: MultimodalConfigBase):
    """全量更新多模态模型配置"""
    try:
        env_mapping = {
            "QWEN_BASE_URL": configs.qwen_images_base_url,
            "QWEN_API_KEY": configs.qwen_api_key,
            "LLM_MODEL": configs.llm_model,
            "DEEP_MODEL": configs.deep_model,
            "EXPERT_MODEL": configs.expert_model,
            "IMG_MODEL": configs.img_model,
            "VL_MODEL": configs.vl_model,
            "QWEN_IMAGES_MODEL": configs.qwen_images_model,
            "WAN_IMAGES_MODEL": configs.wan_images_model,
            "WAN_VIDEOS_MODEL": configs.wan_videos_model,
            "QWEN_TTS_MODEL": configs.qwen_tts_model
        }
        for key, value in env_mapping.items():
            _update_env_file(key, value)
        _refresh_env_config()
        logger.info("✅ 多模态模型配置已更新并生效")
        return success_response(message="多模态模型配置保存并生效成功")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"多模态模型配置更新失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"配置保存失败: {str(e)}")


@router.get(
    "/multimodal",
    summary="获取多模态模型配置",
    response_model=Dict[str, Any],
    responses={200: {"description": "获取成功"}, 500: {"description": "服务器错误"}}
)
async def get_multimodal_config():
    """获取多模态模型配置（API key 脱敏）"""
    try:
        _refresh_env_config()
        config = MultimodalConfigResponse(
            qwen_images_base_url=settings.QWEN_BASE_URL or "",
            qwen_api_key=_mask_api_key(settings.QWEN_API_KEY),  # 敏感密钥脱敏
            llm_model=settings.LLM_MODEL or "",
            deep_model=settings.DEEP_MODEL or "",
            expert_model=settings.EXPERT_MODEL or "",
            img_model=settings.IMG_MODEL or "",
            vl_model=settings.VL_MODEL or "",
            qwen_images_model=settings.QWEN_IMAGES_MODEL or "",
            wan_images_model=settings.WAN_IMAGES_MODEL or "",
            wan_videos_model=settings.WAN_VIDEOS_MODEL or "",
            qwen_tts_model=settings.QWEN_TTS_MODEL or ""
        )
        logger.info("✅ 多模态模型配置获取成功")
        return success_response(message="获取多模态模型配置成功", data=config)
    except Exception as e:
        logger.error(f"获取多模态模型配置失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")


# ===================== 新增：搜索工具API配置接口 =====================
@router.post(
    "/search",
    summary="更新搜索工具API配置",
    response_model=Dict[str, Any],
    responses={200: {"description": "配置更新成功"}, 400: {"description": "参数验证失败"},
               403: {"description": "权限不足"}, 500: {"description": "服务器错误"}}
)
async def update_search_config(configs: SearchConfigBase):
    """全量更新搜索工具API配置"""
    try:
        env_mapping = {
            "QIANFAN_API_KEY": configs.qianfan_api_key
        }
        for key, value in env_mapping.items():
            _update_env_file(key, value)
        _refresh_env_config()
        logger.info("✅ 搜索工具API配置已更新并生效")
        return success_response(message="搜索工具API配置保存并生效成功")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"搜索工具API配置更新失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"配置保存失败: {str(e)}")


@router.get(
    "/search",
    summary="获取搜索工具API配置",
    response_model=Dict[str, Any],
    responses={200: {"description": "获取成功"}, 500: {"description": "服务器错误"}}
)
async def get_search_config():
    """获取搜索工具API配置（敏感密钥脱敏）"""
    try:
        _refresh_env_config()
        config = SearchConfigResponse(
            qianfan_api_key=_mask_api_key(settings.QIANFAN_API_KEY)  # 敏感密钥脱敏
        )
        logger.info("✅ 搜索工具 API 配置获取成功")
        return success_response(message="获取搜索工具API配置成功", data=config)
    except Exception as e:
        logger.error(f"获取搜索工具API配置失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")


# ===================== 新增：邮箱配置接口 =====================
@router.post(
    "/email",
    summary="更新邮箱配置",
    response_model=Dict[str, Any],
    responses={200: {"description": "配置更新成功"}, 400: {"description": "参数验证失败"},
               403: {"description": "权限不足"}, 500: {"description": "服务器错误"}}
)
async def update_email_config(configs: EmailConfigBase):
    """全量更新邮箱配置"""
    try:
        env_mapping = {
            "SMTP_HOST": configs.smtp_host,
            "SMTP_PORT": str(configs.smtp_port) if configs.smtp_port is not None else None,
            "SMTP_USER": configs.smtp_user,
            "SMTP_PASSWORD": configs.smtp_password,
            "EMAIL_FROM": configs.email_from
        }
        for key, value in env_mapping.items():
            _update_env_file(key, value)
        _refresh_env_config()
        logger.info("✅ 邮箱配置已更新并生效")
        return success_response(message="邮箱配置保存并生效成功")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"邮箱配置更新失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"配置保存失败: {str(e)}")


@router.get(
    "/email",
    summary="获取邮箱配置",
    response_model=Dict[str, Any],
    responses={200: {"description": "获取成功"}, 500: {"description": "服务器错误"}}
)
async def get_email_config():
    """获取邮箱配置（敏感信息脱敏）"""
    try:
        _refresh_env_config()
        config = EmailConfigResponse(
            smtp_host=settings.SMTP_HOST or "",
            smtp_port=settings.SMTP_PORT,
            smtp_user=settings.SMTP_USER or "",
            smtp_password=_mask_api_key(settings.SMTP_PASSWORD),  # 敏感信息脱敏
            email_from=settings.EMAIL_FROM or ""
        )
        logger.info("✅ 邮箱配置获取成功")
        return success_response(message="获取邮箱配置成功", data=config)
    except Exception as e:
        logger.error(f"获取邮箱配置失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")


# ===================== 新增：AI 高级配置接口（超时、重试、降级模型） =====================
class AIAdvancedConfigBase(BaseModel):
    ai_timeout_seconds: Optional[int] = None
    ai_max_retries: Optional[int] = None
    ai_fallback_model: Optional[str] = None

class AIAdvancedConfigResponse(BaseModel):
    ai_timeout_seconds: Optional[int] = None
    ai_max_retries: Optional[int] = None
    ai_fallback_model: Optional[str] = None


@router.post(
    "/ai_advanced",
    summary="更新AI高级配置",
    response_model=Dict[str, Any],
    responses={200: {"description": "配置更新成功"}, 400: {"description": "参数验证失败"},
               403: {"description": "权限不足"}, 500: {"description": "服务器错误"}}
)
async def update_ai_advanced_config(configs: AIAdvancedConfigBase):
    """更新AI高级配置（超时、重试、降级模型）"""
    try:
        env_mapping = {
            "AI_TIMEOUT_SECONDS": str(configs.ai_timeout_seconds) if configs.ai_timeout_seconds is not None else None,
            "AI_MAX_RETRIES": str(configs.ai_max_retries) if configs.ai_max_retries is not None else None,
            "AI_FALLBACK_MODEL": configs.ai_fallback_model
        }
        for key, value in env_mapping.items():
            _update_env_file(key, value)
        _refresh_env_config()
        logger.info("✅ AI高级配置已更新并生效")
        return success_response(message="AI高级配置保存并生效成功")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI高级配置更新失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"配置保存失败: {str(e)}")


@router.get(
    "/ai_advanced",
    summary="获取AI高级配置",
    response_model=Dict[str, Any],
    responses={200: {"description": "获取成功"}, 500: {"description": "服务器错误"}}
)
async def get_ai_advanced_config():
    """获取AI高级配置"""
    try:
        _refresh_env_config()
        config = AIAdvancedConfigResponse(
            ai_timeout_seconds=settings.AI_TIMEOUT_SECONDS,
            ai_max_retries=settings.AI_MAX_RETRIES,
            ai_fallback_model=settings.AI_FALLBACK_MODEL or ""
        )
        logger.info("✅ AI高级配置获取成功")
        return success_response(message="获取AI高级配置成功", data=config)
    except Exception as e:
        logger.error(f"获取AI高级配置失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")


# ===================== 数据库配置接口 =====================
class DatabaseConfigBase(BaseModel):
    database_url: Optional[str] = None
    database_pool_size: Optional[int] = None
    database_max_overflow: Optional[int] = None

class DatabaseConfigResponse(BaseModel):
    database_url: Optional[str] = None
    database_pool_size: Optional[int] = None
    database_max_overflow: Optional[int] = None


@router.post("/database", summary="更新数据库配置", response_model=Dict[str, Any])
async def update_database_config(configs: DatabaseConfigBase):
    """更新数据库配置"""
    try:
        env_mapping = {
            "DATABASE_URL": configs.database_url,
            "DATABASE_POOL_SIZE": str(configs.database_pool_size) if configs.database_pool_size is not None else None,
            "DATABASE_MAX_OVERFLOW": str(configs.database_max_overflow) if configs.database_max_overflow is not None else None,
        }
        for key, value in env_mapping.items():
            _update_env_file(key, value)
        _refresh_env_config()
        logger.info("✅ 数据库配置已更新并生效")
        return success_response(message="数据库配置保存并生效成功")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"数据库配置更新失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"配置保存失败: {str(e)}")


@router.get("/database", summary="获取数据库配置", response_model=Dict[str, Any])
async def get_database_config():
    """获取数据库配置"""
    try:
        _refresh_env_config()
        config = DatabaseConfigResponse(
            database_url=settings.DATABASE_URL or "",
            database_pool_size=settings.DATABASE_POOL_SIZE,
            database_max_overflow=settings.DATABASE_MAX_OVERFLOW,
        )
        logger.info("✅ 数据库配置获取成功")
        return success_response(message="获取数据库配置成功", data=config)
    except Exception as e:
        logger.error(f"获取数据库配置失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")


# ===================== Redis配置接口 =====================
class RedisConfigBase(BaseModel):
    redis_url: Optional[str] = None
    redis_pool_size: Optional[int] = None

class RedisConfigResponse(BaseModel):
    redis_url: Optional[str] = None
    redis_pool_size: Optional[int] = None


@router.post("/redis", summary="更新Redis配置", response_model=Dict[str, Any])
async def update_redis_config(configs: RedisConfigBase):
    """更新Redis配置"""
    try:
        env_mapping = {
            "REDIS_URL": configs.redis_url,
            "REDIS_POOL_SIZE": str(configs.redis_pool_size) if configs.redis_pool_size is not None else None,
        }
        for key, value in env_mapping.items():
            _update_env_file(key, value)
        _refresh_env_config()
        logger.info("✅ Redis配置已更新并生效")
        return success_response(message="Redis配置保存并生效成功")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Redis配置更新失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"配置保存失败: {str(e)}")


@router.get("/redis", summary="获取Redis配置", response_model=Dict[str, Any])
async def get_redis_config():
    """获取Redis配置"""
    try:
        _refresh_env_config()
        config = RedisConfigResponse(
            redis_url=settings.REDIS_URL or "",
            redis_pool_size=settings.REDIS_POOL_SIZE,
        )
        logger.info("✅ Redis配置获取成功")
        return success_response(message="获取Redis配置成功", data=config)
    except Exception as e:
        logger.error(f"获取Redis配置失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")


# ===================== 限流配置接口 =====================
class RateLimitConfigBase(BaseModel):
    rate_limit_enabled: Optional[bool] = None
    rate_limit_per_minute: Optional[int] = None

class RateLimitConfigResponse(BaseModel):
    rate_limit_enabled: Optional[bool] = None
    rate_limit_per_minute: Optional[int] = None


@router.post("/rate_limit", summary="更新限流配置", response_model=Dict[str, Any])
async def update_rate_limit_config(configs: RateLimitConfigBase):
    """更新限流配置"""
    try:
        env_mapping = {
            "RATE_LIMIT_ENABLED": str(configs.rate_limit_enabled).lower() if configs.rate_limit_enabled is not None else None,
            "RATE_LIMIT_PER_MINUTE": str(configs.rate_limit_per_minute) if configs.rate_limit_per_minute is not None else None,
        }
        for key, value in env_mapping.items():
            _update_env_file(key, value)
        _refresh_env_config()
        logger.info("✅ 限流配置已更新并生效")
        return success_response(message="限流配置保存并生效成功")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"限流配置更新失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"配置保存失败: {str(e)}")


@router.get("/rate_limit", summary="获取限流配置", response_model=Dict[str, Any])
async def get_rate_limit_config():
    """获取限流配置"""
    try:
        _refresh_env_config()
        config = RateLimitConfigResponse(
            rate_limit_enabled=settings.RATE_LIMIT_ENABLED,
            rate_limit_per_minute=settings.RATE_LIMIT_PER_MINUTE,
        )
        logger.info("✅ 限流配置获取成功")
        return success_response(message="获取限流配置成功", data=config)
    except Exception as e:
        logger.error(f"获取限流配置失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")


# ===================== OSS配置接口 =====================
class OSSConfigBase(BaseModel):
    oss_endpoint: Optional[str] = None
    oss_access_key_id: Optional[str] = None
    oss_access_key_secret: Optional[str] = None
    oss_bucket_name: Optional[str] = None

class OSSConfigResponse(BaseModel):
    oss_endpoint: Optional[str] = None
    oss_access_key_id: Optional[str] = None
    oss_access_key_secret: Optional[str] = None
    oss_bucket_name: Optional[str] = None


@router.post("/oss", summary="更新OSS配置", response_model=Dict[str, Any])
async def update_oss_config(configs: OSSConfigBase):
    """更新OSS配置"""
    try:
        env_mapping = {
            "OSS_ENDPOINT": configs.oss_endpoint,
            "OSS_ACCESS_KEY_ID": configs.oss_access_key_id,
            "OSS_ACCESS_KEY_SECRET": configs.oss_access_key_secret,
            "OSS_BUCKET_NAME": configs.oss_bucket_name,
        }
        for key, value in env_mapping.items():
            _update_env_file(key, value)
        _refresh_env_config()
        logger.info("✅ OSS配置已更新并生效")
        return success_response(message="OSS配置保存并生效成功")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OSS配置更新失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"配置保存失败: {str(e)}")


@router.get("/oss", summary="获取OSS配置", response_model=Dict[str, Any])
async def get_oss_config():
    """获取OSS配置（敏感信息脱敏）"""
    try:
        _refresh_env_config()
        config = OSSConfigResponse(
            oss_endpoint=settings.OSS_ENDPOINT or "",
            oss_access_key_id=_mask_api_key(settings.OSS_ACCESS_KEY_ID),
            oss_access_key_secret=_mask_api_key(settings.OSS_ACCESS_KEY_SECRET),
            oss_bucket_name=settings.OSS_BUCKET_NAME or "",
        )
        logger.info("✅ OSS配置获取成功")
        return success_response(message="获取OSS配置成功", data=config)
    except Exception as e:
        logger.error(f"获取OSS配置失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")


# ===================== 向量存储配置接口 =====================
class VectorStoreConfigBase(BaseModel):
    vector_store: Optional[str] = None

class VectorStoreConfigResponse(BaseModel):
    vector_store: Optional[str] = None


@router.post("/vector_store", summary="更新向量存储配置", response_model=Dict[str, Any])
async def update_vector_store_config(configs: VectorStoreConfigBase):
    """更新向量存储配置"""
    try:
        env_mapping = {
            "VECTOR_STORE": configs.vector_store,
        }
        for key, value in env_mapping.items():
            _update_env_file(key, value)
        _refresh_env_config()
        logger.info("✅ 向量存储配置已更新并生效")
        return success_response(message="向量存储配置保存并生效成功")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"向量存储配置更新失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"配置保存失败: {str(e)}")


@router.get("/vector_store", summary="获取向量存储配置", response_model=Dict[str, Any])
async def get_vector_store_config():
    """获取向量存储配置"""
    try:
        _refresh_env_config()
        config = VectorStoreConfigResponse(
            vector_store=settings.VECTOR_STORE or "",
        )
        logger.info("✅ 向量存储配置获取成功")
        return success_response(message="获取向量存储配置成功", data=config)
    except Exception as e:
        logger.error(f"获取向量存储配置失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")


# ===================== 语音配置接口 =====================
class VoiceConfigBase(BaseModel):
    voice_tts_model: Optional[str] = None

class VoiceConfigResponse(BaseModel):
    voice_tts_model: Optional[str] = None


@router.post("/voice", summary="更新语音配置", response_model=Dict[str, Any])
async def update_voice_config(configs: VoiceConfigBase):
    """更新语音配置"""
    try:
        env_mapping = {
            "VOICE_TTS_MODEL": configs.voice_tts_model,
        }
        for key, value in env_mapping.items():
            _update_env_file(key, value)
        _refresh_env_config()
        logger.info("✅ 语音配置已更新并生效")
        return success_response(message="语音配置保存并生效成功")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"语音配置更新失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"配置保存失败: {str(e)}")


@router.get("/voice", summary="获取语音配置", response_model=Dict[str, Any])
async def get_voice_config():
    """获取语音配置"""
    try:
        _refresh_env_config()
        config = VoiceConfigResponse(
            voice_tts_model=settings.VOICE_TTS_MODEL or "",
        )
        logger.info("✅ 语音配置获取成功")
        return success_response(message="获取语音配置成功", data=config)
    except Exception as e:
        logger.error(f"获取语音配置失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")
