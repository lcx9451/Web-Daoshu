"""
聊天历史记录API
企业级实现，支持会话管理、消息存储等功能
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, and_, or_, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import get_current_user
from app.db import get_db
from app.models import User, Chat, Message
from app.schemas import (
    ChatCreate,
    ChatUpdate,
    ChatResponse,
    ChatDetailResponse,
    MessageCreate,
    MessageResponse,
    Response,
)
from app.utils import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/chat-history", tags=["聊天历史"])


# ==================== 聊天会话管理 ====================

@router.get("/chats", response_model=Response[List[ChatResponse]])
async def get_chats(
    skip: int = Query(0, ge=0, description="跳过条数"),
    limit: int = Query(50, ge=1, le=200, description="返回条数"),
    include_archived: bool = Query(False, description="是否包含归档会话"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    获取用户的聊天会话列表
    置顶会话优先，按更新时间倒序排列
    """
    try:
        # 构建查询条件
        query = select(Chat).where(Chat.user_id == current_user.id)

        # 是否排除归档会话
        if not include_archived:
            query = query.where(Chat.is_archived == False)

        # 排序：置顶优先，更新时间倒序
        query = query.order_by(desc(Chat.is_pinned), desc(Chat.updated_at))

        # 分页
        query = query.offset(skip).limit(limit)

        result = await db.execute(query)
        chats = result.scalars().all()

        logger.info(f"获取聊天会话列表成功，用户: {current_user.id}, 数量: {len(chats)}")

        # 手动构建响应数据，避免 Pydantic 序列化关系属性
        chat_data = [
            {
                "id": chat.id,
                "title": chat.title,
                "mode": chat.mode,
                "model_name": chat.model_name,
                "knowledge_base_id": chat.knowledge_base_id,
                "user_id": chat.user_id,
                "is_pinned": chat.is_pinned,
                "is_archived": chat.is_archived,
                "message_count": chat.message_count,
                "prompt_tokens": chat.prompt_tokens,
                "completion_tokens": chat.completion_tokens,
                "created_at": chat.created_at,
                "updated_at": chat.updated_at,
            }
            for chat in chats
        ]

        return Response(
            code=200,
            message="获取成功",
            data=[ChatResponse.model_validate(data) for data in chat_data]
        )

    except Exception as e:
        logger.error(f"获取聊天会话列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取聊天会话列表失败")


@router.get("/chats/{chat_id}", response_model=Response[ChatDetailResponse])
async def get_chat(
    chat_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    获取单个聊天会话详情（包含消息列表）
    """
    try:
        # 查询会话 - 使用 joinedload 避免懒加载问题
        from sqlalchemy.orm import selectinload
        result = await db.execute(
            select(Chat)
            .where(and_(Chat.id == chat_id, Chat.user_id == current_user.id))
            .options(selectinload(Chat.messages))
        )
        chat = result.scalar_one_or_none()
        
        if not chat:
            raise HTTPException(status_code=404, detail="聊天会话不存在")
        
        # 查询消息（单独查询，避免懒加载问题）
        messages_result = await db.execute(
            select(Message).where(Message.chat_id == chat_id).order_by(Message.created_at.asc())
        )
        messages = messages_result.scalars().all()
        
        logger.info(f"获取聊天会话详情成功，会话: {chat_id}")
        
        # 手动构建响应，避免Pydantic自动解析关系属性
        def safe_json_field(field_value, default=None):
            """确保JSON字段值为合法的字典或列表，保持原始数据类型"""
            if field_value is None:
                return default
            if isinstance(field_value, (dict, list)):
                return field_value
            # 如果是字符串，尝试解析为JSON
            if isinstance(field_value, str):
                try:
                    import json
                    parsed = json.loads(field_value)
                    return parsed
                except:
                    pass
                # 如果解析失败，返回默认值
                return default
            return default
        
        chat_data = {
            "id": chat.id,
            "title": chat.title,
            "mode": chat.mode,
            "model_name": chat.model_name,
            "knowledge_base_id": chat.knowledge_base_id,
            "user_id": chat.user_id,
            "is_pinned": chat.is_pinned,
            "is_archived": chat.is_archived,
            "message_count": chat.message_count,
            "prompt_tokens": chat.prompt_tokens,
            "completion_tokens": chat.completion_tokens,
            "created_at": chat.created_at,
            "updated_at": chat.updated_at,
            "messages": [
                {
                    "id": msg.id,
                    "chat_id": msg.chat_id,
                    "role": msg.role,
                    "content": msg.content,
                    "attachments": safe_json_field(msg.attachments, []),
                    "prompt_tokens": msg.prompt_tokens or 0,
                    "completion_tokens": msg.completion_tokens or 0,
                    "finish_reason": msg.finish_reason,
                    "reasoning_steps": safe_json_field(msg.reasoning_steps, []),
                    "mcp_tool_calls": safe_json_field(msg.mcp_tool_calls, []),
                    "citations": safe_json_field(msg.citations, []),
                    "created_at": msg.created_at,
                    "updated_at": msg.updated_at,
                }
                for msg in messages
            ]
        }
        
        # 打印发送的数据到控制台（使用ensure_ascii=True避免Windows GBK编码问题）
        import json
        try:
            print(f"[Chat History API] 发送的数据: {json.dumps(chat_data, ensure_ascii=True, default=str)}")
        except Exception:
            pass
        
        chat_response = ChatDetailResponse.model_validate(chat_data)
        
        return Response(
            code=200,
            message="获取成功",
            data=chat_response
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取聊天会话详情失败: {e}")
        raise HTTPException(status_code=500, detail="获取聊天会话详情失败")


@router.post("/chats", response_model=Response[ChatResponse])
async def create_chat(
    chat_data: ChatCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    创建新的聊天会话
    """
    try:
        chat = Chat(
            user_id=current_user.id,
            title=chat_data.title,
            mode=chat_data.mode,
            model_name=chat_data.model_name,
            knowledge_base_id=chat_data.knowledge_base_id,
            is_pinned=False,
            is_archived=False,
            message_count=0,
            prompt_tokens=0,
            completion_tokens=0,
        )
        
        db.add(chat)
        await db.commit()
        await db.refresh(chat)
        
        logger.info(f"创建聊天会话成功，会话: {chat.id}, 用户: {current_user.id}")
        
        return Response(
            code=200,
            message="创建成功",
            data=ChatResponse.model_validate(chat)
        )
        
    except Exception as e:
        logger.error(f"创建聊天会话失败: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="创建聊天会话失败")


@router.put("/chats/{chat_id}", response_model=Response[ChatResponse])
async def update_chat(
    chat_id: int,
    chat_data: ChatUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    更新聊天会话
    """
    try:
        # 查询会话
        result = await db.execute(
            select(Chat).where(and_(Chat.id == chat_id, Chat.user_id == current_user.id))
        )
        chat = result.scalar_one_or_none()
        
        if not chat:
            raise HTTPException(status_code=404, detail="聊天会话不存在")
        
        # 更新字段
        update_data = chat_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(chat, field, value)
        
        await db.commit()
        await db.refresh(chat)
        
        logger.info(f"更新聊天会话成功，会话: {chat_id}")
        
        return Response(
            code=200,
            message="更新成功",
            data=ChatResponse.model_validate(chat)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新聊天会话失败: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="更新聊天会话失败")


@router.delete("/chats/{chat_id}", response_model=Response[None])
async def delete_chat(
    chat_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    删除聊天会话（级联删除相关消息）
    """
    try:
        # 查询会话
        result = await db.execute(
            select(Chat).where(and_(Chat.id == chat_id, Chat.user_id == current_user.id))
        )
        chat = result.scalar_one_or_none()
        
        if not chat:
            raise HTTPException(status_code=404, detail="聊天会话不存在")
        
        await db.delete(chat)
        await db.commit()
        
        logger.info(f"删除聊天会话成功，会话: {chat_id}")
        
        return Response(
            code=200,
            message="删除成功",
            data=None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除聊天会话失败: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="删除聊天会话失败")


# ==================== 消息管理 ====================

@router.get("/chats/{chat_id}/messages", response_model=Response[List[MessageResponse]])
async def get_messages(
    chat_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    获取聊天会话的消息列表
    """
    try:
        # 验证会话归属
        chat_result = await db.execute(
            select(Chat.id).where(and_(Chat.id == chat_id, Chat.user_id == current_user.id))
        )
        if not chat_result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="聊天会话不存在")
        
        # 查询消息
        result = await db.execute(
            select(Message).where(Message.chat_id == chat_id).order_by(Message.created_at.asc())
        )
        messages = result.scalars().all()
        
        logger.info(f"获取消息列表成功，会话: {chat_id}, 数量: {len(messages)}")
        
        # 手动构建响应，确保JSON字段类型兼容
        def safe_json_field(field_value, default=None):
            """确保JSON字段值为合法的字典或列表，保持原始数据类型"""
            if field_value is None:
                return default
            if isinstance(field_value, (dict, list)):
                return field_value
            if isinstance(field_value, str):
                try:
                    import json
                    parsed = json.loads(field_value)
                    return parsed
                except:
                    return default
            return default
        
        message_data = [
            {
                "id": msg.id,
                "chat_id": msg.chat_id,
                "role": msg.role,
                "content": msg.content,
                "attachments": safe_json_field(msg.attachments, []),
                "prompt_tokens": msg.prompt_tokens or 0,
                "completion_tokens": msg.completion_tokens or 0,
                "finish_reason": msg.finish_reason,
                "reasoning_steps": safe_json_field(msg.reasoning_steps, []),
                "mcp_tool_calls": safe_json_field(msg.mcp_tool_calls, []),
                "citations": safe_json_field(msg.citations, []),
                "created_at": msg.created_at,
                "updated_at": msg.updated_at,
            }
            for msg in messages
        ]
        
        return Response(
            code=200,
            message="获取成功",
            data=[MessageResponse.model_validate(msg) for msg in message_data]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取消息列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取消息列表失败")


@router.post("/chats/{chat_id}/messages", response_model=Response[MessageResponse])
async def create_message(
    chat_id: int,
    message_data: MessageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    添加消息到会话
    同时更新会话的统计信息
    """
    try:
        # 验证会话归属
        chat_result = await db.execute(
            select(Chat).where(and_(Chat.id == chat_id, Chat.user_id == current_user.id))
        )
        chat = chat_result.scalar_one_or_none()
        
        if not chat:
            raise HTTPException(status_code=404, detail="聊天会话不存在")
        
        # 创建消息
        message = Message(
            chat_id=chat_id,
            role=message_data.role,
            content=message_data.content,
            attachments=message_data.attachments,
            prompt_tokens=message_data.prompt_tokens or 0,
            completion_tokens=message_data.completion_tokens or 0,
            finish_reason=message_data.finish_reason,
            reasoning_steps=message_data.reasoning_steps,
            mcp_tool_calls=message_data.mcp_tool_calls,
            citations=message_data.citations,
        )
        
        db.add(message)
        
        # 更新会话统计
        chat.message_count += 1
        chat.prompt_tokens += message_data.prompt_tokens or 0
        chat.completion_tokens += message_data.completion_tokens or 0
        
        # 如果是第一条用户消息，自动生成标题
        if chat.message_count == 1 and message_data.role == 'user':
            # 截取前30个字符作为标题
            chat.title = message_data.content[:30] + ('...' if len(message_data.content) > 30 else '')
        
        await db.commit()
        await db.refresh(message)
        
        logger.info(f"添加消息成功，会话: {chat_id}, 消息: {message.id}")
        
        return Response(
            code=200,
            message="添加成功",
            data=MessageResponse.model_validate(message)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"添加消息失败: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="添加消息失败")


# ==================== 批量操作 ====================

@router.delete("/chats", response_model=Response[dict])
async def delete_chats(
    chat_ids: List[int] = Query(..., description="要删除的会话ID列表"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    批量删除聊天会话
    """
    try:
        # 查询会话
        result = await db.execute(
            select(Chat).where(
                and_(
                    Chat.id.in_(chat_ids),
                    Chat.user_id == current_user.id
                )
            )
        )
        chats = result.scalars().all()
        
        # 删除会话
        for chat in chats:
            await db.delete(chat)
        
        await db.commit()
        
        logger.info(f"批量删除聊天会话成功，数量: {len(chats)}")
        
        return Response(
            code=200,
            message="删除成功",
            data={"deleted_count": len(chats)}
        )
        
    except Exception as e:
        logger.error(f"批量删除聊天会话失败: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="批量删除聊天会话失败")


@router.post("/chats/archive-all", response_model=Response[dict])
async def archive_all_chats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    归档所有非置顶会话
    """
    try:
        # 查询非置顶会话
        result = await db.execute(
            select(Chat).where(
                and_(
                    Chat.user_id == current_user.id,
                    Chat.is_pinned == False,
                    Chat.is_archived == False
                )
            )
        )
        chats = result.scalars().all()
        
        # 归档会话
        for chat in chats:
            chat.is_archived = True
        
        await db.commit()
        
        logger.info(f"归档所有会话成功，数量: {len(chats)}")
        
        return Response(
            code=200,
            message="归档成功",
            data={"archived_count": len(chats)}
        )
        
    except Exception as e:
        logger.error(f"归档所有会话失败: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="归档所有会话失败")
