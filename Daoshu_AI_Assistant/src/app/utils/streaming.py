from typing import Dict, Any, AsyncGenerator

from langchain_core.messages import AIMessageChunk, AIMessage

from app.utils import get_logger

logger = get_logger(__name__)

SENSITIVE_NODES = {"model_request", "request", "tools"}


class StreamProcessor:
    def __init__(self) -> None:
        self.current_source: str = ""
        self.token_buffer: str = ""

    @staticmethod
    def _resolve_source(chunk: Dict[str, Any]) -> str:
        ns_list = chunk.get("ns") or []
        is_subagent = any(ns.startswith("tools:") for ns in ns_list)
        return "subagent" if is_subagent else "main"

    async def process_chunk(
        self, chunk: Dict[str, Any]
    ) -> AsyncGenerator[Dict[str, Any], None]:
        if chunk is None or not isinstance(chunk, dict):
            return

        source = self._resolve_source(chunk)
        chunk_type = chunk.get("type")

        if chunk_type == "updates":
            async for msg in self._handle_updates(chunk, source):
                yield msg
        elif chunk_type == "messages":
            async for msg in self._handle_messages(chunk, source):
                yield msg
        elif chunk_type == "custom":
            async for msg in self._handle_custom(chunk, source):
                yield msg
        else:
            yield {
                "type": "unknown",
                "content": f"未知的流式块类型: {chunk_type}",
                "source": source,
            }

    async def _handle_updates(
        self, chunk: Dict[str, Any], source: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        data = chunk.get("data")
        if data is None or not isinstance(data, dict):
            return

        for node_name in data:
            if node_name in SENSITIVE_NODES:
                continue
            yield {
                "type": "updates",
                "content": f"[{source}] {node_name}",
                "source": source,
            }

    async def _handle_messages(
        self, chunk: Dict[str, Any], source: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        if "data" not in chunk or chunk["data"] is None:
            return

        data = chunk["data"]
        if not isinstance(data, (tuple, list)) or len(data) < 2:
            return

        token, metadata = data[0], data[1]

        if not hasattr(token, "content"):
            return

        token_content = token.content if token.content else ""
        if isinstance(token_content, str):
            token_content = token_content.strip()
        else:
            token_content = str(token_content).strip() if token_content else ""

        if not token_content and not hasattr(token, "additional_kwargs"):
            return

        reasoning = (
            token.additional_kwargs.get("reasoning_content", "")
            if hasattr(token, "additional_kwargs")
            else ""
        )
        if reasoning:
            yield {"type": "thinking", "content": reasoning, "source": source}

        if metadata.get("langgraph_node") == "model" and token_content:
            self.token_buffer += token_content
            yield {"type": "token_messages", "content": token_content, "source": source}
        elif token_content:
            if source != self.current_source:
                yield {
                    "type": "messages",
                    "content": f"处理消息事件：[{source}] ",
                    "source": source,
                }
                self.current_source = source

            yield {"type": "tool_messages", "content": token_content, "source": source}

    async def _handle_custom(
        self, chunk: Dict[str, Any], source: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        data = chunk.get("data")
        if data is None:
            return

        self.token_buffer = ""
        yield {
            "type": "custom",
            "content": f"处理自定义事件：[{source}] progress: {data}",
            "source": source,
        }

    def get_full_content(self) -> str | None:
        return self.token_buffer if self.token_buffer else None

    async def vl_process_chunk(
        self, chunk: Dict[str, Any]
    ) -> AsyncGenerator[Dict[str, Any], None]:
        source = self._resolve_source(chunk)

        if (
            "data" not in chunk
            or not isinstance(chunk["data"], tuple)
            or len(chunk["data"]) == 0
        ):
            return

        message_chunk = chunk["data"][0]

        if not hasattr(message_chunk, "content") or not message_chunk.content:
            return

        for content_item in message_chunk.content:
            if not isinstance(content_item, dict) or "text" not in content_item:
                continue

            text_content = content_item["text"].strip()
            if not text_content:
                continue

            self.token_buffer += text_content

            yield {
                "type": "vl_token",
                "content": text_content,
                "source": source,
            }

    async def rag_process_chunk(self, chunk) -> AsyncGenerator[Dict[str, Any], None]:
        try:
            if not isinstance(chunk, tuple) or len(chunk) != 2:
                return

            stream_type, data = chunk

            if stream_type != "messages":
                return

            if not isinstance(data, tuple) or len(data) < 2:
                return

            msg_chunk, metadata = data[0], data[1]

            if not hasattr(msg_chunk, "content") or not msg_chunk.content:
                return

            if isinstance(msg_chunk.content, list):
                text_parts = [
                    item.get("text", "") if isinstance(item, dict) else str(item)
                    for item in msg_chunk.content
                ]
                content = "".join(text_parts).strip()
            else:
                content = str(msg_chunk.content).strip()

            if not content:
                return

            self.token_buffer += content

            is_subagent = any(
                ns.startswith("tools:") for ns in metadata.get("langgraph_path", [])
            )
            source = "subagent" if is_subagent else "main"

            yield {"type": "rag_token", "content": content, "source": source}

        except Exception:
            logger.warning("rag_process_chunk 处理异常", exc_info=True)
            return

    async def agent_process_chunk(
        self, chunk: Dict[str, Any]
    ) -> AsyncGenerator[Dict[str, Any], None]:
        source = self._resolve_source(chunk)
        chunk_type = chunk.get("type", "unknown")
        data = chunk.get("data", {})

        if chunk_type == "messages":
            if isinstance(data, (list, tuple)) and len(data) > 0:
                msg = data[0]
                content = msg.content if hasattr(msg, "content") else ""
                if content:
                    if isinstance(msg, AIMessageChunk):
                        yield {
                            "type": "message_chunk",
                            "content": content,
                            "source": source,
                        }
                    elif isinstance(msg, AIMessage):
                        yield {
                            "type": "message_complete",
                            "content": content,
                            "source": source,
                        }

        elif chunk_type == "updates":
            if data:
                update_data = {k: v for k, v in data.items() if v is not None}
                if update_data:
                    yield {
                        "type": "updates",
                        "content": f"{list(update_data.keys())} 执行中...",
                        "source": source,
                    }

        elif chunk_type == "custom":
            if data:
                yield {
                    "type": "custom",
                    "content": f"自定义数据: {data}",
                    "source": source,
                }

        else:
            yield {
                "type": "unknown",
                "content": f"未知的流式块类型: {chunk_type}",
                "source": source,
            }
