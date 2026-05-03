import asyncio
import aiohttp
import json
from urllib.parse import quote
from langchain_core.tools import tool


@tool(
    name_or_callable="weather_query",
    description="查询指定城市的实时天气信息",
    return_direct=False
)
async def weather_query(city_name: str) -> str:
    """
    查询指定城市的实时天气信息
    :param city_name: 目标城市名称（中文）
    :return: 格式化天气字符串
    """
    base_url = "https://wttr.in"
    city_encoded = quote(city_name.strip())

    headers = {
        "Accept-Language": "zh-CN",
        "User-Agent": "curl/7.68.0",
    }

    try:
        timeout = aiohttp.ClientTimeout(total=20)
        connector = aiohttp.TCPConnector(ssl=False)

        async with aiohttp.ClientSession(
                headers=headers, timeout=timeout, connector=connector
        ) as session:
            async with session.get(f"{base_url}/{city_encoded}?format=j1&lang=zh-cn") as resp:
                # 修复：处理不同的 mimetype，先读取文本再解析 JSON
                text_content = await resp.text()
                try:
                    data = json.loads(text_content)
                except json.JSONDecodeError:
                    # 如果 JSON 解析失败，尝试使用简单格式
                    async with session.get(f"{base_url}/{city_encoded}?format=3&lang=zh-cn") as resp2:
                        simple_text = await resp2.text()
                        return f"🌤 {city_name.strip()} 天气：{simple_text.strip()}"
                
                current = data["current_condition"][0]
                city_real = city_name.strip()
                weather = current["weatherDesc"][0]["value"]
                temp = current["temp_C"]
                feels_like = current["FeelsLikeC"]
                wind = current["windspeedKmph"]
                humidity = current["humidity"]

                return (
                    f"🌤 {city_real} 实时天气\n"
                    f"天气：{weather}\n"
                    f"温度：{temp}℃（体感：{feels_like}℃）\n"
                    f"风速：{wind} km/h\n"
                    f"湿度：{humidity}%"
                )

    except Exception as e:
        return f"❌ 天气查询失败：{str(e)}"


# 测试
if __name__ == "__main__":
    async def main():
        print(await weather_query.ainvoke("广州"))
        print("-" * 30)
        print(await weather_query.ainvoke("北京"))
        print("-" * 30)
        print(await weather_query.ainvoke("上海"))

    asyncio.run(main())