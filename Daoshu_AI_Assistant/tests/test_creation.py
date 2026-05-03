from app.config import settings
from app.core.agent_modes.generation import generate_images, generate_audio, wanxiang_generate_images, generate_video
from app.core.agent_modes.multimodal import knowledge_chat_tongyi
from app.core.components import get_oss_storage


def test_images():
    PROMPT = "生成一个中国风美女"
    try:
        image_urls = generate_images(prompt=PROMPT)
        print(f"图片URL列表: {image_urls}")
    except Exception as e:
        print(f"生成失败: {e}")


def test_tts():
    TEXT = "那我来给大家推荐一款T恤，这款真的超级好看"
    try:
        audio_url = generate_audio(text=TEXT, voice="Cherry")
        print(f"音频URL: {audio_url}")
    except Exception as e:
        print(f"合成失败: {e}")


def test_wan_images():
    CONTENT = "生成一个美女"
    try:
        image_urls = wanxiang_generate_images(content=CONTENT)
        print(f"图片URL列表: {image_urls}")
    except Exception as e:
        print(f"生成失败: {e}")


def test_wan_videos():
    PROMPT = "一个史诗级可爱的场景"
    AUDIO_URL = "https://help-static-aliyun-doc.aliyuncs.com/file-manage-files/zh-CN/20250923/hbiayh/%E4%BB%8E%E5%86%9B%E8%A1%8C.mp3"

    try:
        video_url = generate_video(
            prompt=PROMPT,
            audio_url=AUDIO_URL,
            size="1280*720",
            duration=10
        )
        print(f"视频URL: {video_url}")
    except Exception as e:
        print(f"生成失败: {e}")


async def test_aliyun():
    # oss = get_oss_storage()
    # # lists = await oss.list_files()
    # # print("\nlists:",lists)
    # # print("\n")
    #
    # # 测试文本文件（可以直接 decode）
    # content = await oss.get_file_content("道枢AI智能助手.md")
    # text = content.decode("utf-8")
    # print("\n📄 MD文件内容预览:")
    # print(text[:300])  # 只打印前300字符
    # print("\n")
    #
    # object_key = "基于改进YOLOv10的芯片表面缺陷检测方法V1.docx"
    # # 1. 获取文件内容
    # file_content = await oss.get_file_content(object_key)
    #
    # # 2. 保存到临时文件
    # from pathlib import Path
    # temp_dir = Path("data/temp")
    # temp_dir.mkdir(parents=True, exist_ok=True)
    # temp_path = temp_dir / f"temp_{Path(object_key).name}"
    #
    # with open(temp_path, 'wb') as f:
    #     f.write(file_content)
    #
    # try:
    #     # 3. 解析文档
    #     from app.core.components import DocumentParser
    #     text_content = await DocumentParser.parse(temp_path)
    #     print(f"\n✅ DOCX文本提取成功，长度: {len(text_content)} 字符")
    #     print(f"内容预览: {text_content[:300]}")
    #     #
    #     # # 4. 文本分割
    #     # from app.core.components import TextSplitter, SplitStrategy
    #     # splitter = TextSplitter(
    #     #     strategy=SplitStrategy.SEMANTIC,
    #     #     chunk_size=1000,
    #     #     chunk_overlap=200
    #     # )
    #     # chunks = await splitter.split_text(text_content, filename=object_key)
    #     #
    #     # return {
    #     #     "text": text_content,
    #     #     "chunks": chunks,
    #     #     "chunk_count": len(chunks)
    #     # }
    #
    # finally:
    #     # 5. 清理临时文件
    #     if temp_path.exists():
    #         temp_path.unlink()
    oss = get_oss_storage()

    object_key = "道枢AI智能助手.md"
    content = await oss.get_file_content(object_key)

    from pathlib import Path
    temp_dir = Path("data/temp")
    temp_dir.mkdir(parents=True, exist_ok=True)
    temp_path = temp_dir / f"temp_{Path(object_key).name}"

    try:
        with open(temp_path, 'wb') as f:
            f.write(content)

        from app.core.components import DocumentParser

        text = await DocumentParser.parse(temp_path)
        print("text:",text)

    finally:
        if temp_path.exists():
            temp_path.unlink()


async def test_knowledge():
    """测试知识库聊天"""
    thread_id = "knowledge_test_001"
    user_id = "user_10201"
    model = "qwen2.5-72b-instruct"
    api_key = settings.MODEL_API_KEY
    knowledge_base_id = 1
    question = "这个知识库讲了什么内容？"

    print("\n🤖 知识库测试开始：")
    print(f"问题: {question}")
    print(f"知识库ID: {knowledge_base_id}")
    print("\n" + "=" * 50)

    try:
        async for data in knowledge_chat_tongyi(
                model=model,
                api_key=api_key,
                thread_id=thread_id,
                user_id=user_id,
                question=question,
                knowledge_base_id=knowledge_base_id
        ):
            print(f"\n✅ 输出: {data}")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
