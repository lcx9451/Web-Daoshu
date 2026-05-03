"""
语音聊天模块
对标豆包打电话聊天，支持完整的语音交互流程
使用阿里云语音识别和语音合成
"""
import asyncio
import base64
import io
import threading
import wave
from typing import Optional

import dashscope
from fastapi import WebSocket

from app.config import settings
from app.utils import get_logger

logger = get_logger(__name__)

TTS_SAMPLE_RATE = 24000  # TTS采样率
qwen_api_key = settings.QWEN_API_KEY
if qwen_api_key:
    dashscope.api_key = qwen_api_key


def pcm_to_wav_base64(pcm_data: bytes, sample_rate: int = TTS_SAMPLE_RATE) -> str:
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_data)
    return base64.b64encode(buf.getvalue()).decode('ascii')


class VoiceCall:
    def __init__(self, websocket: WebSocket, call_id: str):
        self.websocket = websocket
        self.call_id = call_id
        self.conversation_history = []
        self.is_running = False
        self._state_lock = threading.Lock()

    async def chat_with_llm(self, user_text: str, max_history: int = 20, temperature: float = 0.7,
                            max_tokens: int = 500) -> str:
        def _call_llm():
            return dashscope.Generation.call(
                model=settings.LLM_MODEL,
                messages=messages,
                result_format='message',
                temperature=temperature,
                max_tokens=max_tokens
            )

        try:
            logger.info(f"[VoiceChat] 用户输入: {user_text}")
            self.conversation_history.append({
                "role": "user",
                "content": user_text
            })

            if len(self.conversation_history) > max_history:
                self.conversation_history = self.conversation_history[-max_history:]

            system_prompt = {
                "role": "system",
                "content": "你是一个友好的AI助手，像真人一样和用户进行电话聊天。回答要简洁自然，口语化，不要太长。"
            }

            messages = [system_prompt] + self.conversation_history
            logger.info(f"[VoiceChat] 调用LLM: model={settings.LLM_MODEL}, history_count={len(messages)}")

            response = await asyncio.to_thread(_call_llm)
            logger.info(f"[VoiceChat] LLM响应: status={response.status_code}")

            if response.status_code == 200:
                assistant_text = response.output.choices[0]['message']['content']
                logger.info(f"[VoiceChat] AI回复: {assistant_text[:50]}...")
                self.conversation_history.append({
                    "role": "assistant",
                    "content": assistant_text
                })
                return assistant_text
            else:
                logger.error(f"千问API调用失败: {response.code} - {response.message}")
                return "抱歉，我现在有点忙，稍后再聊好吗？"

        except Exception as e:
            logger.error(f"LLM对话异常: {e}", exc_info=True)
            return "抱歉，我现在有点忙，稍后再聊好吗？"

    async def generate_tts(self, text: str, voice: str = "Cherry", language_type: str = "Chinese") -> Optional[str]:
        def _call_tts():
            response = dashscope.MultiModalConversation.call(
                model=settings.VOICE_TTS_MODEL,
                text=text,
                voice=voice,
                language_type=language_type,
                stream=True
            )
            chunks = []
            for chunk in response:
                if chunk.output is not None:
                    audio = chunk.output.audio
                    if audio.data is not None:
                        chunks.append(base64.b64decode(audio.data))
            return chunks

        try:
            logger.info(f"生成TTS: {text[:30]}...")
            pcm_chunks = await asyncio.to_thread(_call_tts)

            if pcm_chunks:
                pcm_data = b''.join(pcm_chunks)
                wav_b64 = pcm_to_wav_base64(pcm_data, TTS_SAMPLE_RATE)
                logger.info(f"TTS生成成功: {len(pcm_data)} bytes PCM -> {len(wav_b64)} chars base64 WAV")
                return wav_b64
            else:
                logger.error("TTS未返回音频数据")
                return None

        except Exception as e:
            logger.error(f"TTS生成异常: {e}")
            return None
