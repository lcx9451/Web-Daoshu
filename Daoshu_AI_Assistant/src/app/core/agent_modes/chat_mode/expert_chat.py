"""
专家聊天模式模块 - 智能路由的专业响应
"""
from collections.abc import AsyncGenerator
import json
from langchain_core.tools import BaseTool
from langchain_mcp_adapters.callbacks import Callbacks
from langchain_mcp_adapters.client import MultiServerMCPClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any

from app.config import settings
from app.core.components import query_router
from app.core.mcp import on_progress
from app.models import MCPConfig, User
from app.utils import get_logger

from .base import BaseChatMode
from .config import (
    AGENT_CONFIGS,
    EXPERT_MODE_CONFIG,
    NO_TOOLS,
    AgentConfig,
)


logger = get_logger(__name__)


async def get_mcp_tools(
        db: AsyncSession,
        current_user: User,
) -> list[BaseTool]:
    """
    从数据库查询用户的 MCP 配置并获取 MCP 工具

    Args:
        db: 数据库会话
        current_user: 当前用户

    Returns:
        MCP 工具列表

    Raises:
        ValueError: 获取 MCP 工具失败
    """
    try:
        result = await db.execute(
            select(MCPConfig).where(
                MCPConfig.user_id == current_user.id,
                MCPConfig.is_active,
            ),
        )
        db_configs = result.scalars().all()

        logger.info("查询到 %d 个活跃的 MCP 配置", len(db_configs))

        mcp_servers = {}
        for config in db_configs:
            try:
                extra_headers = json.loads(config.extra_headers) if config.extra_headers else {}
            except json.JSONDecodeError:
                logger.warning("MCP配置 %s 的 extra_headers 解析失败，使用空字典", config.server_name)
                extra_headers = {}

            mcp_servers[config.server_name] = {
                "transport": config.transport,
                "url": config.url,
                "headers": {
                    "Authorization": f"Bearer {config.api_key}",
                    **extra_headers,
                },
            }

        mcp_tools = []
        if mcp_servers:
            client = MultiServerMCPClient(mcp_servers, callbacks=Callbacks(on_progress=on_progress))
            mcp_tools = await client.get_tools()
            logger.info("成功获取 %d 个 MCP 工具", len(mcp_tools))
        else:
            logger.info("用户 %s 没有配置任何 MCP 服务器", current_user.id)

        return mcp_tools

    except Exception as e:
        logger.exception("获取 MCP 工具失败: %s", str(e))
        raise ValueError(f"获取 MCP 工具失败: {e!s}") from e


class ExpertChatMode(BaseChatMode):
    """专家聊天模式实现类 - 支持智能路由"""

    def __init__(self) -> None:
        super().__init__(config=EXPERT_MODE_CONFIG, tools=NO_TOOLS)
        self._mcp_tools: list[BaseTool] = []
        self._current_agent_config = AGENT_CONFIGS["generic_agent"]

    async def initialize_mcp_tools(self, db: AsyncSession, current_user: User) -> None:
        """
        初始化 MCP 工具

        Args:
            db: 数据库会话
            current_user: 当前用户
        """
        try:
            self._mcp_tools = await get_mcp_tools(db, current_user)
            logger.info("专家模式加载了 %d 个 MCP 工具", len(self._mcp_tools))
        except Exception as e:
            logger.error("加载 MCP 工具失败: %s", str(e))
            self._mcp_tools = []

    def _get_agent_config(self, agent_name: str) -> AgentConfig:
        """
        获取智能体配置

        Args:
            agent_name: 智能体名称

        Returns:
            智能体配置
        """
        return AGENT_CONFIGS.get(agent_name, AGENT_CONFIGS["generic_agent"])

    def _build_tools_for_agent(self, agent_name: str) -> list[BaseTool]:
        """
        为指定智能体构建工具列表

        Args:
            agent_name: 智能体名称

        Returns:
            工具列表
        """
        agent_config = self._get_agent_config(agent_name)

        base_tools = agent_config.get_tools()

        enable_mcp = agent_config.metadata.get("enable_mcp", False)
        all_tools = base_tools + self._mcp_tools if enable_mcp and self._mcp_tools else base_tools

        logger.info(
            "专家 [%s] 使用工具: 基础=%d, MCP=%d, 总计=%d",
            agent_name,
            len(base_tools),
            len(self._mcp_tools) if enable_mcp else 0,
            len(all_tools),
        )

        return all_tools

    def get_system_prompt(self, **kwargs) -> str:
        """获取专家模式的系统提示词"""
        agent_name = kwargs.get("agent_name", "generic_agent")
        agent_config = self._get_agent_config(agent_name)
        return agent_config.sys_prompt

    async def chat(
            self,
            model: str,
            api_key: str,
            thread_id: str,
            user_id: str,
            question: str,
            **kwargs,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        重写聊天方法，支持智能路由

        每次请求独立执行，避免线程安全问题
        """
        try:
            route_result = query_router.route(question)
            current_agent_name = route_result["category"]

            self._current_agent_config = self._get_agent_config(current_agent_name)

            tools_for_request = self._build_tools_for_agent(current_agent_name)

            # 如果 tools_agent 被选中但没有可用工具，降级到 generic_agent
            if current_agent_name == "tools_agent" and not tools_for_request:
                current_agent_name = "generic_agent"
                self._current_agent_config = self._get_agent_config(current_agent_name)
                tools_for_request = self._build_tools_for_agent(current_agent_name)
                logger.info("tools_agent 无可用工具，降级到 generic_agent")

            kwargs["agent_name"] = current_agent_name

            original_tools = self.tools
            self.tools = tools_for_request

            try:
                async for msg in super().chat(model, api_key, thread_id, user_id, question, **kwargs):
                    if msg.get("type") != "error":
                        msg["expert"] = current_agent_name
                    yield msg
            except Exception as e:
                logger.exception("专家聊天执行失败: %s", e)
                yield {
                    "type": "error",
                    "content": f"[{self.config.name}] 执行失败: {e!s}",
                    "expert": current_agent_name,
                }
            finally:
                self.tools = original_tools

        except Exception as e:
            yield {
                "type": "error",
                "content": f"[{self.config.name}] {e!s}",
                "expert": "generic_agent",
            }

    async def _execute_chat_with_tools(
            self,
            model: str,
            api_key: str,
            thread_id: str,
            user_id: str,
            question: str,
            tools: list[BaseTool],
            **kwargs,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        使用指定工具执行聊天

        Args:
            model: 模型名称
            api_key: API 密钥
            thread_id: 线程ID
            user_id: 用户ID
            question: 用户问题
            tools: 工具列表
            **kwargs: 额外参数
        """
        original_tools = self.tools
        try:
            self.tools = tools
            async for msg in super().chat(model, api_key, thread_id, user_id, question, **kwargs):
                yield msg
        finally:
            self.tools = original_tools


async def expert_mode_stream(
        question: str,
        model: str = settings.LLM_MODEL,
        api_key: str = settings.MODEL_API_KEY,
        thread_id: str = "default_thread",
        user_id: str = "default_user",
        db: AsyncSession | None = None,
        current_user: User | None = None,
) -> AsyncGenerator[dict[str, Any], None]:
    """
    专家模式对外接口

    Args:
        question: 用户问题
        model: 模型名称
        api_key: API 密钥
        thread_id: 线程ID
        user_id: 用户ID
        db: 数据库会话
        current_user: 当前用户

    Yields:
        响应字典
    """
    mode = ExpertChatMode()

    if db and current_user:
        await mode.initialize_mcp_tools(db, current_user)

    async for msg in mode.chat(model, api_key, thread_id, user_id, question):
        yield msg
