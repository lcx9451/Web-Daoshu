"""
AI生成服务模块
提供图片、视频、音频等生成功能
"""
from .qwen_images import (
    create_image_task as tongyi_img_create,
    poll_task_and_get_urls as poll_task_status,
    generate_images,
    cancel_task
)
from .wan_images import (
    create_image_task as wanxiang_img_create,
    wait_for_completion,
    generate_images as wanxiang_generate_images,
    fetch_task_status,
    cancel_task as wanxiang_cancel_task
)
from .wan_videos import (
    create_video_task,
    wait_for_completion as wait_video_completion,
    generate_video,
    sample_async_call_t2v
)
from .qwen_tts import (
    generate_audio,
    generate_audio as generate_tts_audio
)
from .utils import (
    GenerationError,
    TaskCreationError,
    TaskExecutionError,
    TaskTimeoutError,
    DownloadError,
    download_image,
    download_video,
    download_file
)
from .config import (
    QWEN_IMAGE_CONFIG,
    WANXIANG_IMAGE_CONFIG,
    WANXIANG_VIDEO_CONFIG,
    QWEN_TTS_CONFIG
)

__all__ = [
    "tongyi_img_create",
    "poll_task_status",
    "generate_images",
    "wanxiang_img_create",
    "wait_for_completion",
    "wanxiang_generate_images",
    "fetch_task_status",
    "create_video_task",
    "wait_video_completion",
    "generate_video",
    "sample_async_call_t2v",
    "generate_audio",
    "generate_tts_audio",
    "cancel_task",
    "wanxiang_cancel_task",
    "GenerationError",
    "TaskCreationError",
    "TaskExecutionError",
    "TaskTimeoutError",
    "DownloadError",
    "download_image",
    "download_video",
    "download_file",
    "QWEN_IMAGE_CONFIG",
    "WANXIANG_IMAGE_CONFIG",
    "WANXIANG_VIDEO_CONFIG",
    "QWEN_TTS_CONFIG"
]
