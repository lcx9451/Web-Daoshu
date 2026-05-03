from langchain.agents import AgentState
from langchain.agents.middleware import before_model
from langgraph.runtime import Runtime

from typing import Any
from langchain_core.messages import (
    AIMessage, BaseMessage, SystemMessage, ToolMessage
)

from app.config import settings

tokens = 4000
messages = 20

# 配置：保留的最大消息数量（根据你的上下文窗口调整，建议≥3）
NUM_MESSAGES_TO_KEEP = 5


@before_model
def trim_messages(state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
    """
    消息裁剪中间件 - 保证工具调用链路完整性

    功能：
    1. 清理孤立的ToolMessage（无对应AI工具调用的无效消息）
    2. 清理孤立的AIMessage-with-tool-calls（失去工具响应的不完整调用）
    3. 裁剪消息长度（控制上下文）
    4. 保留系统消息+最新对话（适配多模态）
    """
    messages: list[BaseMessage] = state["messages"]

    # ----------------------
    # 1. 双向清理：删除孤立的ToolMessage和孤立的AIMessage-with-tool-calls
    # ----------------------

    # 1a. 清理孤立的ToolMessage（无对应AIMessage.tool_calls）
    cleaned_messages = []
    for i, msg in enumerate(messages):
        if isinstance(msg, ToolMessage):
            if i == 0 or not isinstance(messages[i - 1], AIMessage) or not messages[i - 1].tool_calls:
                continue
        cleaned_messages.append(msg)

    # 1b. 清理孤立的AIMessage-with-tool-calls（失去对应ToolMessage响应）
    # 从后向前扫描，检测tool_calls是否都有对应的ToolMessage
    final_messages = []
    i = len(cleaned_messages) - 1
    while i >= 0:
        msg = cleaned_messages[i]
        if isinstance(msg, AIMessage) and msg.tool_calls:
            # 检查后续是否有对应的ToolMessage
            tool_call_ids = {tc["id"] for tc in msg.tool_calls}
            responded_ids = set()
            for j in range(i + 1, len(cleaned_messages)):
                if isinstance(cleaned_messages[j], ToolMessage):
                    responded_ids.add(getattr(cleaned_messages[j], "tool_call_id", None))
            # 如果所有tool_calls都有响应，保留整组；否则移除该AIMessage
            if tool_call_ids.issubset(responded_ids):
                final_messages.insert(0, msg)
            # 不完整的tool_calls组直接丢弃（避免API报错）
        else:
            final_messages.insert(0, msg)
        i -= 1

    # ----------------------
    # 2. 智能裁剪：保留系统消息 + 最新N条消息（保证上下文连续）
    # ----------------------
    messages = final_messages
    if len(messages) <= NUM_MESSAGES_TO_KEEP:
        result_messages = messages
    else:
        # 拆分：系统消息 + 最新对话
        system_msgs = [m for m in messages if isinstance(m, SystemMessage)]
        # 无系统消息则取第一条消息兜底
        if not system_msgs:
            system_msgs = messages[:1]
        # 取最后 N-1 条最新消息
        recent_msgs = messages[-(NUM_MESSAGES_TO_KEEP - len(system_msgs)):]
        # 合并最终合法消息
        result_messages = system_msgs + recent_msgs

    # ----------------------
    # 3. 直接返回合法消息，不包含任何RemoveMessage
    # ----------------------
    return {"messages": result_messages}


# def delete_messages(state):
#     messages = state["messages"]
#     if len(messages) > NUM_MESSAGES_TO_KEEP:
#         # remove the earliest two messages
#         return {"messages": [RemoveMessage(id=m.id) for m in messages[:NUM_MESSAGES_TO_KEEP]]}
#
#
# def delete_messages(state):
#     return {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES)]}
