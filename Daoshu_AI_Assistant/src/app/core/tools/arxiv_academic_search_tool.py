import asyncio
from typing import Dict
from langchain.tools import tool
import arxiv


# ===================== 异步 LangChain 学术搜索工具（无警告版） =====================
@tool(name_or_callable="arxiv_academic_search_tool", description="ArXiv 权威学术论文搜索工具")
async def arxiv_academic_search(keyword: str) -> Dict:
    """
    【异步】ArXiv 权威学术论文搜索工具
    搜索人工智能、大语言模型、计算机、物理等前沿学术论文
    参数: keyword: 搜索关键词（英文最佳，如：large language model）
    返回: 结构化论文数据（标题、作者、发表时间、摘要、PDF链接）
    """
    try:
        # 同步搜索逻辑（官方最新写法，无弃用警告）
        def search_papers():
            # 官方最新客户端用法
            client = arxiv.Client()
            search = arxiv.Search(
                query=keyword,
                max_results=3,
                sort_by=arxiv.SortCriterion.SubmittedDate
            )
            # 最新 API：client.results() 替代旧的 search.results()
            results = client.results(search)

            papers = []
            for res in results:
                papers.append({
                    "标题": res.title,
                    "作者": ", ".join([author.name for author in res.authors]),
                    "发表时间": str(res.published)[:10],
                    "摘要": res.summary.replace("\n", " "),
                    "PDF链接": res.pdf_url
                })
            return papers

        # 异步执行（兼容 LangChain 异步环境）
        papers = await asyncio.to_thread(search_papers)

        return {
            "status": "success",
            "关键词": keyword,
            "论文数量": len(papers),
            "论文列表": papers,
            "错误": ""
        }

    except Exception as e:
        return {
            "status": "failed",
            "关键词": keyword,
            "论文数量": 0,
            "论文列表": [],
            "错误": f"搜索失败: {str(e)}"
        }


# ===================== 测试 =====================
if __name__ == "__main__":
    async def main():
        # LangChain 异步工具标准调用
        result = await arxiv_academic_search.ainvoke({"keyword": "large language model"})

        print("=" * 60)
        print(f"搜索状态: {result['status']}")
        print(f"关键词: {result['关键词']}")
        print(f"论文数量: {result['论文数量']}")
        print("=" * 60)

        for i, paper in enumerate(result["论文列表"], 1):
            print(f"\n📄 第{i}篇论文")
            print(f"标题: {paper['标题']}")
            print(f"作者: {paper['作者']}")
            print(f"时间: {paper['发表时间']}")
            print(f"摘要: {paper['摘要'][:150]}...")
            print(f"PDF链接: {paper['PDF链接']}")


    asyncio.run(main())