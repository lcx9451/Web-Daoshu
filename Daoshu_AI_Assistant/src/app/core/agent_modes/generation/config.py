"""
AI生成服务统一配置模块
集中管理所有生成服务的配置和常量
"""
from dataclasses import dataclass
from pathlib import Path

from app.config import settings, BASE_DIR
from app.utils import get_logger

logger = get_logger(__name__)

# ===================== DashScope 全局配置 =====================
import dashscope

dashscope.base_http_api_url = settings.QWEN_BASE_URL
DASHSCOPE_API_KEY = settings.QWEN_API_KEY

# ===================== 通用常量配置 =====================
DEFAULT_NEGATIVE_PROMPT = "低分辨率，低画质，肢体畸形，手指畸形，画面过饱和，蜡像感，人脸无细节，过度光滑，画面具有AI感。构图混乱。文字模糊，扭曲。"

# ===================== 目录配置 =====================
BASE_DATA_DIR: Path = BASE_DIR / "data"
IMAGES_SAVE_DIR: Path = BASE_DATA_DIR / "generated_images"
VIDEOS_SAVE_DIR: Path = BASE_DATA_DIR / "generated_videos"

# 确保目录存在
for dir_path in [IMAGES_SAVE_DIR, VIDEOS_SAVE_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)


# ===================== 各服务数据类配置 =====================
@dataclass
class ImageGenerationConfig:
    """图片生成服务配置"""
    model: str
    default_size: str
    default_count: int = 1
    prompt_extend: bool = True
    watermark: bool = False


@dataclass
class VideoGenerationConfig:
    """视频生成服务配置"""
    model: str
    default_size: str = "1280*720"
    default_duration: int = 10
    default_shot_type: str = "single"
    prompt_extend: bool = True
    watermark: bool = False
    seed: int = 12345


@dataclass
class TTSGenerationConfig:
    """TTS音频生成服务配置"""
    model: str
    default_voice: str = "Cherry"


@dataclass
class DownloadConfig:
    """下载配置"""
    max_retry: int = 3
    timeout: int = 600
    chunk_size: int = 8192
    image_timeout: int = 30


# ===================== 各服务配置实例 =====================
QWEN_IMAGE_CONFIG = ImageGenerationConfig(
    model=settings.QWEN_IMAGES_MODEL,
    default_size="1664*928"
)

WANXIANG_IMAGE_CONFIG = ImageGenerationConfig(
    model=settings.WAN_IMAGES_MODEL,
    default_size="1280*1280"
)

WANXIANG_VIDEO_CONFIG = VideoGenerationConfig(
    model=settings.WAN_VIDEOS_MODEL
)

QWEN_TTS_CONFIG = TTSGenerationConfig(
    model=settings.QWEN_TTS_MODEL
)

DOWNLOAD_CONFIG = DownloadConfig()

# ===================== 轮询配置 =====================
POLL_INTERVAL: int = 5
MAX_POLL_TIMEOUT: int = 60

# ===================== 初始化日志 =====================
logger.info("✅ AI生成服务配置模块加载完成")
