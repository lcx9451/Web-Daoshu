# 解决 Windows 异步 PostgreSQL 事件循环报错
import asyncio
import sys

from app.core.agent_modes.multimodal import files_tongyi, images_vl_tongyi, videos_vl_tongyi

if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )
from app.config import settings
from app.core.agent_modes.chat_mode import (
    fast_chat_tongyi,
    deep_chat_tongyi,
    expert_mode_stream
)
from app.core.components import query_router
from app.utils import get_logger

logger = get_logger(__name__)


def test_task_router():
    """测试任务路由"""
    test_queries = [
        "水的沸点是多少？",
        "解方程3x+9=27",
        "Python如何连接MySQL",
        "帮我写一份述职报告",
        "今天广州天气",
        "我很难过，安慰我",
        "信用卡逾期有什么影响",
        "你觉得今天怎么样",
        "asdfghjkl",  # 乱码输入
    ]

    print("\n" + "=" * 80)
    print("🏆 双层智能路由系统（LLM+向量）测试结果")
    print("=" * 80)
    for q in test_queries:
        res = query_router.route(q)
        print(f"\n❓问题：{q}")
        print(f"✅分类：{res['category']} | 置信度：{res['confidence']} | 路由：{res['router_source']}")


async def test_multi_questions():
    """测试多问题连续对话"""
    logger.info("=" * 60)
    logger.info("测试多问题连续对话 (Multi-Questions Test)")
    logger.info("=" * 60)

    # 定义多个测试问题
    questions = [
        "Python是什么编程语言？",
        "我叫小明！",
        "如何安装Python？",
        "我的名字叫啥？"
    ]

    thread_id = "multi_question_test"
    user_id = "test_user"

    try:
        for i, question in enumerate(questions, 1):
            print(f"\n{'=' * 50}")
            print(f"📝 问题 {i}: {question}")
            print(f"{'=' * 50}")

            has_error = False
            response_content = ""

            async for data in fast_chat_tongyi(
                    model=settings.LLM_MODEL,
                    api_key=settings.MODEL_API_KEY,
                    thread_id=thread_id,
                    user_id=user_id,
                    question=question
            ):
                msg_type = data.get("type")
                content = data.get("content", "")

                if msg_type == "token_messages":
                    response_content += content
                    print(content, end="", flush=True)
                elif msg_type == "error":
                    has_error = True
                    print(f"\n❌ 错误: {content}")
                    details = data.get("details", "")
                    if details:
                        print(f"📋 详细错误信息:\n{details}")
                elif msg_type == "thinking":
                    print(f"\n💭 思考: {content}")

            if not has_error:
                print(f"\n✅ 问题 {i} 回答完成")
            else:
                print(f"\n⚠️  问题 {i} 回答完成（有错误）")

            # 在每个问题之间添加短暂延迟，避免请求过于频繁
            await asyncio.sleep(1)

        print(f"\n{'=' * 60}")
        print("🎉 所有问题测试完成！")
        print(f"{'=' * 60}\n")

    except Exception as e:
        logger.exception(f"❌ 多问题测试失败: {str(e)}")
        raise


async def test_files():
    from pathlib import Path
    thread_id = "rag_test_001"
    user_id = "user_10201"
    model = "qwen2.5-32b-instruct"
    api_key = settings.MODEL_API_KEY

    # 使用 Path 对象确保路径正确解析
    test_file_path = Path(__file__).parent.parent / "OPTIMIZATION_SUMMARY.md"

    # 检查文件是否存在
    if not test_file_path.exists():
        print(f"\n⚠️  测试文件不存在: {test_file_path}")
        print("请在项目根目录创建 README.md 文件或修改测试路径")
        return
    question = "文档说了啥？"

    print("\n🤖 AI正在回答：")
    async for data in files_tongyi(
            model=model,
            api_key=api_key,
            thread_id=thread_id,
            user_id=user_id,
            question=question,
            file_path=test_file_path
    ):
        print(f"\n✅ 输出: {data}")


async def test_fast_chat():
    """测试快速聊天模式"""
    logger.info("=" * 60)
    logger.info("测试快速聊天模式 (Fast Chat Mode)")
    logger.info("=" * 60)
    try:
        has_error = False
        async for data in fast_chat_tongyi(
                model=settings.LLM_MODEL,
                api_key=settings.MODEL_API_KEY,
                thread_id="fast_test",
                user_id="test_user",
                question="我的名字叫啥？"
        ):
            msg_type = data.get("type")
            content = data.get("content", "")

            if msg_type == "token_messages":
                print(content, end="", flush=True)
            elif msg_type == "error":
                has_error = True
                print(f"\n❌ 错误: {content}")
                details = data.get("details", "")
                if details:
                    print(f"📋 详细错误信息:\n{details}")
            elif msg_type == "thinking":
                print(f"\n💭 思考: {content}")

        if not has_error:
            print("\n✅ 快速聊天模式测试完成\n")
        else:
            print("\n⚠️  快速聊天模式测试完成（有错误）\n")
    except Exception as e:
        logger.exception(f"❌ 快速模式测试失败: {str(e)}")
        raise


async def test_deep_chat():
    """测试深度思考模式"""
    logger.info("=" * 60)
    logger.info("测试深度思考模式 (Deep Chat Mode)")
    logger.info("=" * 60)
    try:
        async for data in deep_chat_tongyi(
                model=settings.DEEP_MODEL,
                api_key=settings.MODEL_API_KEY,
                thread_id="deep_test",
                user_id="test_user",
                question="Python最新版本是什么？简单说明其主要特性"
        ):
            msg_type = data.get("type")
            content = data.get("content", "")

            if msg_type == "thinking":
                print(f"\n🤯 深度思考: {content}")
            elif msg_type == "tool_messages":
                print(f"\n🔧 工具调用: {content}")
            elif msg_type == "token_messages":
                print(content, end="", flush=True)
            elif msg_type == "error":
                print(f"\n❌ 错误: {content}")
        print("\n✅ 深度思考模式测试完成\n")
    except Exception as e:
        logger.exception(f"❌ 深度模式测试失败: {str(e)}")
        raise


async def test_expert_chat():
    """测试专家聊天模式"""
    logger.info("=" * 60)
    logger.info("测试专家聊天模式 (Expert Chat Mode)")
    logger.info("=" * 60)
    try:
        async for data in expert_mode_stream(
                question="2+2等于多少？",
                model=settings.EXPERT_MODEL,
                api_key=settings.MODEL_API_KEY,
                thread_id="expert_test",
                user_id="test_user"
        ):
            msg_type = data.get("type")
            content = data.get("content", "")
            expert = data.get("expert", "")

            if msg_type == "thinking":
                print(f"\n🧠 [{expert}] 思考: {content}")
            elif msg_type == "tool_messages":
                print(f"\n🔧 [{expert}] 工具调用: {content}")
            elif msg_type == "token_messages":
                print(content, end="", flush=True)
            elif msg_type == "error":
                print(f"\n❌ 错误: {content}")
        print("\n✅ 专家聊天模式测试完成\n")
    except Exception as e:
        logger.exception(f"❌ 专家模式测试失败: {str(e)}")
        raise

async def test_files():
    from pathlib import Path
    thread_id = "rag_test_001"
    user_id = "user_10201"
    model = "qwen2.5-32b-instruct"
    api_key = settings.MODEL_API_KEY

    # 使用 Path 对象确保路径正确解析
    test_file_path = Path(__file__).parent.parent / "OPTIMIZATION_SUMMARY.md"

    # 检查文件是否存在
    if not test_file_path.exists():
        print(f"\n⚠️  测试文件不存在: {test_file_path}")
        print("请在项目根目录创建 README.md 文件或修改测试路径")
        return
    question = "文档说了啥？"

    print("\n🤖 AI正在回答：")
    async for data in files_tongyi(
            model=model,
            api_key=api_key,
            thread_id=thread_id,
            user_id=user_id,
            question=question,
            file_path=test_file_path
    ):
        print(f"\n✅ 输出: {data}")

async def test_images():
    thread_id = "deep_think_222"
    user_id = "user_10201"
    api_key = settings.MODEL_API_KEY
    model = "qwen-vl-plus"

    question = [
        {"type": "image", "image": "https://dashscope.oss-cn-beijing.aliyuncs.com/images/dog_and_girl.jpeg"},
        {"type": "text", "text": "请描述这张图片"},
    ]

    async for data in images_vl_tongyi(
            model=model,
            api_key=api_key,
            thread_id=thread_id,
            user_id=user_id,
            question=question
    ):
        print("\ndata:", data)

async def test_videos():
    from pathlib import Path
    from app.config import settings
    from app.utils import VideoFrameExtractor
    thread_id = "deep_think_222"
    user_id = "user_10201"
    api_key = settings.MODEL_API_KEY
    model = "qwen-vl-max-latest"

    LOCAL_VIDEO_PATH = Path(__file__).parent.parent / "1.mp4"

    extractor = VideoFrameExtractor()
    video_frames = await extractor.get_vl_video_frames(
        video_path=str(LOCAL_VIDEO_PATH),
        num_frames=4
    )
    question = [
        {"type": "video", "video": video_frames},
        {"type": "text", "text": "描述这个视频的具体过程"},
    ]

    async for data in videos_vl_tongyi(
            model=model,
            api_key=api_key,
            thread_id=thread_id,
            user_id=user_id,
            question=question
    ):
        print("\ndata:", data)
