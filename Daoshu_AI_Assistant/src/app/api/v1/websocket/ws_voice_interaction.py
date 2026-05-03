# AI电话聊天 WebSocket
import asyncio
import json
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Dict, Optional, Any

import dashscope
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.config import settings
from app.core.agent_modes.multimodal.voice_interaction import VoiceCall
from app.utils import get_logger, add_connection, send_ws_message, remove_connection

logger = get_logger(__name__)

# 基础配置
router = APIRouter(prefix="/voice", tags=["AI电话聊天"])

HEARTBEAT_INTERVAL = 30
CONNECTION_TIMEOUT = 300
MAX_AUDIO_SIZE = 50 * 1024 * 1024

# 连接上下文存储
_connection_contexts: Dict[str, "ConnectionContext"] = {}
_context_lock = threading.RLock()


# class VoiceMessageType(str, Enum):
#     # 客户端 -> 服务器
#     AUDIO_START = "audio_start"
#     AUDIO_CHUNK = "audio_chunk"
#     AUDIO_END = "audio_end"
#     VOICE_CONFIG = "voice_config"
#     TEXT = "text"
#     # 服务器 -> 客户端
#     CONNECT = "connect"
#     STATUS = "status"
#     ASR_RESULT = "asr_result"
#     LLM_CHUNK = "llm_chunk"
#     LLM_COMPLETE = "llm_complete"
#     TTS_RESULT = "tts_result"
#     ERROR = "error"
#     END = "end"
#     HEARTBEAT = "heartbeat"
#
#
# class VoiceChatStatus(str, Enum):
#     IDLE = "idle"
#     LISTENING = "listening"
#     RECOGNIZING = "recognizing"
#     THINKING = "thinking"
#     SPEAKING = "speaking"
#     DONE = "done"


# @dataclass
# class VoiceConfigData:
#     voice: Optional[str] = None
#     speed: Optional[float] = None
#     volume: Optional[float] = None
#     return_audio: bool = True


@dataclass
class ConnectionContext:
    connection_id: str
    websocket: WebSocket
    thread_id: str
    user_id: Optional[str] = None
    start_time: float = field(default_factory=time.perf_counter)
    last_active_time: float = field(default_factory=time.perf_counter)
    end_time: float = 0.0


async def send_heartbeat(context: ConnectionContext):
    try:
        await send_ws_message(
            websocket=context.websocket,
            msg_type="heartbeat",
            content="ping",
            connection_id=context.connection_id,
            extra={"timestamp": time.time()}
        )
        logger.debug(f"💓 发送心跳包：{context.connection_id}")
    except Exception as e:
        logger.error(f"❌ 发送心跳失败：{context.connection_id} - {str(e)}")


async def heartbeat_loop(context: ConnectionContext) -> None:
    while True:
        try:
            await asyncio.sleep(HEARTBEAT_INTERVAL)
            if time.perf_counter() - context.last_active_time > CONNECTION_TIMEOUT:
                logger.warning(f"⏰ 连接超时，强制断开: {context.connection_id}")
                await context.websocket.close(code=1008, reason="Connection timeout")
                break
            await send_heartbeat(context)
        except WebSocketDisconnect:
            break
        except Exception as e:
            logger.error(f"❌ 心跳循环异常: {context.connection_id} - {str(e)}", exc_info=True)
            break


async def validate_client_message(raw_data: str, connection_id: str, websocket: WebSocket) -> Optional[Any]:
    if not raw_data:
        logger.warning(f"📩 空消息: {connection_id}")
        return None

    try:
        msg_dict = json.loads(raw_data)

        return msg_dict

    except json.JSONDecodeError as e:
        await send_ws_message(
            websocket=websocket,
            msg_type="error",
            content=f"JSON解析失败: {str(e)}",
            connection_id=connection_id
        )
        return None


async def handle_chat_request(context: ConnectionContext, chat_msg, call):
    """处理聊天请求（核心业务逻辑）"""
    try:
        # ===================== 1. 路由决策（大脑） =====================
        logger.info(f"[用户输入] {chat_msg}")
        message_type = chat_msg.get("type")
        if message_type == "start":
            dashscope.api_key = settings.QWEN_API_KEY
            call.is_running = True
            call.conversation_history = []

            await send_ws_message(
                websocket=context.websocket,
                msg_type="status",
                content="ready",
                connection_id=context.connection_id,
                extra={
                    "status": "ready"
                }
            )

            welcome_text = "你好呀，我是小彩，很高兴和你聊天！"
            try:
                audio_b64 = await call.generate_tts(welcome_text)
                if audio_b64:
                    await send_ws_message(
                        websocket=context.websocket,
                        msg_type="tts",
                        content=welcome_text,
                        connection_id=context.connection_id,
                        extra={
                            "audio": audio_b64
                        }
                    )
                else:
                    logger.warning(f"欢迎语TTS生成失败，使用fallback: {context.connection_id}")
                    await send_ws_message(
                        websocket=context.websocket,
                        msg_type="tts_fallback",
                        content=welcome_text,
                        connection_id=context.connection_id,
                        extra={
                            "text": welcome_text
                        }
                    )
            except Exception as e:
                logger.error(f"欢迎语TTS失败: {e}")
                await send_ws_message(
                    websocket=context.websocket,
                    msg_type="tts_fallback",
                    content=welcome_text,
                    connection_id=context.connection_id,
                    extra={
                        "text": welcome_text
                    }
                )
            await send_ws_message(
                websocket=context.websocket,
                msg_type="status",
                content="listening",
                connection_id=context.connection_id,
                extra={
                    "status": "listening"
                }
            )

        elif message_type == "audio":

            user_text = chat_msg.get("text", "")
            if user_text:
                await send_ws_message(
                    websocket=context.websocket,
                    msg_type="transcript",
                    content=user_text,
                    connection_id=context.connection_id,
                    extra={
                        "final": True
                    }
                )

                if any(word in user_text for word in ["再见", "拜拜", "挂了", "结束"]):
                    goodbye_text = "好的，拜拜，下次再聊！"
                    audio_b64 = await call.generate_tts(goodbye_text)
                    if audio_b64:
                        await send_ws_message(
                            websocket=context.websocket,
                            msg_type="tts",
                            content=goodbye_text,
                            connection_id=context.connection_id,
                            extra={
                                "audio": audio_b64
                            }
                        )
                    else:
                        await send_ws_message(
                            websocket=context.websocket,
                            msg_type="tts_fallback",
                            content=goodbye_text,
                            connection_id=context.connection_id,
                            extra={
                                "text": goodbye_text
                            }
                        )
                    total_time = round(time.perf_counter() - context.start_time, 2)
                    await send_ws_message(
                        websocket=context.websocket,
                        msg_type="status",
                        content="ended",
                        connection_id=context.connection_id,
                        extra={
                            "status": "ended"
                        }
                    )
                    await send_ws_message(
                        websocket=context.websocket,
                        msg_type="end",
                        content="对话完成",
                        connection_id=context.connection_id,
                        extra={
                            "total_time": total_time,
                            "thread_id": context.thread_id,
                        }
                    )
                    logger.info(f"✅ 对话完成：{context.connection_id}（耗时：{total_time}秒）")
                    return

                await send_ws_message(
                    websocket=context.websocket,
                    msg_type="status",
                    content="thinking",
                    connection_id=context.connection_id,
                    extra={
                        "status": "thinking"
                    }
                )

                try:
                    assistant_text = await call.chat_with_llm(user_text)
                    if not assistant_text:
                        assistant_text = "抱歉，我没有听清，请再说一遍。"
                except Exception as e:
                    logger.error(f"LLM调用失败: {e}")
                    assistant_text = "抱歉，服务暂时不可用，请稍后再试。"

                await send_ws_message(
                    websocket=context.websocket,
                    msg_type="response",
                    content=assistant_text,
                    connection_id=context.connection_id,
                    extra={
                        "text": assistant_text
                    }
                )

                try:
                    audio_b64 = await call.generate_tts(assistant_text)
                    if audio_b64:
                        await send_ws_message(
                            websocket=context.websocket,
                            msg_type="tts",
                            content=assistant_text,
                            connection_id=context.connection_id,
                            extra={
                                "audio": audio_b64
                            }
                        )
                    else:
                        logger.warning(f"TTS生成失败，使用fallback: {context.connection_id}")
                        await send_ws_message(
                            websocket=context.websocket,
                            msg_type="tts_fallback",
                            content=assistant_text,
                            connection_id=context.connection_id,
                            extra={
                                "text": assistant_text
                            }
                        )
                except Exception as e:
                    logger.error(f"TTS调用失败: {e}")
                    await send_ws_message(
                        websocket=context.websocket,
                        msg_type="tts_fallback",
                        content=assistant_text,
                        connection_id=context.connection_id,
                        extra={
                            "text": assistant_text
                        }
                    )
                await send_ws_message(
                    websocket=context.websocket,
                    msg_type="status",
                    content="listening",
                    connection_id=context.connection_id,
                    extra={
                        "status": "listening"
                    }
                )

        elif message_type == "stop":
            call.is_running = False
            total_time = round(time.perf_counter() - context.start_time, 2)
            await send_ws_message(
                websocket=context.websocket,
                msg_type="status",
                content="ended",
                connection_id=context.connection_id,
                extra={
                    "status": "ended"
                }
            )
            await send_ws_message(
                websocket=context.websocket,
                msg_type="end",
                content="对话完成",
                connection_id=context.connection_id,
                extra={
                    "total_time": total_time,
                    "thread_id": context.thread_id,
                }
            )
            logger.info(f"✅ 对话完成：{context.connection_id}（耗时：{total_time}秒）")

    except Exception as e:
        logger.error(f"❌ 智能体执行失败：{context.connection_id} - {str(e)}", exc_info=True)
        await send_ws_message(
            websocket=context.websocket,
            msg_type="error",
            content=f"智能体执行失败：{str(e)}",
            connection_id=context.connection_id,
            extra={
                "message": f"智能体执行失败：{str(e)}"
            }
        )


async def message_handler(context: ConnectionContext, call) -> None:
    while True:
        try:
            if context.websocket.client_state.name in ['DISCONNECTED', 'CLOSED']:
                logger.info(f"🔌 检测到连接已关闭，退出消息循环: {context.connection_id}")
                raise WebSocketDisconnect(code=1000)

            raw_data = await asyncio.wait_for(
                context.websocket.receive_text(),
                timeout=CONNECTION_TIMEOUT
            )

            context.last_active_time = time.perf_counter()
            # 验证消息
            chat_msg = await validate_client_message(
                raw_data=raw_data,
                connection_id=context.connection_id,
                websocket=context.websocket
            )
            if not chat_msg:
                continue

            # 处理业务逻辑
            await handle_chat_request(context, chat_msg, call)

        except asyncio.TimeoutError:
            logger.warning(f"⏰ 连接超时: {context.connection_id}")
            raise WebSocketDisconnect(code=1008)
        except WebSocketDisconnect:
            logger.info(f"🔌 客户端断开连接: {context.connection_id}")
            raise
        except RuntimeError as e:
            if "WebSocket is not connected" in str(e) or "Need to call" in str(e) and "accept" in str(e):
                logger.warning(f"🔌 WebSocket未连接，终止消息循环: {context.connection_id}")
                raise WebSocketDisconnect(code=1006)
            raise
        except Exception as e:
            logger.error(f"❌ 消息处理异常: {context.connection_id} - {str(e)}", exc_info=True)
            await send_ws_message(
                websocket=context.websocket,
                msg_type="error",
                content=f"内部错误: {str(e)}",
                connection_id=context.connection_id,
                extra={
                    "message": f"内部错误: {str(e)}"
                }
            )
            raise


call_manager: Dict[str, VoiceCall] = {}


@router.websocket("/ws_voice_chat")
async def websocket_chat(websocket: WebSocket):
    heartbeat_task: Optional[asyncio.Task] = None

    try:
        await websocket.accept()
        call_id = str(id(websocket))
        thread_id = str(uuid.uuid4())
        call = VoiceCall(websocket, call_id)
        call_manager[call_id] = call

        context = ConnectionContext(
            connection_id=call_id,
            websocket=websocket,
            thread_id=thread_id
        )

        with _context_lock:
            _connection_contexts[call_id] = context
        add_connection(websocket)

        logger.info(f"🆕 WebSocket连接建立: {call_id}（线程ID: {thread_id}）")

        await send_ws_message(
            websocket=websocket,
            msg_type="connect",
            content="连接成功",
            connection_id=call_id,
            extra={
                "thread_id": thread_id,
                "connection_id": call_id
            }
        )

        heartbeat_task = asyncio.create_task(heartbeat_loop(context))
        await message_handler(context, call)

    except WebSocketDisconnect as e:
        logger.info(f"🔌 WebSocket断开: {call_id}（代码: {e.code}）")
    except Exception as e:
        logger.error(f"❌ WebSocket会话异常: {call_id} - {str(e)}", exc_info=True)
        try:
            await websocket.close(code=1011, reason="Internal server error")
        except:
            pass
    finally:
        if heartbeat_task:
            heartbeat_task.cancel()
            try:
                await heartbeat_task
            except asyncio.CancelledError:
                pass

        with _context_lock:
            _connection_contexts.pop(call_id, None)

        remove_connection(websocket)
        context.end_time = time.perf_counter()

        total_duration = round(context.end_time - context.start_time, 2)
        logger.info(f"🔚 连接关闭: {call_id}（耗时: {total_duration}秒）")
