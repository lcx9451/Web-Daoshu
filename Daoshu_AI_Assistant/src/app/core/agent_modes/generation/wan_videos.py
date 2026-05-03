"""
万相视频生成服务模块
企业级优化版本
"""
from http import HTTPStatus
from typing import Optional

from dashscope import VideoSynthesis

from app.utils import get_logger
from .config import (
    DASHSCOPE_API_KEY,
    WANXIANG_VIDEO_CONFIG,
    DEFAULT_NEGATIVE_PROMPT
)
from .utils import (
    TaskCreationError,
    TaskExecutionError,
    validate_prompt,
    validate_image_size,
    validate_video_duration
)

logger = get_logger(__name__)


def create_video_task(
        prompt: str,
        audio_url: Optional[str] = None,
        size: Optional[str] = None,
        duration: int = WANXIANG_VIDEO_CONFIG.default_duration,
        negative_prompt: Optional[str] = None,
        shot_type: str = WANXIANG_VIDEO_CONFIG.default_shot_type
) -> Optional[object]:
    """
    创建万相视频生成任务
    :param prompt: 提示词
    :param audio_url: 音频URL
    :param size: 视频尺寸
    :param duration: 视频时长（秒）
    :param negative_prompt: 反向提示词
    :param shot_type: 镜头类型
    :return: 任务对象
    :raises TaskCreationError: 任务创建失败
    """
    if not validate_prompt(prompt):
        raise TaskCreationError("提示词不能为空")

    if size and not validate_image_size(size):
        size = WANXIANG_VIDEO_CONFIG.default_size

    if not validate_video_duration(duration):
        duration = WANXIANG_VIDEO_CONFIG.default_duration

    try:
        response = VideoSynthesis.async_call(
            api_key=DASHSCOPE_API_KEY,
            model=WANXIANG_VIDEO_CONFIG.model,
            prompt=prompt,
            audio_url=audio_url,
            size=size or WANXIANG_VIDEO_CONFIG.default_size,
            duration=duration,
            negative_prompt=negative_prompt or DEFAULT_NEGATIVE_PROMPT,
            prompt_extend=WANXIANG_VIDEO_CONFIG.prompt_extend,
            shot_type=shot_type,
            watermark=WANXIANG_VIDEO_CONFIG.watermark,
            seed=WANXIANG_VIDEO_CONFIG.seed
        )

        if response.status_code == HTTPStatus.OK:
            task_id = response.output.task_id
            logger.info(f"✅ 万相视频任务创建成功 | TaskID: {task_id}")
            return response
        else:
            error_msg = f"任务创建失败 | Code: {response.code} | Msg: {response.message}"
            logger.error(error_msg)
            raise TaskCreationError(error_msg)

    except Exception as e:
        error_msg = f"创建任务异常: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise TaskCreationError(error_msg) from e


def _extract_video_url(task_result) -> Optional[str]:
    """从任务结果中提取视频URL"""
    video_url = None
    try:
        if hasattr(task_result.output, "video_url"):
            video_url = task_result.output.video_url
        elif hasattr(task_result.output, "results"):
            video_url = task_result.output.results[0].url
    except Exception as e:
        logger.error(f"提取视频URL失败: {str(e)}")

    return video_url


def wait_for_completion(task_response) -> Optional[str]:
    """
    等待视频任务执行完成并返回视频URL
    :return: 视频URL
    :raises TaskExecutionError: 任务执行失败
    """
    logger.info("等待万相视频任务执行完成...")

    try:
        status = VideoSynthesis.wait(task=task_response, api_key=DASHSCOPE_API_KEY)

        if status.status_code != HTTPStatus.OK:
            error_msg = f"任务执行失败 | Code: {status.code} | Msg: {status.message}"
            logger.error(error_msg)
            raise TaskExecutionError(error_msg)

        video_url = _extract_video_url(status)
        if video_url:
            logger.info(f"🎉 视频生成成功 | URL: {video_url}")
            return video_url
        else:
            error_msg = "未获取到视频URL"
            logger.error(error_msg)
            raise TaskExecutionError(error_msg)

    except Exception as e:
        if isinstance(e, TaskExecutionError):
            raise
        error_msg = f"等待任务异常: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise TaskExecutionError(error_msg) from e


def generate_video(
        prompt: str,
        audio_url: Optional[str] = None,
        size: Optional[str] = None,
        duration: int = WANXIANG_VIDEO_CONFIG.default_duration,
        negative_prompt: Optional[str] = None,
        shot_type: str = WANXIANG_VIDEO_CONFIG.default_shot_type
) -> Optional[str]:
    """
    一站式视频生成函数
    :return: 视频URL
    """
    task = create_video_task(prompt, audio_url, size, duration, negative_prompt, shot_type)
    return wait_for_completion(task)


def sample_async_call_t2v(
        prompt: str,
        audio_url: str,
        size: Optional[str] = None,
        duration: int = WANXIANG_VIDEO_CONFIG.default_duration,
        negative_prompt: Optional[str] = None,
        shot_type: str = WANXIANG_VIDEO_CONFIG.default_shot_type
) -> Optional[str]:
    """
    向后兼容的视频生成函数
    """
    return generate_video(prompt, audio_url, size, duration, negative_prompt, shot_type)


if __name__ == "__main__":
    PROMPT = "一个史诗级可爱的场景"
    AUDIO_URL = "https://help-static-aliyun-doc.aliyuncs.com/file-manage-files/zh-CN/20250923/hbiayh/%E4%BB%8E%E5%86%9B%E8%A1%8C.mp3"

    try:
        video_url = generate_video(
            prompt=PROMPT,
            audio_url=AUDIO_URL,
            size="1280*720",
            duration=10
        )
        print(f"视频URL: {video_url}")
    except Exception as e:
        print(f"生成失败: {e}")
