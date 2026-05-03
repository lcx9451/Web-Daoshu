"""
AI生成服务通用工具模块
提供统一的异常处理、下载功能等
"""
import time
import uuid
from http import HTTPStatus
from pathlib import Path, PurePosixPath
from typing import Optional, List
from urllib.parse import urlparse, unquote

import requests

from app.utils import get_logger
from .config import (
    DOWNLOAD_CONFIG,
    IMAGES_SAVE_DIR,
    VIDEOS_SAVE_DIR
)

logger = get_logger(__name__)


# ===================== 自定义异常类 =====================
class GenerationError(Exception):
    """AI生成服务基础异常"""
    pass


class TaskCreationError(GenerationError):
    """任务创建失败异常"""
    pass


class TaskExecutionError(GenerationError):
    """任务执行失败异常"""
    pass


class TaskTimeoutError(GenerationError):
    """任务超时异常"""
    pass


class DownloadError(GenerationError):
    """下载失败异常"""
    pass


# ===================== 下载工具函数 =====================
def download_file(
        url: str,
        save_dir: Path,
        filename: Optional[str] = None,
        is_video: bool = False
) -> Optional[Path]:
    """
    通用文件下载函数
    :param url: 下载链接
    :param save_dir: 保存目录
    :param filename: 文件名（可选）
    :param is_video: 是否为视频（影响超时设置）
    :return: 保存的文件路径，失败返回None
    """
    if not url or not url.startswith(("http://", "https://")):
        logger.error(f"无效的URL: {url}")
        return None

    if not save_dir.exists() or not save_dir.is_dir():
        logger.error(f"保存目录不存在: {save_dir}")
        return None

    if not filename:
        ext = "mp4" if is_video else "png"
        unique_id = f"{int(time.time())}_{uuid.uuid4().hex[:8]}"
        prefix = "video" if is_video else "image"
        filename = f"{prefix}_{unique_id}.{ext}"

    save_path = save_dir / filename
    timeout = DOWNLOAD_CONFIG.timeout if is_video else DOWNLOAD_CONFIG.image_timeout

    for retry in range(DOWNLOAD_CONFIG.max_retry):
        try:
            response = requests.get(
                url,
                stream=True,
                timeout=timeout,
                headers={"User-Agent": "DaoshuAI/1.0"}
            )
            response.raise_for_status()

            with open(save_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=DOWNLOAD_CONFIG.chunk_size):
                    if chunk:
                        f.write(chunk)

            if save_path.exists() and save_path.stat().st_size > 0:
                logger.info(f"✅ 文件下载成功: {save_path}")
                return save_path
            else:
                raise DownloadError("下载的文件为空或损坏")

        except requests.exceptions.RequestException as e:
            logger.warning(f"🔄 第{retry + 1}次下载失败: {str(e)}")
            if retry == DOWNLOAD_CONFIG.max_retry - 1:
                if save_path.exists():
                    save_path.unlink()
                logger.error(f"❌ 下载重试耗尽: {url}")
        except Exception as e:
            logger.error(f"❌ 文件保存失败: {str(e)}")
            if save_path.exists():
                save_path.unlink()
            break

    return None


def extract_filename_from_url(url: str) -> str:
    """从URL中提取文件名"""
    return PurePosixPath(unquote(urlparse(url).path)).parts[-1]


def download_image(image_url: str) -> Optional[Path]:
    """下载图片（便捷函数）"""
    return download_file(image_url, IMAGES_SAVE_DIR, is_video=False)


def download_video(video_url: str) -> Optional[Path]:
    """下载视频（便捷函数）"""
    return download_file(video_url, VIDEOS_SAVE_DIR, is_video=True)


# ===================== 通用验证函数 =====================
def validate_prompt(prompt: str) -> bool:
    """验证提示词有效性"""
    if not prompt or not prompt.strip():
        logger.warning("提示词为空")
        return False
    return True


def validate_image_size(size: str) -> bool:
    """验证图片尺寸格式"""
    if not size or "*" not in size:
        return False
    try:
        width, height = map(int, size.split("*"))
        return width > 0 and height > 0
    except (ValueError, TypeError):
        return False


def validate_video_duration(duration: int) -> bool:
    """验证视频时长"""
    return isinstance(duration, int) and 5 <= duration <= 60


def validate_voice_type(voice: str) -> bool:
    """验证音色类型"""
    valid_voices = ["Cherry", "Zhiming", "Zhiya", "Aixia", "Aiqi", "Aijing", "Yina"]
    return voice in valid_voices
