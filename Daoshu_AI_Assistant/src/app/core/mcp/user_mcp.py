from typing import Dict, Optional

from langchain_mcp_adapters.callbacks import Callbacks, CallbackContext
from langchain_mcp_adapters.client import MultiServerMCPClient

from app.utils import get_logger

logger = get_logger(__name__)


async def on_progress(
        progress: float,
        total: Optional[float],
        message: Optional[str],
        context: CallbackContext,
) -> None:
    percent = (progress / total * 100) if total else progress
    tool_info = f" ({context.tool_name})" if context.tool_name else ""
    logger.info("[%s%s] Progress: %.1f%% - %s", context.server_name, tool_info, percent, message or "")


async def validate_mcp_availability(
        server_name: str,
        transport: str,
        url: str,
        api_key: str = "",
        extra_headers: Optional[Dict[str, str]] = None,
) -> tuple[bool, str]:
    headers: Dict[str, str] = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    if extra_headers:
        headers.update(extra_headers)

    server_config = {
        server_name: {
            "transport": transport,
            "url": url,
            "headers": headers,
        }
    }

    try:
        client = MultiServerMCPClient(server_config, callbacks=Callbacks(on_progress=on_progress))
        tools = await client.get_tools()
        logger.info("MCP %s 可用，发现 %d 个工具 (transport=%s)", server_name, len(tools), transport)
        return True, f"发现 {len(tools)} 个工具"
    except Exception as e:
        detail = str(e)[:200]
        logger.warning("MCP验证失败 %s: %s", server_name, detail)
        return False, detail
