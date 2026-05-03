"""
聊天服务API模块 - 提供三种模式的统一流式接口
"""
from collections.abc import AsyncGenerator
from enum import Enum
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
import json
from pydantic import BaseModel, Field
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any

from app.api import get_current_user
from app.config import settings
from app.core.agent_modes.chat_mode import deep_chat_tongyi, expert_mode_stream, fast_chat_tongyi
from app.db import get_db
from app.models import Chat, Message, User
from app.utils import get_logger


logger = get_logger(__name__)

# ====================== 核心配置 ======================
SSE_HEADERS = {
    "Cache-Control": "no-cache, no-transform",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
    "Content-Type": "text/event-stream; charset=utf-8",
}


# ====================== 枚举 & 请求模型 ======================
class ChatMode(str, Enum):
    """对话模式枚举（强类型校验，杜绝非法参数）"""
    FAST = "fast"
    DEEP = "deep"
    EXPERT = "expert"


class ChatRequest(BaseModel):
    """聊天请求体（标准化+自动校验）"""
    query: str = Field(..., description="用户问题（必填）", min_length=1)
    mode: ChatMode = Field(ChatMode.FAST, description="对话模式")
    user_id: str = Field("default_user", description="用户ID")
    thread_id: str = Field("default_thread", description="对话线程ID（记忆隔离）")
    chat_id: int | None = Field(None, description="历史对话ID（可选，不传则新建）")
    knowledge_base_id: int | None = Field(None, description="关联知识库ID（可选）")

    model_config = {"use_enum_values": True}


# ====================== SSE 标准包装器（带消息保存） ======================
async def sse_stream_wrapper_with_save(
    async_gen: AsyncGenerator[dict[str, Any], None],
    chat_id: int,
    db: AsyncSession,
    current_user: User,
    user_query: str,
    mode: str,
) -> AsyncGenerator[str, None]:
    """
    标准SSE协议包装器，同时保存消息到数据库

    Args:
        async_gen: 原始异步生成器
        chat_id: 聊天会话ID
        db: 数据库会话
        current_user: 当前用户
        user_query: 用户查询
        mode: 聊天模式

    Yields:
        SSE格式字符串
    """
    full_response = ""
    reasoning_steps = []
    mcp_tool_calls = []

    try:
        # 先保存用户消息
        user_message = Message(
            chat_id=chat_id,
            role='user',
            content=user_query,
            attachments=None,
            prompt_tokens=0,
            completion_tokens=0,
            finish_reason=None,
            reasoning_steps=None,
            mcp_tool_calls=None,
            citations=None,
        )
        db.add(user_message)

        # 更新会话统计
        chat_result = await db.execute(select(Chat).where(Chat.id == chat_id))
        chat = chat_result.scalar_one_or_none()
        if chat:
            chat.message_count += 1

        await db.commit()
        await db.refresh(user_message)

        # 流式输出并收集响应
        async for chunk in async_gen:
            if not chunk or not isinstance(chunk, dict):
                continue

            chunk_type = chunk.get("type")
            content = chunk.get("content", "")

            # 收集响应内容 - 只输出实际内容给用户
            if chunk_type in ["token_messages", "message_chunk", "rag_token", "vl_token"]:
                full_response += content
                output_chunk = {"type": "content", "content": content, "chat_id": chat_id}
                yield f"data: {json.dumps(output_chunk, ensure_ascii=False)}\n\n"
            elif chunk_type == "thinking":
                reasoning_steps.append(content)
                output_chunk = {"type": "reasoning", "content": content}
                yield f"data: {json.dumps(output_chunk, ensure_ascii=False)}\n\n"
            elif chunk_type == "tool_messages":
                mcp_tool_calls.append(content)
                output_chunk = {"type": "tool", "content": content}
                yield f"data: {json.dumps(output_chunk, ensure_ascii=False)}\n\n"
            elif chunk_type == "error":
                output_chunk = {"type": "error", "content": content}
                yield f"data: {json.dumps(output_chunk, ensure_ascii=False)}\n\n"
            # 忽略其他内部事件类型（updates, messages, custom, unknown等）

        # 流式结束后保存助手消息
        if full_response:
            assistant_message = Message(
                chat_id=chat_id,
                role='assistant',
                content=full_response,
                attachments=None,
                prompt_tokens=0,
                completion_tokens=0,
                finish_reason="stop",
                reasoning_steps=reasoning_steps if reasoning_steps else None,
                mcp_tool_calls=mcp_tool_calls if mcp_tool_calls else None,
                citations=None,
            )
            db.add(assistant_message)

            # 更新会话统计
            if chat:
                chat.message_count += 1

            await db.commit()

            # 发送结束事件，包含完整的消息信息
            final_event = {
                "type": "done",
                "chat_id": chat_id,
                "message_id": assistant_message.id,
            }
            yield f"data: {json.dumps(final_event, ensure_ascii=False)}\n\n"

    except Exception as e:
        logger.error(f"SSE流异常: {e}")
        await db.rollback()
        error_data = {"type": "error", "content": f"流式输出中断：{e!s}"}
        yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"


# ====================== 模式工厂 ======================
async def get_chat_generator(
    request: ChatRequest,
    db: AsyncSession,
    current_user: User,
):
    """
    根据请求模式获取对应的异步生成器

    Args:
        request: 聊天请求
        db: 数据库会话
        current_user: 当前用户

    Returns:
        异步生成器

    Raises:
        ValueError: 无效的模式
    """
    common_params = {
        "api_key": settings.MODEL_API_KEY,
        "thread_id": request.thread_id,
        "user_id": request.user_id,
        "question": request.query,
    }

    if request.mode == ChatMode.FAST:
        return fast_chat_tongyi(
            model=settings.LLM_MODEL,
            **common_params,
        )

    elif request.mode == ChatMode.DEEP:
        return deep_chat_tongyi(
            model=settings.DEEP_MODEL,
            **common_params,
        )

    elif request.mode == ChatMode.EXPERT:
        # 专家模式需要传入 db 和 current_user 以加载 MCP 工具
        return expert_mode_stream(
            model=settings.EXPERT_MODEL,
            db=db,
            current_user=current_user,
            **common_params,
        )

    raise ValueError(f"无效的聊天模式: {request.mode}")


# ====================== FastAPI 路由 ======================
router = APIRouter(prefix="/chat", tags=["聊天服务"])


@router.post("/stream-chat", summary="三模式统一流式聊天接口")
async def stream_chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    🔥 三模式统一流式聊天接口（SSE标准输出）
    - fast：极速模式（简洁快速）
    - deep：深度思考（推理+长文本）
    - expert：专家模式（智能路由+专业应答）
    - 支持历史对话：传入 chat_id 会在现有会话中继续
    """
    chat_id = request.chat_id

    try:
        logger.info(
            f"处理聊天请求 - 模式: {request.mode}, "
            f"用户: {current_user.id}, "
            f"线程: {request.thread_id}, "
            f"会话: {chat_id or '新建'}",
        )

        # 如果没有提供 chat_id，或者提供的 chat_id 不存在，则创建新会话
        if chat_id:
            chat_result = await db.execute(
                select(Chat).where(and_(Chat.id == chat_id, Chat.user_id == current_user.id)),
            )
            chat = chat_result.scalar_one_or_none()
            if not chat:
                chat_id = None

        # 创建新会话（如果需要）
        if not chat_id:
            chat = Chat(
                user_id=current_user.id,
                title=request.query[:30] + ('...' if len(request.query) > 30 else ''),
                mode=request.mode,
                model_name=settings.LLM_MODEL if request.mode == 'fast' else (
                    settings.DEEP_MODEL if request.mode == 'deep' else settings.EXPERT_MODEL
                ),
                knowledge_base_id=request.knowledge_base_id,
                is_pinned=False,
                is_archived=False,
                message_count=0,
                prompt_tokens=0,
                completion_tokens=0,
            )
            db.add(chat)
            await db.commit()
            await db.refresh(chat)
            chat_id = chat.id

        # 获取对应模式的生成器
        async_gen = await get_chat_generator(request, db, current_user)

        # 返回标准SSE流式响应（带消息保存）
        return StreamingResponse(
            sse_stream_wrapper_with_save(
                async_gen,
                chat_id,
                db,
                current_user,
                request.query,
                request.mode,
            ),
            headers=SSE_HEADERS,
        )

    except ValueError as e:
        logger.error(f"参数错误: {e!s}")
        raise HTTPException(
            status_code=400,
            detail=str(e),
        ) from e

    except Exception as e:
        logger.error(f"聊天服务异常: {e}")
        raise HTTPException(
            status_code=500,
            detail="聊天服务异常，请稍后重试",
        ) from e
