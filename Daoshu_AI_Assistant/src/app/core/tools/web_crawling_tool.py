import asyncio
import httpx
import cloudscraper
import trafilatura
import chardet  # 用于自动检测网页编码
from typing import Dict
from bs4 import BeautifulSoup
from langchain.tools import tool

MAX_CONTENT_LENGTH = 10000


# ===================== 异步 LangChain 网页抓取工具 =====================
@tool(name_or_callable="web_crawling_tool", description="通用网页正文抓取工具")
async def web_crawling(url: str) -> Dict[str, str]:
    """
    【异步】通用网页正文抓取工具
    自动处理编码、提取标题正文、绕过反爬，适配中文网站/新闻/技术文档
    参数: url - 目标网页完整链接
    返回: 结构化结果（状态、标题、正文、错误）
    """
    try:
        # 创建反爬绕过器
        scraper = cloudscraper.create_scraper(
            browser={'browser': 'chrome', 'platform': 'windows', 'desktop': True}
        )

        # 异步请求客户端
        async with httpx.AsyncClient(
                headers=scraper.headers,
                follow_redirects=True,
                timeout=30
        ) as client:

            # 异步获取网页
            response = await client.get(url)
            response.raise_for_status()

            # ===================== 修复：httpx 正确编码检测 =====================
            # 1. 获取二进制内容
            content_bytes = response.content
            # 2. 自动检测编码（解决所有中文乱码）
            encoding = chardet.detect(content_bytes)['encoding'] or 'utf-8'
            # 3. 解码为HTML
            html = content_bytes.decode(encoding, errors='ignore')

            # 提取正文
            extracted_data = trafilatura.bare_extraction(
                html, include_links=False, include_images=False, include_tables=True
            )

            # 双重提取标题
            soup = BeautifulSoup(html, 'html.parser')
            if extracted_data and extracted_data.title:
                title = extracted_data.title.strip()
            else:
                title = soup.title.string.strip() if soup.title else "无标题"

            # 正文处理
            content = extracted_data.text.strip() if (extracted_data and extracted_data.text) else "无法提取正文"
            content = content.replace("\n\n\n", "\n\n")
            if len(content) > MAX_CONTENT_LENGTH:
                content = content[:MAX_CONTENT_LENGTH] + "...(内容已截断)"

            return {
                "status": "success", "url": url, "title": title,
                "content": content, "error": ""
            }

    except Exception as e:
        return {
            "status": "failed", "url": url, "title": "",
            "content": "", "error": f"抓取失败: {str(e)}"
        }


# ===================== 测试 =====================
if __name__ == "__main__":
    async def main():
        test_url = "https://docs.langchain.com/oss/python/deepagents/skills#skills-vs-memory"
        result = await web_crawling.ainvoke(test_url)

        print("=" * 60)
        print(f"状态: {result['status']}")
        print(f"标题: {result['title']}")
        print(f"错误: {result['error']}")
        print("=" * 60)
        print(f"正文: {result['content']}")


    asyncio.run(main())