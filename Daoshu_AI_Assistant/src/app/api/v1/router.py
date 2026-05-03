from fastapi import FastAPI

from app.api.v1.endpoints import users, auth, chat, creation, multimodal, config, mcp, knowledge, chat_history
from app.api.v1.websocket import ws_voice_interaction
from app.config import settings


def api_router(app: FastAPI):
    """
    批量注册所有路由
    :param app: FastAPI 应用实例
    """
    # 按业务域注册路由（可统一添加全局前缀/依赖）
    routers = [
        auth.router,
        users.router,
        chat.router,
        creation.router,
        multimodal.router,
        config.router,
        mcp.router,
        knowledge.router,
        chat_history.router,
        ws_voice_interaction.router
    ]

    # 可选：为所有路由统一添加 API 版本前缀（如 /api/v1）
    for router in routers:
        app.include_router(
            router,
            prefix=settings.API_STR,
        )
