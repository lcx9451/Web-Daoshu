import json
import threading
import time
from typing import Set, Dict, Any, Optional

from fastapi import WebSocket
from starlette.websockets import WebSocketDisconnect

from app.utils import get_logger

logger = get_logger(__name__)

# ===================== 线程安全的连接管理 =====================
_active_connections: Set[WebSocket] = set()
_conn_lock = threading.RLock()


# ===================== 基础工具函数 =====================
def get_active_connections_count() -> int:
    """获取活跃连接数（线程安全）"""
    with _conn_lock:
        return len(_active_connections)


def get_active_connections() -> Set[WebSocket]:
    """获取活跃连接列表（线程安全）"""
    with _conn_lock:
        return set(_active_connections)  # 返回副本，避免外部修改


def add_connection(websocket: WebSocket) -> None:
    """添加活跃连接（线程安全）"""
    with _conn_lock:
        _active_connections.add(websocket)
        logger.debug(f"➕ 添加连接（当前活跃：{len(_active_connections)}）")


def remove_connection(websocket: WebSocket) -> None:
    """移除活跃连接（线程安全）"""
    with _conn_lock:
        _active_connections.discard(websocket)
        logger.debug(f"➖ 移除连接（当前活跃：{len(_active_connections)}）")


# ===================== WebSocket消息发送 =====================
async def send_ws_message(
        websocket: WebSocket,
        msg_type: str,
        content: str = "",
        connection_id: str = "",
        extra: Optional[Dict[str, Any]] = None
) -> bool:
    """
    标准化WebSocket消息发送（生产级）
    :param websocket: WebSocket连接实例
    :param msg_type: 消息类型（connect/stream/error/end/heartbeat）
    :param content: 消息内容
    :param connection_id: 连接ID
    :param extra: 扩展字段
    :return: 是否发送成功
    """
    try:
        # 1. 检查连接状态
        if websocket.client_state.name in ['DISCONNECTED', 'CLOSED']:
            logger.debug(f"🔌 连接已关闭，跳过发送：{connection_id}")
            return False

        # 2. 构建标准化消息结构
        message = {
            "connection_id": connection_id,
            "type": msg_type,
            "content": content[:8192],  # 内容长度限制
            "timestamp": round(time.time(), 3),
            "success": msg_type
        }

        # 3. 合并扩展字段
        if extra:
            # 过滤危险字段
            safe_extra = {k: v for k, v in extra.items() if k not in message}
            message.update(safe_extra)

        # 4. 发送消息（确保JSON序列化安全）
        await websocket.send_text(json.dumps(message, ensure_ascii=False, default=str))
        logger.debug(f"📤 发送消息：{connection_id} - {msg_type}")
        return True

    except WebSocketDisconnect:
        logger.warning(f"🔌 发送失败：连接已断开（{connection_id}）")
        return False
    except RuntimeError as e:
        error_msg = str(e).lower()
        if "cannot call" in error_msg and "close message" in error_msg:
            logger.warning(f"🔌 连接已关闭，无法发送：{connection_id}")
            return False
        if "websocket is not connected" in error_msg or "need to call" in error_msg and "accept" in error_msg:
            logger.warning(f"🔌 WebSocket未连接，跳过发送：{connection_id}")
            return False
        raise
    except Exception as e:
        logger.error(f"❌ 发送WebSocket消息失败：{connection_id} - {str(e)}", exc_info=True)
        return False


# ===================== 批量操作工具 =====================
async def broadcast_message(
        msg_type: str,
        content: str,
        exclude: Optional[Set[WebSocket]] = None
) -> int:
    """
    广播消息给所有活跃连接
    :param msg_type: 消息类型
    :param content: 消息内容
    :param exclude: 排除的连接
    :return: 成功发送的数量
    """
    exclude = exclude or set()
    success_count = 0
    active_connections = get_active_connections()

    for ws in active_connections:
        if ws in exclude:
            continue
        try:
            await send_ws_message(
                websocket=ws,
                msg_type=msg_type,
                content=content,
                connection_id="broadcast"
            )
            success_count += 1
        except:
            remove_connection(ws)

    logger.info(f"📢 广播消息完成（成功：{success_count}/{len(active_connections)}）")
    return success_count


async def close_all_connections(code: int = 1011, reason: str = "Server shutdown") -> None:
    """关闭所有活跃连接"""
    active_connections = get_active_connections()
    logger.info(f"🔌 开始关闭所有连接（共{len(active_connections)}个）")

    for ws in active_connections:
        try:
            await ws.close(code=code, reason=reason)
        except Exception as e:
            logger.error(f"❌ 关闭连接失败：{str(e)}", exc_info=False)

    with _conn_lock:
        _active_connections.clear()
    logger.info("✅ 所有连接已关闭")
