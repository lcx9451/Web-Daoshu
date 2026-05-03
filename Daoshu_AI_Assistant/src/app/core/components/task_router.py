"""
智能路由组件 - 简化版
只使用向量路由，避免依赖问题
"""
from typing import Tuple

from langchain_core.documents import Document
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.vectorstores import InMemoryVectorStore
from pydantic import BaseModel, Field

from app.config import settings
from app.core import create_embedding_instance, create_model_instance

# ====================== 【配置中心 - 生产级可维护】 ======================
# 8大标准分类
CATEGORIES = {
    "knowledge_agent": "纯科学/人文知识、百科、原理、客观事实",
    "math_agent": "数学计算、解方程、统计、逻辑推理",
    "tech_agent": "编程、代码、调试、架构、接口、技术问题",
    "create_agent": "文案写作、润色、创作、大纲",
    "tools_agent": "实时天气、联网搜索、旅行攻略、最新消息、工具调用",
    "emotion_agent": "情绪安慰、闲聊、高情商话术",
    "industry_agent": "法律、金融理财、医疗健康、专业咨询",
    "generic_agent": "模糊问题、无明确意图、无法分类"
}
# 兜底阈值
VECTOR_SCORE_THRESHOLD = 0.6


# 结构化输出模型
class RouteResult(BaseModel):
    category: str = Field(description="必须从给定分类中选择，仅返回英文标识")
    confidence: float = Field(description="分类置信度0-1")


# ====================== 【向量路由】 ======================
def init_vector_router() -> InMemoryVectorStore:
    """初始化向量路由库"""
    docs = [
        Document(page_content=desc, metadata={"category": cat})
        for cat, desc in CATEGORIES.items()
    ]
    embeddings = create_embedding_instance(
        provider="dashscope",
        model=settings.EMBEDDING_MODEL,
        dashscope_api_key=settings.EMBEDDING_API_KEY
    )
    return InMemoryVectorStore.from_documents(docs, embeddings)


def vector_route(query: str, vector_store: InMemoryVectorStore) -> Tuple[str, float]:
    """向量兜底检索"""
    docs_and_similarities = vector_store.similarity_search_with_score(query, k=1)
    if not docs_and_similarities:
        return "generic_agent", 0.0

    doc, similarity = docs_and_similarities[0]
    category = doc.metadata["category"]
    confidence = 1.0 - similarity if similarity <= 1.0 else similarity

    return category if confidence >= VECTOR_SCORE_THRESHOLD else "generic_agent", round(confidence, 3)


# ====================== 【模块2：LLM主路由 - 行业顶级实践】 ======================
def init_llm_chain():
    """初始化LLM结构化分类链（生产级提示词 + 解析器）"""
    # 1. 输出解析器（强制JSON格式）
    parser = PydanticOutputParser(pydantic_object=RouteResult)
    # 2. 行业标准提示词（简洁、精准、无冗余）
    prompt = PromptTemplate(
        template="""你是专业的意图分类引擎，严格按规则分类用户问题，仅返回指定格式。
分类列表：
{CATEGORIES}
要求：
1. 必须从上述分类中选择一个
2. 置信度0-1，模糊问题置信度<0.5
3. 严格按JSON格式输出，不要额外文字

用户问题：{query}
输出格式：{format_instructions}""",
        input_variables=["query"],
        partial_variables={
            "format_instructions": parser.get_format_instructions(),
            "CATEGORIES": "\n".join([f"- {k}: {v}" for k, v in CATEGORIES.items()])
        }
    )
    # 3. 轻量LLM（低延迟、低成本）
    llm = create_model_instance(model=settings.LLM_MODEL, provider="tongyi", api_key=settings.MODEL_API_KEY,
                          model_kwargs={
                              "temperature": 0.1,
                          })  # 温度0.1=高确定性
    # 4. 组装链
    return prompt | llm | parser


def llm_route(query: str, chain) -> Tuple[str, float]:
    """LLM主路由分类（带异常熔断）"""
    try:
        result = chain.invoke({"query": query})
        # 合法性校验
        if result.category not in CATEGORIES:
            return "generic_agent", 0.0
        return result.category, round(result.confidence, 3)
    except Exception as e:
        print(f"⚠️ LLM路由异常：{str(e)}，自动切换向量路由")
        return "generic_agent", 0.0


# ====================== 【智能路由类】 ======================
class IntelligentRouter:
    """智能路由（简化版，只用向量）"""

    def __init__(self):
        self.llm_chain = init_llm_chain()
        self.vector_store = init_vector_router()

    def route(self, query: str) -> dict:
        """统一路由入口"""
        # 1. LLM主路由
        category, confidence = llm_route(query, self.llm_chain)
        source = "llm"

        # 2. LLM置信度低/失败 → 向量路由兜底
        if confidence < 0.5 or category == "generic_agent":
            category, confidence = vector_route(query, self.vector_store)
            source = "vector"

        return {
            "query": query,
            "category": category,
            "confidence": confidence,
            "router_source": source
        }


# 全局路由实例
query_router = IntelligentRouter()

# ====================== 测试 ======================
if __name__ == "__main__":
    test_queries = [
        "水的沸点是多少？",
        "解方程3x+9=27",
        "Python如何连接MySQL",
        "帮我写一份述职报告",
        "今天广州天气",
        "我很难过，安慰我",
        "信用卡逾期有什么影响",
        "你觉得今天怎么样",
        "asdfghjkl",
    ]

    print("\n" + "=" * 80)
    print("🏆 向量路由系统测试结果")
    print("=" * 80)
    for q in test_queries:
        res = query_router.route(q)
        print(f"\n❓问题：{q}")
        print(f"✅分类：{res['category']} | 置信度：{res['confidence']}")
