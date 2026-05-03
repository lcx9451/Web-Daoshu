"""
智能搜索引擎工具模块（合并版）

优先使用百度千帆搜索（需要 QIANFAN_API_KEY），
如果没有 API_KEY 或百度搜索失败，自动 fallback 到无需 API_KEY 的 DuckDuckGo 搜索。
"""
import aiohttp
from langchain.tools import tool
from langchain_community.tools import DuckDuckGoSearchResults
from langchain_community.utilities import DuckDuckGoSearchAPIWrapper

from app.config import settings
from app.utils import get_logger
logger = get_logger(__name__)


# ===================== 配置常量 =====================
# DuckDuckGo 最大搜索结果数
MAX_DDG_SEARCH_RESULTS: int = 3
# 百度搜索超时时间（秒）
BAIDU_SEARCH_TIMEOUT: int = 120


# ===================== DuckDuckGo 搜索工具初始化 =====================
_ddg_api_wrapper = DuckDuckGoSearchAPIWrapper(
    max_results=MAX_DDG_SEARCH_RESULTS
)
_ddg_search_tool = DuckDuckGoSearchResults(api_wrapper=_ddg_api_wrapper)


# ===================== 内部百度搜索实现 =====================
async def _baidu_search(query: str) -> dict:
    """内部百度搜索实现"""
    headers = {
        "Authorization": f"Bearer {settings.QIANFAN_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "messages": [{"role": "user", "content": query}],
        "model": "ernie-4.5-turbo-32k",
        "search_source": "baidu_search_v2",
        "search_mode": "required",
        "resource_type_filter": [{"type": "web", "top_k": 5}],
        "enable_corner_markers": True
    }
    timeout = aiohttp.ClientTimeout(total=BAIDU_SEARCH_TIMEOUT)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(
                url="https://qianfan.baidubce.com/v2/ai_search/chat/completions",
                headers=headers,
                json=payload
        ) as response:
            response.raise_for_status()
            result = await response.json()

            logger.info(f"[百度搜索] 原始响应: {result}")

            choices = result.get("choices", [])
            if not choices:
                logger.warning(f"[百度搜索] 无返回结果，query: {query}")
                return {"answer": f"搜索无结果：{query}", "references": []}

            content = choices[0].get("message", {}).get("content", "")
            if not content or content.strip() == "":
                logger.warning(f"[百度搜索] 返回内容为空，query: {query}")
                return {"answer": f"搜索无有效内容：{query}", "references": []}

            references = result.get("references", [])
            logger.info(f"[百度搜索] 成功，返回{len(references)}条参考")

            return {
                "answer": content,
                "references": references
            }


# ===================== 内部 DuckDuckGo 搜索实现 =====================
async def _duck_duck_go_search(search_keyword: str) -> str:
    """内部 DuckDuckGo 搜索实现"""
    raw_result = await _ddg_search_tool.ainvoke(search_keyword)
    formatted_result = f"✅ 搜索关键词：{search_keyword}\n📊 搜索结果：\n{raw_result}"
    logger.info(f"[DuckDuckGo搜索] 完成，结果长度：{len(formatted_result)}")
    return formatted_result


# ===================== 智能搜索工具 =====================
@tool(
    name_or_callable="smart_web_search",
    description="智能联网搜索工具，优先使用百度搜索（需要 QIANFAN_API_KEY），失败时自动切换到 DuckDuckGo 搜索。"
                "支持查询实时新闻、百科知识、行业信息、最新事件等全网内容。"
                "输入要求：纯文本搜索关键词（如：2026年人工智能发展趋势）",
    return_direct=False
)
async def smart_search_tool(search_keyword: str) -> str:
    """
    【异步】智能联网搜索信息
    :param search_keyword: 搜索关键词（字符串）
    :return: 格式化的搜索结果（失败返回错误信息）
    """
    if not isinstance(search_keyword, str) or not search_keyword.strip():
        return "错误：搜索关键词不能为空"

    use_baidu = settings.QIANFAN_API_KEY and settings.QIANFAN_API_KEY.strip() != ""

    try:
        if use_baidu:
            try:
                logger.info(f"[智能搜索] 使用百度搜索，关键词：{search_keyword}")
                baidu_result = await _baidu_search(search_keyword)
                answer = baidu_result.get("answer", "")
                references = baidu_result.get("references", [])
                formatted_refs = "\n".join([f"  - {ref.get('title', '')}: {ref.get('url', '')}" for ref in references])
                result = f"🔍 搜索引擎：百度\n✅ 搜索关键词：{search_keyword}\n📊 搜索结果：\n{answer}\n\n📚 参考链接：\n{formatted_refs}"
                return result
            except aiohttp.ClientError as e:
                logger.warning(f"[智能搜索] 百度搜索网络错误，切换到 DuckDuckGo: {str(e)}")
            except Exception as e:
                logger.warning(f"[智能搜索] 百度搜索失败，切换到 DuckDuckGo: {str(e)}", exc_info=True)

        logger.info(f"[智能搜索] 使用 DuckDuckGo 搜索，关键词：{search_keyword}")
        return await _duck_duck_go_search(search_keyword)

    except Exception as e:
        error_msg = f"❌ 搜索失败：{str(e)}"
        logger.error(f"[智能搜索] 异常：{error_msg}", exc_info=True)
        return error_msg


# ===================== 异步测试用例 =====================
if __name__ == "__main__":
    import asyncio

    async def main():
        print("=" * 50)
        print("测试智能搜索工具")
        print("=" * 50)

        # 测试搜索
        result = await smart_search_tool.ainvoke("2026年人工智能发展趋势")
        print("\n搜索结果：")
        print(result)

    # 运行异步测试
    asyncio.run(main())
