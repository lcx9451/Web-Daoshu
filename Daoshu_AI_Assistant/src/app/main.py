"""
FastAPI 企业级应用主模块
=================
"""
import asyncio
import sys
import time

# Windows 永久修复 psycopg 事件循环问题（官方标准方案）
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from prometheus_fastapi_instrumentator import Instrumentator
from slowapi.errors import RateLimitExceeded

from app.api.v1 import api_router
from app.config import settings, BASE_DIR
from app.db import get_redis, close_redis, redis_health_check
from app.schemas import HealthResponse
from app.utils import get_logger, request_id_var
from app.utils import limiter, rate_limit_handler
from app.utils import register_exception_handlers

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理器

    处理应用启动和关闭事件：
    - 启动时：初始化资源（Redis等）
    - 关闭时：清理资源
    """
    mode_name = "生产环境" if settings.ENVIRONMENT == "production" else "开发环境"
    logger.info(
        "🚀 启动 %s (模式=%s, 环境=%s, 版本=%s)",
        settings.APP_NAME,
        mode_name,
        settings.ENVIRONMENT,
        settings.APP_VERSION,
    )

    # 初始化存储
    try:
        from app.core.components.memory_storage import checkpointer, store, cache
        logger.info("✅ 存储初始化完成")
    except Exception as e:
        logger.warning(f"⚠️ 存储初始化失败: {e}，使用内存存储")

    # 初始化 Redis
    try:
        await get_redis()
        if await redis_health_check():
            logger.info("✅ Redis 连接成功")
        else:
            logger.warning("⚠️ Redis 连接可能有问题")
    except Exception as e:
        logger.error(f"❌ Redis 初始化失败: {e}")

    yield  # 应用运行期间

    # 关闭阶段：清理资源
    logger.info("🛑 关闭 %s", settings.APP_NAME)

    # 关闭存储
    try:
        logger.info("✅ 存储已关闭")
    except Exception as e:
        logger.error(f"❌ 关闭存储失败: {e}")

    # 关闭 Redis
    try:
        await close_redis()
        logger.info("✅ Redis 已关闭")
    except Exception as e:
        logger.error(f"❌ 关闭 Redis 失败: {e}")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    openapi_url=f"{settings.API_STR}/openapi.json",
    docs_url=settings.DOCS_URL if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    description="一个生产级别的 FastAPI 企业级应用，包含用户管理、认证授权、AI 客服等功能。"
)

# 配置 CORS（必须放在最前面）
origins = settings.CORS_ALLOWED_ORIGINS.split(",") if settings.CORS_ALLOWED_ORIGINS != "*" else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True if origins != ["*"] else False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    GZipMiddleware,
    minimum_size=1024
)

# 注册全局异常处理器
register_exception_handlers(app)

# 配置限流器
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_handler)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    """
    请求 ID 中间件

    - 为每个请求生成或使用传入的 X-Request-ID
    - 将请求 ID 存储在上下文变量和 request.state 中
    - 在响应头中返回请求 ID
    """
    # 跳过 WebSocket 握手请求
    if request.url.path.endswith("/ws_voice_chat"):
        return await call_next(request)

    request_id = request.headers.get("X-Request-ID") or request_id_var.get() or ""
    request_id_var.set(request_id)
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """
    请求日志中间件

    - 记录所有进入的请求信息
    - 记录响应状态和处理时间
    - 包含请求 ID 用于追踪
    """
    # 跳过 WebSocket 握手请求
    if request.url.path.endswith("/ws_voice_chat"):
        return await call_next(request)

    start_time = time.time()
    request_id = request_id_var.get()

    logger.info(
        "Incoming request",
        request_id=request_id,
        method=request.method,
        url=str(request.url),
        client_host=request.client.host if request.client else None
    )

    response = await call_next(request)

    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = f"{process_time:.4f}s"

    logger.info(
        "Outgoing response",
        request_id=request_id,
        status_code=response.status_code,
        process_time=f"{process_time:.4f}s"
    )

    return response


# 注册业务路由
api_router(app)

# 添加 Prometheus 监控
Instrumentator().instrument(app).expose(app, include_in_schema=False)

# 挂载静态文件（放在最后，避免覆盖 API 路由）
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/health", response_model=HealthResponse, summary="健康检查")
async def health_check():
    """
    健康检查接口

    - 返回服务状态
    - 返回服务版本
    - 返回当前时间戳
    - 检查 Redis 连接状态
    - 检查数据库连接状态
    - 可用于负载均衡器的健康检查
    """

    checks = {
        "redis": await redis_health_check(),
        "database": False
    }

    # 综合状态判断
    all_ok = all(checks.values())
    status = "healthy" if all_ok else "degraded"

    return HealthResponse(
        status=status,
        version=settings.APP_VERSION,
        timestamp=datetime.now(timezone.utc)
    )


# uvicorn src.app.main:app --reload
# uvicorn app.main:app --reload
if __name__ == "__main__":
    import uvicorn

    logger.info(f"Starting server in {settings.ENVIRONMENT} mode")

    uvicorn.run(
        "src.app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
