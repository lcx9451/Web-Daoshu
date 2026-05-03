"""
通义万相图片生成服务模块
企业级优化版本
"""
import time
from http import HTTPStatus
from typing import Optional, List

from dashscope import ImageSynthesis

from app.utils import get_logger
from .config import (
    DASHSCOPE_API_KEY,
    QWEN_IMAGE_CONFIG,
    DEFAULT_NEGATIVE_PROMPT,
    POLL_INTERVAL,
    MAX_POLL_TIMEOUT
)
from .utils import (
    TaskCreationError,
    TaskExecutionError,
    TaskTimeoutError,
    validate_prompt,
    validate_image_size
)

logger = get_logger(__name__)


def create_image_task(
        prompt: str,
        negative_prompt: Optional[str] = None,
        n: int = QWEN_IMAGE_CONFIG.default_count,
        size: Optional[str] = None
) -> Optional[object]:
    """
    创建通义万相图片生成任务
    :param prompt: 提示词
    :param negative_prompt: 反向提示词
    :param n: 生成数量
    :param size: 图片尺寸
    :return: 任务对象，失败抛出异常
    :raises TaskCreationError: 任务创建失败
    """
    if not validate_prompt(prompt):
        raise TaskCreationError("提示词不能为空")

    if size and not validate_image_size(size):
        size = QWEN_IMAGE_CONFIG.default_size

    try:
        response = ImageSynthesis.async_call(
            api_key=DASHSCOPE_API_KEY,
            model=QWEN_IMAGE_CONFIG.model,
            prompt=prompt,
            negative_prompt=negative_prompt or DEFAULT_NEGATIVE_PROMPT,
            n=n,
            size=size or QWEN_IMAGE_CONFIG.default_size,
            prompt_extend=QWEN_IMAGE_CONFIG.prompt_extend,
            watermark=QWEN_IMAGE_CONFIG.watermark
        )

        if response.status_code == HTTPStatus.OK:
            task_id = response.output.task_id
            logger.info(f"✅ 通义图片任务创建成功 | TaskID: {task_id}")
            return response
        else:
            error_msg = f"任务创建失败 | Code: {response.code} | Msg: {response.message}"
            logger.error(error_msg)
            raise TaskCreationError(error_msg)

    except Exception as e:
        error_msg = f"创建任务异常: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise TaskCreationError(error_msg) from e


def poll_task_and_get_urls(
        task: object,
        timeout: int = MAX_POLL_TIMEOUT
) -> List[str]:
    """
    轮询任务状态并获取图片URL列表
    :param task: 任务对象
    :param timeout: 超时时间
    :return: 图片URL列表
    :raises TaskTimeoutError: 任务超时
    :raises TaskExecutionError: 任务执行失败
    """
    start_time = time.time()
    logger.info("开始轮询通义图片任务状态...")

    while True:
        if time.time() - start_time > timeout:
            error_msg = f"轮询超时 ({timeout}s)，任务未完成"
            logger.error(error_msg)
            raise TaskTimeoutError(error_msg)

        try:
            status_rsp = ImageSynthesis.fetch(task, api_key=DASHSCOPE_API_KEY)
        except Exception as e:
            logger.warning(f"查询状态异常: {str(e)}，稍后重试")
            time.sleep(POLL_INTERVAL)
            continue

        if status_rsp.status_code != HTTPStatus.OK:
            error_msg = f"获取状态失败 | Code: {status_rsp.code} | Msg: {status_rsp.message}"
            logger.error(error_msg)
            raise TaskExecutionError(error_msg)

        task_status = status_rsp.output.task_status
        logger.debug(f"当前任务状态: {task_status}")

        if task_status == "SUCCEEDED":
            image_urls = [result.url for result in status_rsp.output.results]
            logger.info(f"🎉 任务完成，获取 {len(image_urls)} 张图片URL")
            return image_urls

        elif task_status == "FAILED":
            error_msg = f"任务执行失败: {status_rsp.message}"
            logger.error(error_msg)
            raise TaskExecutionError(error_msg)

        elif task_status in ["PENDING", "RUNNING"]:
            time.sleep(POLL_INTERVAL)
            continue

        elif task_status == "CANCELED":
            error_msg = "任务已被取消"
            logger.info(error_msg)
            raise TaskExecutionError(error_msg)

        else:
            logger.warning(f"未知状态: {task_status}，继续轮询")
            time.sleep(POLL_INTERVAL)


def cancel_task(task: object) -> bool:
    """
    取消图片生成任务
    :param task: 任务对象
    :return: 是否成功
    """
    try:
        response = ImageSynthesis.cancel(task, api_key=DASHSCOPE_API_KEY)
        if response.status_code == HTTPStatus.OK:
            logger.info(f"✅ 任务取消成功 | Status: {response.output.task_status}")
            return True
        else:
            logger.error(f"❌ 取消失败 | Code: {response.code} | Msg: {response.message}")
            return False
    except Exception as e:
        logger.error(f"❌ 取消任务异常: {str(e)}")
        return False


def generate_images(
        prompt: str,
        negative_prompt: Optional[str] = None,
        n: int = QWEN_IMAGE_CONFIG.default_count,
        size: Optional[str] = None
) -> List[str]:
    """
    一站式图片生成函数（创建任务 + 轮询结果）
    :return: 图片URL列表
    """
    task = create_image_task(prompt, negative_prompt, n, size)
    return poll_task_and_get_urls(task)


if __name__ == "__main__":
    PROMPT = "生成一个中国风美女"
    try:
        image_urls = generate_images(prompt=PROMPT)
        print(f"图片URL列表: {image_urls}")
    except Exception as e:
        print(f"生成失败: {e}")
