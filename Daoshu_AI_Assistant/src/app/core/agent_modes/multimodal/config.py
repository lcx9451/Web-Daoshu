"""
多模态服务统一配置模块
集中管理所有多模态服务的配置和常量
"""
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict

from app.config import BASE_DIR
from app.utils import get_logger

logger = get_logger(__name__)


# ====================== 多模态通用配置 ======================
@dataclass
class VLConfig:
    """视觉语言模型配置"""
    streaming: bool = True
    provider: str = "tongyi"
    agent_name: str = ""


# ====================== 图片配置 ======================
IMAGE_VL_CONFIG = VLConfig(
    agent_name="images_vl_agent"
)

IMAGE_SYSTEM_PROMPT = """
你是专业多模态视觉AI助手，支持多张图片+文本输入。
1. 精准识别所有图片的内容、物体、场景、人物
2. 多图时分别描述，再综合回答
3. 严格依据图片内容，不编造
4. 流式输出，简洁清晰
""".strip()

# ====================== 视频配置 ======================
VIDEO_VL_CONFIG = VLConfig(
    agent_name="videos_vl_agent"
)

VIDEO_SYSTEM_PROMPT = """
你是视觉AI助手，专注处理视频+文本多模态输入，具备专业的视频图像识别、细节分析、场景理解能力。
""".strip()

VIDEO_NUM_FRAMES = 4  # 默认抽帧数量

# ====================== RAG配置 ======================
RAG_CONFIG = VLConfig(
    agent_name="rag_agent"
)


class RAGFileConfig:
    """RAG文档处理配置"""
    # 路径配置
    UPLOAD_DIR: Path = BASE_DIR / "data" / "temp"
    EMBEDDINGS_DB_DIR: Path = BASE_DIR / "data" / "embeddings_db"
    # 文件限制
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    # 检索配置
    RETRIEVE_K = 3
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 200
    # 支持格式
    SUPPORTED_FORMATS: Dict[str, str] = {
        'pdf': 'application/pdf',
        'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'txt': 'text/plain',
        'csv': 'text/csv',
        'json': 'application/json',
        'html': 'text/html',
        'md': 'text/markdown',
        'markdown': 'text/markdown'
    }


RAG_SYSTEM_PROMPT = """
你是专业的文档问答助手，严格基于提供的文档内容回答。
规则：
1. 如果用户让你总结/介绍文档，直接概括文档的核心内容
2. 回答必须来自文档，不编造、不使用外部知识
3. 无相关内容时，才回复：未在文档中找到对应信息
""".strip()

# ====================== 知识库聊天配置 ======================
KNOWLEDGE_CHAT_CONFIG = VLConfig(
    agent_name="knowledge_chat_agent"
)

KNOWLEDGE_SYSTEM_PROMPT = """
你是专业的知识库问答助手，严格基于检索到的知识库内容回答。
规则：
1. 回答必须来自提供的知识库文档，不编造、不使用外部知识
2. 可以引用多个文档片段，综合回答
3. 参考来源要标注清楚（文档名称）
4. 无相关内容时，回复：未在知识库中找到相关信息
5. 回答要准确、简洁、有条理
""".strip()

# ====================== 语音配置 ======================
VOICE_CONFIG = VLConfig(
    agent_name="voice_chat_agent"
)


@dataclass
class VoiceConfig:
    """语音服务配置"""
    # 路径配置
    UPLOAD_DIR: Path = BASE_DIR / "data" / "voice" / "uploads"
    OUTPUT_DIR: Path = BASE_DIR / "data" / "voice" / "outputs"
    # 文件限制
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    # 支持的音频格式
    SUPPORTED_FORMATS: Dict[str, str] = field(default_factory=lambda: {
        'wav': 'audio/wav',
        'mp3': 'audio/mpeg',
        'm4a': 'audio/mp4',
        'aac': 'audio/aac',
        'ogg': 'audio/ogg',
        'flac': 'audio/flac',
        'pcm': 'audio/pcm'
    })
    # 阿里云语音配置（默认值）
    ASR_MODEL: str = "paraformer-v2"
    TTS_MODEL: str = "cosyvoice-v3"
    TTS_VOICE: str = "zhixiaobai-v3"
    TTS_FORMAT: str = "mp3"
    TTS_SAMPLE_RATE: int = 16000
    TTS_SPEED: float = 1.0
    TTS_VOLUME: float = 1.0
    # 流式配置
    STREAMING_CHUNK_SIZE: int = 1024  # 流式音频块大小


VOICE_SYSTEM_PROMPT = """
你是专业的语音助手，为用户提供自然、流畅的对话体验。
特点：
1. 自然对话，亲切友好
2. 准确理解用户意图
3. 可以处理各种话题的交流
4. 保持回答简洁明了
5. 支持上下文理解
""".strip()

# ====================== 中文文档分割配置 ======================
CHINESE_SEPARATORS = [
    "\n\n",  # 1. 段落分隔（最高优先级）
    "\n",  # 2. 单行分隔
    "。", "！", "？", "；",  # 3. 中文句子结束符
    "，",  # 4. 中文逗号
    "、",  # 5. 中文顿号
    " ",  # 空格（英文单词分隔）
    ""  # 兜底：逐字分割
]

# ====================== 自动创建目录 ======================
for dir_path in [RAGFileConfig.UPLOAD_DIR, RAGFileConfig.EMBEDDINGS_DB_DIR,
                 VoiceConfig.UPLOAD_DIR, VoiceConfig.OUTPUT_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# ====================== 初始化日志 ======================
logger.info("✅ 多模态服务配置模块加载完成")
