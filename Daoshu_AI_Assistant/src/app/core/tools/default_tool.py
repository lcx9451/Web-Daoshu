import ast
import datetime
import operator
from typing import Union

from langchain_core.tools import tool
from langgraph.prebuilt import ToolRuntime

from app.schemas import CustomAgentState


# ===================== 【异步】用户信息存储工具（操作异步SQLite，必须异步） =====================
async def update_user_info(user_name: str, runtime: ToolRuntime[CustomAgentState]) -> str:
    """【异步】更新用户姓名到永久存储（优化：可配置偏好）"""
    if not user_name or len(user_name.strip()) == 0:
        raise ValueError("用户名不能为空！")

    store = runtime.store
    user_id = runtime.context["user_id"]
    # 保存用户信息 → AsyncPostgresStore需要使用异步方法 aput
    try:
        await store.aput(("users",), user_id, {"user_id": user_id, "user_name": user_name.strip()})
        # 可配置默认偏好
        default_prefs = {"theme": "dark", "output_format": "markdown"}
        await store.aput(("users",), f"{user_id}_preferences", default_prefs)
        return f"✅ 成功保存用户信息：{user_name}"
    except Exception as e:
        raise ValueError(f"保存用户信息失败: {str(e)}")


@tool(name_or_callable="get_user_info_tool", description="从永久存储读取用户姓名")
async def get_user_info(runtime: ToolRuntime[CustomAgentState]) -> str:
    """【异步】从永久存储读取用户姓名"""
    store = runtime.store
    user_id = runtime.context["user_id"]
    # 读取用户信息 → AsyncPostgresStore需要使用异步方法 aget
    try:
        user_data = await store.aget(("users",), user_id)
        if not user_data:
            return "我还不知道你的名字呢，可以告诉我吗？"
        return f"👋 您好，{user_data.value['user_name']}!"
    except Exception as e:
        return f"获取用户信息失败: {str(e)}"



# ===================== 【同步】纯计算工具（无IO，同步最优） =====================
ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _eval_expr(node: ast.AST) -> Union[int, float]:
    """递归计算 AST 节点"""
    if isinstance(node, ast.Num):  # Python < 3.8
        return node.n
    elif isinstance(node, ast.Constant):  # Python >= 3.8
        if not isinstance(node.value, (int, float)):
            raise ValueError("只支持数字")
        return node.value
    elif isinstance(node, ast.BinOp):
        left = _eval_expr(node.left)
        right = _eval_expr(node.right)
        op_type = type(node.op)
        if op_type not in ALLOWED_OPERATORS:
            raise ValueError(f"不支持的运算符：{op_type}")
        if op_type == ast.Div and right == 0:
            raise ZeroDivisionError("除数不能为零")
        return ALLOWED_OPERATORS[op_type](left, right)
    elif isinstance(node, ast.UnaryOp):
        operand = _eval_expr(node.operand)
        op_type = type(node.op)
        if op_type not in ALLOWED_OPERATORS:
            raise ValueError(f"不支持的一元运算符：{op_type}")
        return ALLOWED_OPERATORS[op_type](operand)
    else:
        raise ValueError(f"不支持的表达式类型：{type(node)}")


def safe_calculate(expression: str) -> Union[int, float]:
    """安全的数学表达式计算，不使用 eval"""
    tree = ast.parse(expression, mode='eval')
    return _eval_expr(tree.body)


@tool(name_or_callable="calculator_tool", description="日常通用计算器，支持加减乘除，例如：100+50、25*4")
def calculator(expression: str) -> str:
    """【同步】日常通用计算器，支持加减乘除"""
    result = safe_calculate(expression)
    return f"计算结果：{result}"


@tool(name_or_callable="discount_calculate_tool", description="购物折扣计算工具，输入原价和折扣率，返回折后价和节省金额")
def discount_calculate(original_price: float, discount: float) -> str:
    """【同步】购物折扣计算，8 折填 0.8，75 折填 0.75"""
    if original_price < 0:
        raise ValueError("价格不能为负数")
    if not 0 <= discount <= 1:
        raise ValueError("折扣必须在 0 到 1 之间（8 折填 0.8）")

    final_price = round(original_price * discount, 2)
    save = round(original_price - final_price, 2)
    return f"折后价：{final_price:.2f}元，节省：{save:.2f}元"


@tool(name_or_callable="get_current_time_tool", description="获取当前本地日期时间")
def get_current_time() -> str:
    """【同步】获取当前本地日期时间"""
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
