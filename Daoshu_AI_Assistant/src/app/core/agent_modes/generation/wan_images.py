"""
万相图片生成服务模块
企业级优化版本
"""
from http import HTTPStatus
from typing import Optional, List

from dashscope.aigc.image_generation import ImageGeneration
from dashscope.api_entities.dashscope_response import Message

from app.utils import get_logger
from .config import (
    DASHSCOPE_API_KEY,
    WANXIANG_IMAGE_CONFIG,
    DEFAULT_NEGATIVE_PROMPT
)
from .utils import (
    TaskCreationError,
    TaskExecutionError,
    validate_prompt,
    validate_image_size
)

logger = get_logger(__name__)


def create_image_task(
        content: str,
        negative_prompt: Optional[str] = None,
        n: int = WANXIANG_IMAGE_CONFIG.default_count,
        size: Optional[str] = None
) -> Optional[object]:
    """
    创建万相图片生成任务
    :param content: 提示词
    :param negative_prompt: 反向提示词
    :param n: 生成数量
    :param size: 图片尺寸
    :return: 任务对象，失败抛出异常
    :raises TaskCreationError: 任务创建失败
    """
    if not validate_prompt(content):
        raise TaskCreationError("提示词不能为空")

    if size and not validate_image_size(size):
        size = WANXIANG_IMAGE_CONFIG.default_size

    try:
        message = Message(
            role="user",
            content=[{"text": content}]
        )

        response = ImageGeneration.async_call(
            model=WANXIANG_IMAGE_CONFIG.model,
            api_key=DASHSCOPE_API_KEY,
            messages=[message],
            negative_prompt=negative_prompt or DEFAULT_NEGATIVE_PROMPT,
            prompt_extend=WANXIANG_IMAGE_CONFIG.prompt_extend,
            watermark=WANXIANG_IMAGE_CONFIG.watermark,
            n=n,
            size=size or WANXIANG_IMAGE_CONFIG.default_size
        )

        if response.status_code == HTTPStatus.OK:
            task_id = response.output.task_id
            logger.info(f"✅ 万相图片任务创建成功 | TaskID: {task_id}")
            return response
        else:
            error_msg = f"任务创建失败 | Code: {response.code} | Msg: {response.message}"
            logger.error(error_msg)
            raise TaskCreationError(error_msg)

    except Exception as e:
        error_msg = f"创建任务异常: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise TaskCreationError(error_msg) from e


def _extract_image_urls(task_result) -> List[str]:
    """从任务结果中提取图片URL列表"""
    image_urls = []
    try:
        if not task_result or not hasattr(task_result.output, "choices"):
            return image_urls

        for choice in task_result.output.choices:
            content_list = choice.message.content
            if not content_list:
                continue

            image_url = content_list[0].get("image")
            if image_url:
                image_urls.append(image_url)
                logger.debug(f"提取图片URL: {image_url}")

    except Exception as e:
        logger.error(f"提取图片URL失败: {str(e)}")

    return image_urls


def wait_for_completion(task_response) -> List[str]:
    """
    等待万相任务执行完成并返回图片URL
    :return: 图片URL列表
    :raises TaskExecutionError: 任务执行失败
    """
    logger.info("等待万相图片任务执行完成...")

    try:
        status = ImageGeneration.wait(task=task_response, api_key=DASHSCOPE_API_KEY)
        task_status = status.output.task_status

        if task_status == "SUCCEEDED":
            image_urls = _extract_image_urls(status)
            logger.info(f"🎉 任务完成，获取 {len(image_urls)} 张图片URL")
            return image_urls
        else:
            error_msg = f"任务执行失败 | Status: {task_status}"
            logger.error(error_msg)
            raise TaskExecutionError(error_msg)

    except Exception as e:
        error_msg = f"等待任务异常: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise TaskExecutionError(error_msg) from e


def fetch_task_status(task) -> Optional[str]:
    """
    获取任务当前状态
    :return: 状态字符串，失败返回None
    """
    try:
        status = ImageGeneration.fetch(task=task, api_key=DASHSCOPE_API_KEY)
        if status.status_code == HTTPStatus.OK:
            task_status = status.output.task_status
            logger.info(f"任务状态: {task_status}")
            return task_status
        else:
            logger.error(f"获取状态失败 | Code: {status.code} | Msg: {status.message}")
            return None
    except Exception as e:
        logger.error(f"获取状态异常: {str(e)}")
        return None


def cancel_task(task) -> bool:
    """
    取消万相图片生成任务
    :return: 是否成功
    """
    try:
        response = ImageGeneration.cancel(task=task, api_key=DASHSCOPE_API_KEY)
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
        content: str,
        negative_prompt: Optional[str] = None,
        n: int = WANXIANG_IMAGE_CONFIG.default_count,
        size: Optional[str] = None
) -> List[str]:
    """
    一站式万相图片生成函数
    :return: 图片URL列表
    """
    task = create_image_task(content, negative_prompt, n, size)
    return wait_for_completion(task)


if __name__ == "__main__":
    CONTENT = "生成一个美女"
    try:
        image_urls = generate_images(content=CONTENT)
        print(f"图片URL列表: {image_urls}")
    except Exception as e:
        print(f"生成失败: {e}")
