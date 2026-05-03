"""
多模态API端点
企业级优化版本
"""
import asyncio
import json
import tempfile
import uuid
from enum import Enum
from pathlib import Path
from typing import AsyncGenerator, Dict, Any, Optional

from fastapi import HTTPException, APIRouter, UploadFile, File, Form, Depends
from fastapi.responses import StreamingResponse

from app.config import settings
from app.api import get_current_user
from app.models import User
from app.schemas import VoiceChatTextRequest
from app.core.agent_modes.multimodal import (
    images_vl_tongyi,
    videos_vl_tongyi,
    files_tongyi,
)
from app.utils import VideoFrameExtractor
from app.utils import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/multimodal", tags=["多模态服务"])


class AssistantType(str, Enum):
    """文件助手类型枚举"""
    IMAGE = "image"
    VIDEO = "video"
    DOCUMENT = "document"


# ====================== SSE包装器 ======================
async def sse_stream_wrapper(
        async_gen: AsyncGenerator[Dict[str, Any], None]
) -> AsyncGenerator[str, None]:
    """
    标准SSE协议包装器
    严格遵循 data: {json}格式
    前端可直接 JSON.parse 解析
    适配 StreamProcessor 的各种输出类型
    """
    try:
        async for chunk in async_gen:
            if not chunk or not isinstance(chunk, dict):
                continue

            chunk_type = chunk.get("type")
            content = chunk.get("content", "")

            # 适配不同类型的输出
            if chunk_type in ["token_messages", "message_chunk", "rag_token", "vl_token"]:
                # 这些都是输出内容
                output_chunk = {"type": "content", "content": content}
                yield f"data: {json.dumps(output_chunk, ensure_ascii=False)}\n\n"
            elif chunk_type in ["thinking", "tool_messages", "messages", "updates"]:
                # 可以忽略这些，或者转换为适当的提示
                pass
            elif chunk_type == "error":
                # 错误处理
                output_chunk = {"type": "error", "content": content}
                yield f"data: {json.dumps(output_chunk, ensure_ascii=False)}\n\n"
            else:
                # 默认处理：如果有 content 字段就直接输出
                if content:
                    output_chunk = {"type": "content", "content": content}
                    yield f"data: {json.dumps(output_chunk, ensure_ascii=False)}\n\n"

    except Exception as e:
        logger.error("SSE流异常")
        error_data = {"type": "error", "content": f"流式输出中断：{str(e)}"}
        yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"


# ====================== 核心端点 ======================
@router.post("/stream-multimodal", summary="多模态统一流式接口")
async def stream_multimodal(
        type: AssistantType = Form(..., description="类型: image/video/document"),
        query: str = Form("", description="用户问题"),
        user_id: str = Form("default_user", description="用户ID"),
        thread_id: str = Form("default_thread", description="对话线程ID"),
        file: UploadFile = File(..., description="上传文件")
):
    """
    多模态统一流式接口
    - image: 调用图片视觉模型
    - video: 调用视频抽帧分析
    - document: 调用文档RAG问答
    """
    temp_file_path = None

    try:
        # 1. 保存上传文件
        file_suffix = Path(file.filename).suffix.lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_suffix) as f:
            f.write(await file.read())
            temp_file_path = f.name

        logger.info(f"收到文件: {file.filename}, 类型: {type.value}, 保存至: {temp_file_path}")

        # 2. 获取全局配置
        api_key = settings.MODEL_API_KEY
        images_model = settings.IMG_MODEL
        videos_model = settings.VL_MODEL
        rag_model = settings.LLM_MODEL

        # 3. 根据类型路由
        async_gen = None

        if type == AssistantType.IMAGE:
            question = [
                {"type": "image", "image": temp_file_path},
                {"type": "text", "text": query if query else "请描述这张图片"}
            ]
            async_gen = images_vl_tongyi(
                model=images_model,
                api_key=api_key,
                thread_id=thread_id,
                user_id=user_id,
                question=question
            )

        elif type == AssistantType.VIDEO:
            extractor = VideoFrameExtractor()
            video_frames = await extractor.get_vl_video_frames(
                video_path=temp_file_path,
                num_frames=4
            )
            question = [
                {"type": "video", "video": video_frames},
                {"type": "text", "text": query if query else "请描述视频内容"}
            ]
            async_gen = videos_vl_tongyi(
                model=videos_model,
                api_key=api_key,
                thread_id=thread_id,
                user_id=user_id,
                question=question
            )

        elif type == AssistantType.DOCUMENT:
            async_gen = files_tongyi(
                model=rag_model,
                api_key=api_key,
                thread_id=thread_id,
                user_id=user_id,
                question=query if query else "总结文档内容",
                file_path=temp_file_path
            )

        if not async_gen:
            raise HTTPException(status_code=400, detail=f"不支持的类型: {type}")

        # 4. 返回流式响应
        return StreamingResponse(
            sse_stream_wrapper(async_gen),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache, no-transform",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )

    except HTTPException:
        # 直接抛出已有的HTTP异常
        raise
    except Exception as e:
        logger.error(f"多模态服务异常: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="服务异常") from e
