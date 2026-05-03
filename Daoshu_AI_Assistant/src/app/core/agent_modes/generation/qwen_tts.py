"""
通义TTS音频生成服务模块
企业级优化版本
"""

import dashscope

from app.config import settings
from app.utils import get_logger
from .config import (
    QWEN_TTS_CONFIG
)
from .utils import (
    GenerationError,
    validate_voice_type
)

logger = get_logger(__name__)


dashscope.base_http_api_url = settings.QWEN_BASE_URL
dashscope.api_key = settings.MODEL_API_KEY

def generate_audio(
        text: str,
        voice: str = QWEN_TTS_CONFIG.default_voice
) -> str:
    """
    TTS语音合成函数
    :param text: 合成文本
    :param voice: 音色
    :return: 音频URL
    :raises GenerationError: 生成失败
    """
    if not text or not text.strip():
        raise GenerationError("合成文本不能为空")

    if not validate_voice_type(voice):
        logger.warning(f"音色 {voice} 不在推荐列表中，使用默认音色")
        voice = QWEN_TTS_CONFIG.default_voice

    try:
        response = dashscope.MultiModalConversation.call(
            model=QWEN_TTS_CONFIG.model,
            text=text,
            voice=voice
        )

        if response.status_code != 200:
            error_msg = f"TTS调用失败 | Status: {response.status_code} | Msg: {response.message}"
            logger.error(error_msg)
            raise GenerationError(error_msg)

        audio_url = response.output.audio.url
        if not audio_url:
            raise GenerationError("未获取到音频URL")

        logger.info(f"✅ TTS合成成功 | Voice: {voice} | URL: {audio_url}")
        return audio_url

    except GenerationError:
        raise
    except Exception as e:
        error_msg = f"TTS合成异常: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise GenerationError(error_msg) from e


if __name__ == "__main__":
    TEXT = "那我来给大家推荐一款T恤，这款真的超级好看"
    try:
        audio_url = generate_audio(text=TEXT, voice="Cherry")
        print(f"音频URL: {audio_url}")
    except Exception as e:
        print(f"合成失败: {e}")
