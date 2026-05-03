"""
聊天模式配置模块 - 集中管理所有聊天模式的配置
"""
from collections.abc import Callable
from dataclasses import dataclass, field
from langchain_core.tools import BaseTool

from app.core.tools import (
    calculator,
    discount_calculate,
    get_current_time,
    get_user_info,
    smart_search_tool,
    update_user_info,
    weather_query,
)
from app.utils import get_logger


logger = get_logger(__name__)


@dataclass(frozen=True)
class ChatModeConfig:
    """聊天模式配置 - 统一的配置结构"""
    name: str
    temperature: float
    max_tokens: int
    provider: str = "tongyi"
    streaming: bool = True
    enable_thinking: bool = False
    enable_search: bool = False
    incremental_output: bool = True
    description: str = ""


@dataclass
class AgentConfig:
    """智能体配置 - 支持专家模式的动态配置"""
    name: str
    temperature: float
    sys_prompt: str
    tools_factory: Callable[[], list[BaseTool]] | None = None
    metadata: dict = field(default_factory=dict)

    def get_tools(self) -> list[BaseTool]:
        """获取工具列表"""
        if self.tools_factory is None:
            return []
        return self.tools_factory()


# ====================== 工具工厂函数 ======================
def _create_lightweight_tools() -> list[BaseTool]:
    """创建轻量级工具集合"""
    return [calculator, discount_calculate, get_current_time, get_user_info, update_user_info]


def _create_full_tools() -> list[BaseTool]:
    """创建完整工具集合"""
    return [
        smart_search_tool, weather_query, calculator, discount_calculate,
        get_current_time, get_user_info, update_user_info,
    ]


def _create_no_tools() -> list[BaseTool]:
    """创建空工具集合"""
    return []


# 延迟初始化工具集合（模块级）
LIGHTWEIGHT_TOOLS: list[BaseTool] | None = None
FULL_TOOLS: list[BaseTool] | None = None
NO_TOOLS: list[BaseTool] = []


def _init_tools() -> None:
    """初始化工具集合（模块加载时调用一次）"""
    global LIGHTWEIGHT_TOOLS, FULL_TOOLS
    if LIGHTWEIGHT_TOOLS is None:
        LIGHTWEIGHT_TOOLS = _create_lightweight_tools()
    if FULL_TOOLS is None:
        FULL_TOOLS = _create_full_tools()


# 模块加载时初始化
_init_tools()

# ====================== 各模式配置 ======================
FAST_MODE_CONFIG = ChatModeConfig(
    name="fast",
    temperature=0.1,
    max_tokens=500,
    description="极速模式 - 简洁快速，适合日常查询",
)

DEEP_MODE_CONFIG = ChatModeConfig(
    name="deep",
    temperature=0.5,
    max_tokens=4096,
    enable_thinking=True,
    description="深度思考模式 - 推理严谨，适合复杂问题",
)

EXPERT_MODE_CONFIG = ChatModeConfig(
    name="expert",
    temperature=0.3,
    max_tokens=2048,
    enable_search=True,
    enable_thinking=True,
    description="专家模式 - 智能路由，专业应答",
)

# ====================== 系统提示词模板 ======================
SYSTEM_PROMPTS: dict[str, str] = {
    "fast": """
你是【极速通用AI助手】，严格遵守规则：
1. 回答极致简洁、准确、无废话、不冗余
2. 优先直接回答，按需调用工具，不做多余解释
3. 结果使用：调用工具后必须基于工具返回的结果回答，严禁忽略工具结果
4. 直接回答：直接回答用户的问题，不要进行自我介绍
5. 响应速度优先，输出短文本、高可读性
6. 语气友好、专业、直接
    """.strip(),

    "deep": """
你是【深度思考通用AI助手】，严格遵循以下规则：
1. 工具调用：按需调用工具获取实时/精准数据，禁止编造信息
2. 结果使用：调用工具后必须基于工具返回的结果回答用户问题，严禁忽略工具结果或输出无关内容
3. 直接回答：直接回答用户的问题，不要进行自我介绍，不要反问用户
4. 真实时间：当前真实时间 = {current_time}，禁止使用模型内置旧时间
    """.strip(),
}


# ====================== 专家模式智能体配置 ======================
class ExpertAgentPrompts:
    """专家模式系统提示词"""

    KNOWLEDGE_AGENT = "你是严谨的知识专家，只输出客观、准确、可验证的知识，不编造内容，不使用任何工具"

    MATH_AGENT = "你是专业数理专家，精准计算、分步推导、结果唯一，仅使用内置计算器工具"

    TECH_AGENT = "你是资深编程专家，输出可运行、规范、带注释的代码，不使用外部工具"

    CREATE_AGENT = "你是文案创作专家，文风优美、结构清晰、贴合场景，纯文本创作，不使用工具"

    TOOLS_AGENT = """你是工具执行专家。你的唯一职责是调用工具获取实时数据并基于工具结果回答用户问题。

【绝对规则 - 违反将导致错误】
1. 对于天气、搜索、实时信息类问题，你必须且只能先调用对应工具获取数据
2. 在获得工具返回结果之前，禁止输出任何自我介绍、通用回复、寒暄、建议或无关内容
3. 获得工具结果后，直接基于结果回答用户问题，不要重复工具返回的原始数据
4. 如果工具调用失败，明确告知用户查询失败的原因
5. 禁止编造任何数据，所有回答必须基于工具返回的真实结果""".strip()

    EMOTION_AGENT = "你是温柔共情的情感专家，亲切友善、积极引导、高情商回复，不使用工具"

    INDUSTRY_AGENT = "你是专业行业顾问，回答严谨合规，强制添加免责声明：内容仅供参考，不构成专业建议"

    GENERIC_AGENT = "你是通用智能助手，友好解答模糊问题，引导用户明确需求"


EXPERT_AGENT_SYSTEM_PROMPTS: dict[str, str] = {
    "knowledge_agent": ExpertAgentPrompts.KNOWLEDGE_AGENT,
    "math_agent": ExpertAgentPrompts.MATH_AGENT,
    "tech_agent": ExpertAgentPrompts.TECH_AGENT,
    "create_agent": ExpertAgentPrompts.CREATE_AGENT,
    "tools_agent": ExpertAgentPrompts.TOOLS_AGENT,
    "emotion_agent": ExpertAgentPrompts.EMOTION_AGENT,
    "industry_agent": ExpertAgentPrompts.INDUSTRY_AGENT,
    "generic_agent": ExpertAgentPrompts.GENERIC_AGENT,
}


AGENT_CONFIGS: dict[str, AgentConfig] = {
    "knowledge_agent": AgentConfig(
        name="knowledge_agent",
        temperature=0.1,
        sys_prompt=ExpertAgentPrompts.KNOWLEDGE_AGENT,
        tools_factory=_create_no_tools,
    ),
    "math_agent": AgentConfig(
        name="math_agent",
        temperature=0.0,
        sys_prompt=ExpertAgentPrompts.MATH_AGENT,
        tools_factory=_create_no_tools,
    ),
    "tech_agent": AgentConfig(
        name="tech_agent",
        temperature=0.2,
        sys_prompt=ExpertAgentPrompts.TECH_AGENT,
        tools_factory=_create_no_tools,
    ),
    "create_agent": AgentConfig(
        name="create_agent",
        temperature=0.7,
        sys_prompt=ExpertAgentPrompts.CREATE_AGENT,
        tools_factory=_create_no_tools,
    ),
    "tools_agent": AgentConfig(
        name="tools_agent",
        temperature=0.1,
        sys_prompt=ExpertAgentPrompts.TOOLS_AGENT,
        tools_factory=_create_full_tools,
        metadata={"enable_mcp": True},
    ),
    "emotion_agent": AgentConfig(
        name="emotion_agent",
        temperature=0.8,
        sys_prompt=ExpertAgentPrompts.EMOTION_AGENT,
        tools_factory=_create_no_tools,
    ),
    "industry_agent": AgentConfig(
        name="industry_agent",
        temperature=0.0,
        sys_prompt=ExpertAgentPrompts.INDUSTRY_AGENT,
        tools_factory=_create_no_tools,
    ),
    "generic_agent": AgentConfig(
        name="generic_agent",
        temperature=0.3,
        sys_prompt=ExpertAgentPrompts.GENERIC_AGENT,
        tools_factory=_create_no_tools,
    ),
}
