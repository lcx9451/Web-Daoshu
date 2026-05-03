"""
Pytest 配置文件
用于全局测试环境设置
"""
import asyncio
import sys
import pytest


# 解决 Windows 异步 PostgreSQL 事件循环报错
if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )


@pytest.fixture(scope="session")
def event_loop():
    """创建会话级事件循环"""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()
