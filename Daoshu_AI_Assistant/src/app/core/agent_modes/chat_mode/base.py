"""
聊天模式基类模块 - 统一接口和通用功能
提供所有聊天模式共享的抽象基类和工具函数
"""
from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from datetime import datetime
from langchain.agents import create_agent
from langchain_classic.agents import AgentExecutor
from langchain_core.tools import BaseTool
from typing import Any

from app.core import create_model_instance
from app.core.components import get_postgres_checkpointer, get_postgres_store, get_redis_cache
from app.utils import StreamProcessor, get_logger

from ...middleware import trim_messages
from .config import ChatModeConfig


logger = get_logger(__name__)


class ChatModeError(Exception):
    """聊天模式基础异常类"""

    def __init__(self, message: str, mode: str = "unknown", details: str | None = None):
        super().__init__(message)
        self.mode = mode
        self.details = details


class ModelCreationError(ChatModeError):
    """模型创建异常"""


class AgentExecutionError(ChatModeError):
    """智能体执行异常"""


class BaseChatMode(ABC):
    """聊天模式抽象基类 - 定义统一接口"""

    def __init__(self, config: ChatModeConfig, tools: list[BaseTool] | None = None):
        """
        初始化聊天模式

        Args:
            config: 模式配置
            tools: 可用工具列表
        """
        self.config = config
        self.tools = tools or []
        self.processor = StreamProcessor()
        # 存储组件（延迟初始化）
        self._checkpointer = None
        self._store = None
        self._cache = None
        # 缓存的引用
        from app.schemas import CustomAgentState
        self._middleware = [trim_messages]
        self._state_schema = CustomAgentState

    @abstractmethod
    def get_system_prompt(self, **kwargs) -> str:
        """
        获取系统提示词（抽象方法，子类实现）

        Returns:
            系统提示词字符串
        """

    async def _init_storage(self):
        """
        初始化存储组件（延迟加载）
        """
        if self._checkpointer is None or self._store is None or self._cache is None:
            logger.info("开始初始化存储组件...")
            self._checkpointer = await get_postgres_checkpointer()
            logger.info(f"Checkpointer 类型: {type(self._checkpointer)}")
            self._store = await get_postgres_store()
            logger.info(f"Store 类型: {type(self._store)}, Store is None: {self._store is None}")
            self._cache = await get_redis_cache()
            logger.info(f"Cache 类型: {type(self._cache)}")

    async def _create_chat_model(
            self,
            model: str,
            api_key: str,
            **extra_kwargs,
    ) -> Any:
        """
        创建聊天模型实例（内部通用方法）

        Args:
            model: 模型名称
            api_key: API 密钥
            **extra_kwargs: 额外的模型参数

        Returns:
            聊天模型实例

        Raises:
            ModelCreationError: 模型创建失败
        """
        try:
            model_kwargs = {
                "temperature": self.config.temperature,
                "max_tokens": self.config.max_tokens,
                "enable_thinking": self.config.enable_thinking,
                "enable_search": self.config.enable_search,
                "incremental_output": self.config.incremental_output,
                **extra_kwargs,
            }

            return create_model_instance(
                model=model,
                provider=self.config.provider,
                streaming=self.config.streaming,
                api_key=api_key,
                model_kwargs=model_kwargs,
            )
        except Exception as e:
            raise ModelCreationError(
                f"创建聊天模型失败: {e!s}",
                mode=self.config.name,
                details=str(e),
            ) from e

    async def _create_agent(
            self,
            chat_model: Any,
            system_prompt: str,
    ) -> AgentExecutor:
        """
        创建智能体实例（内部通用方法）

        Args:
            chat_model: 聊天模型实例
            system_prompt: 系统提示词

        Returns:
            智能体执行器

        Raises:
            AgentExecutionError: 智能体创建失败
        """
        try:
            # 确保存储已初始化
            await self._init_storage()

            return create_agent(
                model=chat_model,
                name=f"{self.config.name}_agent",
                system_prompt=system_prompt,
                tools=self.tools,
                middleware=self._middleware,
                state_schema=self._state_schema,
                checkpointer=self._checkpointer,
                store=self._store,
                cache=self._cache,
            )
        except Exception as e:
            raise AgentExecutionError(
                f"创建智能体失败: {e!s}",
                mode=self.config.name,
                details=str(e),
            ) from e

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
        执行聊天（统一入口方法）

        Args:
            model: 模型名称
            api_key: API 密钥
            thread_id: 对话线程ID
            user_id: 用户ID
            question: 用户问题
            **kwargs: 额外参数

        Yields:
            响应字典
        """
        try:
            # 创建模型和智能体
            chat_model = await self._create_chat_model(model, api_key)
            system_prompt = self.get_system_prompt(**kwargs)
            agent = await self._create_agent(chat_model, system_prompt)

            # 配置执行
            run_config = {"configurable": {"thread_id": thread_id}}
            context = {"user_id": user_id}
            inputs = {"messages": [{"role": "user", "content": question}]}

            # 流式执行
            async for chunk in agent.astream(
                    input=inputs,
                    stream_mode=["updates", "messages", "custom"],
                    subgraphs=True,
                    version="v2",
                    config=run_config,
                    context=context,
            ):
                async for msg in self.processor.process_chunk(chunk):
                    yield msg

        except (ModelCreationError, AgentExecutionError) as e:
            # 已知异常，转换为错误消息输出
            yield {
                "type": "error",
                "content": str(e),
                "mode": self.config.name,
            }
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            logger.error(f"聊天执行异常: {error_details}")
            yield {
                "type": "error",
                "content": f"[{self.config.name}] 执行失败: {e!s}",
                "mode": self.config.name,
                "details": error_details,
            }


def get_current_time_str() -> str:
    """获取当前时间的标准字符串表示（供各模式使用）"""
    return datetime.now().strftime("%Y年%m月%d日 %H:%M:%S")
