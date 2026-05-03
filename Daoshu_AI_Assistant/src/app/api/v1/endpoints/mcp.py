import json

from fastapi import APIRouter, Depends, HTTPException
from langchain_mcp_adapters.callbacks import Callbacks
from langchain_mcp_adapters.client import MultiServerMCPClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import get_current_user
from app.config import settings
from app.core import create_model_instance
from app.core.mcp import validate_mcp_availability, on_progress
from app.db import get_db
from app.models import MCPConfig, User
from app.schemas import AgentRunRequest, MCPConfigItem, MCPValidateRequest
from app.utils import get_logger

logger = get_logger(__name__)


# ==================== 路由 ====================

router = APIRouter(prefix="/mcp", tags=["MCP管理"])


# ==================== 工具函数 ====================

def _format_server(cfg: MCPConfig) -> dict:
    return {
        "id": cfg.id,
        "server_name": cfg.server_name,
        "url": cfg.url,
        "transport": cfg.transport,
        "is_active": cfg.is_active,
        "created_at": cfg.created_at.isoformat() if cfg.created_at else None,
        "updated_at": cfg.updated_at.isoformat() if cfg.updated_at else None,
    }


# ==================== CRUD 接口 ====================

@router.post("/save", summary="保存MCP配置")
async def api_save_mcp(
        config: MCPConfigItem,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(MCPConfig).where(
            MCPConfig.user_id == current_user.id,
            MCPConfig.server_name == config.server_name,
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="该名称的MCP配置已存在")

    db_config = MCPConfig(
        server_name=config.server_name,
        transport=config.transport,
        url=config.url,
        api_key=config.api_key,
        extra_headers=json.dumps(config.extra_headers or {}),
        user_id=current_user.id,
    )
    db.add(db_config)
    await db.commit()
    await db.refresh(db_config)

    logger.info("MCP配置已保存: %s (user=%s)", config.server_name, current_user.id)
    return {"code": 200, "message": "保存成功", "data": {"id": db_config.id}}


@router.delete("/delete", summary="删除MCP配置")
async def api_delete_mcp(
        server_name: str,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(MCPConfig).where(
            MCPConfig.user_id == current_user.id,
            MCPConfig.server_name == server_name,
        )
    )
    cfg = result.scalar_one_or_none()
    if not cfg:
        raise HTTPException(status_code=404, detail="MCP配置不存在")

    await db.delete(cfg)
    await db.commit()

    logger.info("MCP配置已删除: %s (user=%s)", server_name, current_user.id)
    return {"code": 200, "message": "删除成功"}


@router.get("/list", summary="查看MCP配置列表")
async def api_list_mcp(
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(MCPConfig)
        .where(MCPConfig.user_id == current_user.id)
        .order_by(MCPConfig.created_at.desc())
    )
    configs = result.scalars().all()

    return {
        "code": 200,
        "data": {
            "count": len(configs),
            "servers": [_format_server(c) for c in configs],
        },
    }


@router.put("/toggle/{server_name}", summary="切换MCP启用状态")
async def api_toggle_mcp(
        server_name: str,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(MCPConfig).where(
            MCPConfig.user_id == current_user.id,
            MCPConfig.server_name == server_name,
        )
    )
    cfg = result.scalar_one_or_none()
    if not cfg:
        raise HTTPException(status_code=404, detail="MCP配置不存在")

    cfg.is_active = not cfg.is_active
    await db.commit()
    await db.refresh(cfg)

    status_text = "启用" if cfg.is_active else "停用"
    logger.info("MCP %s 已%s (user=%s)", server_name, status_text, current_user.id)
    return {"code": 200, "message": f"已{status_text}", "data": _format_server(cfg)}


# ==================== 验证接口 ====================

@router.post("/validate", summary="验证MCP配置可用性")
async def api_validate_mcp(
        config: MCPValidateRequest,
):
    is_available, detail = await validate_mcp_availability(
        server_name=config.server_name,
        transport=config.transport,
        url=config.url,
        api_key=config.api_key or "",
        extra_headers=config.extra_headers,
    )
    return {
        "code": 200,
        "message": "MCP可用" if is_available else f"MCP不可用: {detail}",
        "data": {"available": is_available, "detail": detail},
    }


# ==================== Agent 运行 ====================

@router.post("/agent/run", summary="运行Agent")
async def api_run_agent(
        request: AgentRunRequest,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user),
):
    try:
        result = await db.execute(
            select(MCPConfig).where(
                MCPConfig.user_id == current_user.id,
                MCPConfig.is_active == True,
            )
        )
        db_configs = result.scalars().all()
        # 2. 组装用户MCP配置
        mcp_servers = {}
        for c in db_configs:
            mcp_servers[c.server_name] = {
                "transport": c.transport,
                "url": c.url,
                "headers": {
                    "Authorization": f"Bearer {c.api_key}",
                    **json.loads(c.extra_headers)
                }
            }
        mcp_tools = []
        if mcp_servers:
            client = MultiServerMCPClient(mcp_servers, callbacks=Callbacks(on_progress=on_progress))
            mcp_tools = await client.get_tools()

        logger.info("Agent工具: MCP=%d", len(mcp_tools))

        if not mcp_tools:
            raise HTTPException(status_code=400, detail="无可用工具，请先添加MCP配置")

        chat_model = create_model_instance(
            model=settings.LLM_MODEL,
            provider="tongyi",
            streaming=True,
            api_key=settings.MODEL_API_KEY,
            model_kwargs={"incremental_output": True}
        )

        try:
            from deepagents import create_deep_agent
            agent = create_deep_agent(model=chat_model, tools=mcp_tools)
        except ImportError:
            from langchain.agents import create_agent
            agent = create_agent(model=chat_model, tools=mcp_tools)

        agent_result = await agent.ainvoke({
            "messages": [{"role": "user", "content": request.user_query}]
        })

        return {
            "code": 200,
            "data": {
                "query": request.user_query,
                "answer": agent_result["messages"][-1].content,
            },
        }
    except HTTPException:
        raise
    except Exception:
        logger.error("Agent运行失败", exc_info=True)
        raise HTTPException(status_code=500, detail="Agent执行失败，请稍后重试")
