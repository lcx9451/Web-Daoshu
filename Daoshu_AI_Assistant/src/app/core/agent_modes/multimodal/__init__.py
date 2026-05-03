"""
多模态服务模块
提供图片、视频、文档聊天和语音聊天功能
"""
from .image_chat import images_vl_tongyi
from .video_chat import videos_vl_tongyi
from .files_chat import files_tongyi, process_local_document, retrieve_document_context
from .knowledge_chat import (
    knowledge_chat_tongyi,
    quick_knowledge_search,
    KnowledgeChatError
)
from .voice_interaction import (
    VoiceCall,
)
from .utils import (
    MultimodalError,
    ImageProcessingError,
    VideoProcessingError,
    DocumentProcessingError,
    get_file_format_from_path,
    format_document_context,
    safe_delete_file
)
from .config import (
    VLConfig,
    IMAGE_VL_CONFIG,
    IMAGE_SYSTEM_PROMPT,
    VIDEO_VL_CONFIG,
    VIDEO_SYSTEM_PROMPT,
    VIDEO_NUM_FRAMES,
    RAG_CONFIG,
    RAGFileConfig,
    RAG_SYSTEM_PROMPT,
    CHINESE_SEPARATORS,
    KNOWLEDGE_CHAT_CONFIG,
    KNOWLEDGE_SYSTEM_PROMPT,
    VOICE_CONFIG,
    VoiceConfig,
    VOICE_SYSTEM_PROMPT
)

__all__ = [
    # ==================== 核心聊天函数 ====================
    "images_vl_tongyi",
    "videos_vl_tongyi",
    "files_tongyi",
    "knowledge_chat_tongyi",
    "VoiceCall",
    
    # ==================== 工具函数 ====================
    # RAG工具
    "process_local_document",
    "retrieve_document_context",
    "quick_knowledge_search",

    # ==================== 异常类 ====================
    "MultimodalError",
    "ImageProcessingError",
    "VideoProcessingError",
    "DocumentProcessingError",
    "KnowledgeChatError",

    # ==================== 工具函数 ====================
    "get_file_format_from_path",
    "format_document_context",
    "safe_delete_file",
    
    # ==================== 配置 ====================
    "VLConfig",
    "IMAGE_VL_CONFIG",
    "IMAGE_SYSTEM_PROMPT",
    "VIDEO_VL_CONFIG",
    "VIDEO_SYSTEM_PROMPT",
    "VIDEO_NUM_FRAMES",
    "RAG_CONFIG",
    "RAGFileConfig",
    "RAG_SYSTEM_PROMPT",
    "CHINESE_SEPARATORS",
    "KNOWLEDGE_CHAT_CONFIG",
    "KNOWLEDGE_SYSTEM_PROMPT",
    "VOICE_CONFIG",
    "VoiceConfig",
    "VOICE_SYSTEM_PROMPT",
]
