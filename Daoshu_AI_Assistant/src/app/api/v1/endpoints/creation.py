"""
AI创作API端点
提供图片、视频、音频生成功能
"""
import asyncio
import uuid
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.core.agent_modes.generation import (
    tongyi_img_create,
    poll_task_status,
    wanxiang_img_create,
    wait_for_completion,
    sample_async_call_t2v,
    generate_tts_audio,
    TaskCreationError,
    TaskExecutionError,
    TaskTimeoutError,
    GenerationError
)
from app.utils import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/creation", tags=["AI创作服务"])


class GenerateType(str, Enum):
    """生成类型枚举"""
    TONGYI_IMAGE = "tongyi_image"
    WANXIANG_IMAGE = "wanxiang_image"
    VIDEO = "video"
    AUDIO = "audio"


class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


TASK_POOL: Dict[str, Dict[str, Any]] = {}


class GenerateRequest(BaseModel):
    """通用生成请求模型"""
    prompt: Optional[str] = Field(None, description="提示词")
    negative_prompt: Optional[str] = Field(None, description="反向提示词")
    user_id: str = Field("default_user", description="用户ID")
    size: Optional[str] = Field(None, description="尺寸")
    n: Optional[int] = Field(1, description="生成数量")
    audio_url: Optional[str] = Field(None, description="视频音频URL")
    duration: int = Field(10, description="视频时长")
    shot_type: str = Field("single", description="镜头类型")


class AudioGenerateRequest(BaseModel):
    """音频生成请求模型"""
    text: str = Field(..., description="合成文本")
    voice: Optional[str] = Field("Cherry", description="音色")
    user_id: str = Field("default_user", description="用户ID")


class TaskResponse(BaseModel):
    """任务响应模型"""
    task_id: str = Field(..., description="任务ID")
    status: TaskStatus = Field(..., description="任务状态")
    message: str = Field(..., description="消息")
    result: Optional[Any] = Field(None, description="结果")


def _create_task(task_type: GenerateType, data: dict) -> str:
    """创建任务（内部函数）"""
    task_id = f"{task_type.value}_{uuid.uuid4().hex[:16]}"
    TASK_POOL[task_id] = {
        "status": TaskStatus.PENDING,
        "type": task_type,
        "data": data,
        "result": None,
        "error": None,
        "create_time": datetime.now().isoformat()
    }
    return task_id


async def _execute_task(task_id: str) -> None:
    """执行任务（内部异步函数）"""
    task = TASK_POOL[task_id]
    task["status"] = TaskStatus.RUNNING
    data = task["data"]
    task_type = task["type"]

    logger.info(f"开始执行任务 | TaskID: {task_id} | Type: {task_type}")

    try:
        if task_type == GenerateType.TONGYI_IMAGE:
            task_obj = tongyi_img_create(
                prompt=data["prompt"],
                negative_prompt=data.get("negative_prompt"),
                n=data.get("n", 1),
                size=data.get("size")
            )
            image_urls = poll_task_status(task_obj)
            task["result"] = {"image_urls": image_urls, "image_count": len(image_urls)}

        elif task_type == GenerateType.WANXIANG_IMAGE:
            task_obj = wanxiang_img_create(
                content=data["prompt"],
                negative_prompt=data.get("negative_prompt"),
                n=data.get("n", 1),
                size=data.get("size")
            )
            image_urls = wait_for_completion(task_obj)
            task["result"] = {"image_urls": image_urls, "image_count": len(image_urls)}

        elif task_type == GenerateType.VIDEO:
            video_url = sample_async_call_t2v(
                prompt=data["prompt"],
                audio_url=data["audio_url"],
                size=data.get("size"),
                duration=data.get("duration", 10),
                negative_prompt=data.get("negative_prompt"),
                shot_type=data.get("shot_type", "single")
            )
            task["result"] = {"video_url": video_url}

        task["status"] = TaskStatus.SUCCEEDED
        logger.info(f"✅ 任务执行成功 | TaskID: {task_id}")

    except (TaskCreationError, TaskExecutionError, TaskTimeoutError, GenerationError) as e:
        task["status"] = TaskStatus.FAILED
        task["error"] = str(e)
        logger.error(f"❌ 任务执行失败 | TaskID: {task_id} | Error: {str(e)}")
    except Exception as e:
        task["status"] = TaskStatus.FAILED
        task["error"] = f"内部错误: {str(e)}"
        logger.error(f"❌ 任务执行异常 | TaskID: {task_id} | Error: {str(e)}", exc_info=True)


@router.post("/submit", response_model=TaskResponse, summary="提交AI生成任务")
async def submit_task(
        generate_type: GenerateType = Query(..., description="生成类型"),
        req: GenerateRequest = None
):
    """
    提交AI生成任务接口
    """
    if not req:
        raise HTTPException(status_code=400, detail="请求参数不能为空")

    req_data = req.model_dump()

    if generate_type == GenerateType.VIDEO and not req.audio_url:
        raise HTTPException(status_code=400, detail="视频生成必须提供audio_url")

    if generate_type != GenerateType.AUDIO and not req.prompt:
        raise HTTPException(status_code=400, detail="提示词不能为空")

    try:
        task_id = _create_task(generate_type, req_data)
        asyncio.create_task(_execute_task(task_id))

        logger.info(f"任务提交成功 | TaskID: {task_id} | Type: {generate_type}")

        return TaskResponse(
            task_id=task_id,
            status=TaskStatus.PENDING,
            message="任务已提交"
        )

    except Exception as e:
        logger.error(f"任务提交失败 | Error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="任务提交失败")


@router.get("/status/{task_id}", response_model=TaskResponse, summary="查询任务状态")
async def get_task_status(task_id: str):
    """
    查询任务状态接口
    """
    if task_id not in TASK_POOL:
        raise HTTPException(status_code=404, detail="任务不存在或已过期")

    task = TASK_POOL[task_id]
    error_msg = task.get("error")
    message = error_msg if error_msg is not None else "查询成功"

    return TaskResponse(
        task_id=task_id,
        status=task["status"],
        message=message,
        result=task.get("result")
    )


@router.post("/audio", summary="生成音频（同步）")
async def generate_audio_endpoint(request: AudioGenerateRequest):
    """
    音频生成接口（同步）
    """
    if not request.text or not request.text.strip():
        raise HTTPException(status_code=400, detail="合成文本不能为空")

    try:
        audio_url = await asyncio.to_thread(
            generate_tts_audio,
            text=request.text,
            voice=request.voice
        )
        return JSONResponse({
            "status": TaskStatus.SUCCEEDED.value,
            "audio_url": audio_url,
            "message": "音频合成成功"
        })
    except GenerationError as e:
        logger.error(f"音频生成失败 | Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"音频生成失败: {str(e)}")
    except Exception as e:
        logger.error(f"音频生成异常 | Error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="音频生成服务异常")


@router.delete("/{task_id}", summary="删除任务")
async def delete_task(task_id: str):
    """
    删除任务接口
    """
    if task_id in TASK_POOL:
        del TASK_POOL[task_id]
        logger.info(f"任务已删除 | TaskID: {task_id}")
        return {"message": "任务已删除"}
    raise HTTPException(status_code=404, detail="任务不存在")


class QwenImageRequest(BaseModel):
    """通义万相图片生成请求"""
    prompt: str = Field(..., description="提示词")
    negative_prompt: Optional[str] = Field(None, description="反向提示词")
    n: int = Field(3, description="生成数量")
    size: str = Field("1024*768", description="图片尺寸")


@router.post("/qwen-image", summary="通义万相图片生成")
async def qwen_image_endpoint(request: QwenImageRequest):
    """
    通义万相图片生成（兼容旧接口）
    """
    try:
        logger.info(f"通义万相图片生成 | Prompt: {request.prompt[:50]}...")
        task_obj = tongyi_img_create(
            prompt=request.prompt,
            negative_prompt=request.negative_prompt,
            n=request.n,
            size=request.size
        )
        image_urls = poll_task_status(task_obj)
        return JSONResponse({
            "code": 200,
            "message": "生成成功",
            "data": {
                "urls": image_urls
            }
        })
    except Exception as e:
        logger.error(f"通义万相图片生成失败 | Error: {str(e)}", exc_info=True)
        return JSONResponse({
            "code": 500,
            "message": f"生成失败: {str(e)}",
            "data": None
        }, status_code=500)


class WanImageRequest(BaseModel):
    """万相图片生成请求"""
    prompt: str = Field(..., description="提示词")
    negative_prompt: Optional[str] = Field(None, description="反向提示词")
    n: int = Field(3, description="生成数量")
    size: str = Field("1024*768", description="图片尺寸")


@router.post("/wan-image", summary="万相图片生成")
async def wan_image_endpoint(request: WanImageRequest):
    """
    万相图片生成（兼容旧接口）
    """
    try:
        logger.info(f"万相图片生成 | Prompt: {request.prompt[:50]}...")
        task_obj = wanxiang_img_create(
            content=request.prompt,
            negative_prompt=request.negative_prompt,
            n=request.n,
            size=request.size
        )
        image_urls = wait_for_completion(task_obj)
        return JSONResponse({
            "code": 200,
            "message": "生成成功",
            "data": {
                "urls": image_urls
            }
        })
    except Exception as e:
        logger.error(f"万相图片生成失败 | Error: {str(e)}", exc_info=True)
        return JSONResponse({
            "code": 500,
            "message": f"生成失败: {str(e)}",
            "data": None
        }, status_code=500)


class WanVideoRequest(BaseModel):
    """万相视频生成请求"""
    prompt: str = Field(..., description="提示词")
    audio_url: Optional[str] = Field(None, description="音频URL")
    negative_prompt: Optional[str] = Field(None, description="反向提示词")
    duration: int = Field(10, description="视频时长")
    size: str = Field("1280*720", description="视频尺寸")
    shot_type: str = Field("normal", description="镜头类型")


@router.post("/wan-video", summary="万相视频生成")
async def wan_video_endpoint(request: WanVideoRequest):
    """
    万相视频生成（兼容旧接口）
    """
    try:
        logger.info(f"万相视频生成 | Prompt: {request.prompt[:50]}...")
        video_url = sample_async_call_t2v(
            prompt=request.prompt,
            audio_url=request.audio_url,
            size=request.size,
            duration=request.duration,
            negative_prompt=request.negative_prompt,
            shot_type=request.shot_type
        )
        return JSONResponse({
            "code": 200,
            "message": "生成成功",
            "data": {
                "url": video_url
            }
        })
    except Exception as e:
        logger.error(f"万相视频生成失败 | Error: {str(e)}", exc_info=True)
        return JSONResponse({
            "code": 500,
            "message": f"生成失败: {str(e)}",
            "data": None
        }, status_code=500)


class QwenTTSRequest(BaseModel):
    """通义TTS语音合成请求"""
    text: str = Field(..., description="合成文本")
    voice: str = Field("Cherry", description="音色")


@router.post("/qwen-tts", summary="通义TTS语音合成")
async def qwen_tts_endpoint(request: QwenTTSRequest):
    """
    通义TTS语音合成（兼容旧接口）
    """
    try:
        logger.info(f"通义TTS语音合成 | Text: {request.text[:50]}...")
        audio_url = await asyncio.to_thread(
            generate_tts_audio,
            text=request.text,
            voice=request.voice
        )
        return JSONResponse({
            "code": 200,
            "message": "合成成功",
            "data": {
                "url": audio_url
            }
        })
    except Exception as e:
        logger.error(f"通义TTS语音合成失败 | Error: {str(e)}", exc_info=True)
        return JSONResponse({
            "code": 500,
            "message": f"合成失败: {str(e)}",
            "data": None
        }, status_code=500)
