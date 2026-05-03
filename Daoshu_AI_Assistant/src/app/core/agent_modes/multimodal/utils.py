"""
多模态服务通用工具模块
提供统一的异常处理、工具函数等
"""
from pathlib import Path

from app.utils import get_logger

logger = get_logger(__name__)


# ====================== 自定义异常类 ======================
class MultimodalError(Exception):
    """多模态服务基础异常"""
    pass


class ImageProcessingError(MultimodalError):
    """图片处理异常"""
    pass


class VideoProcessingError(MultimodalError):
    """视频处理异常"""
    pass


class DocumentProcessingError(MultimodalError):
    """文档处理异常"""
    pass


# ====================== 文档格式工具 ======================
def get_file_format_from_path(file_path: str | Path) -> str:
    """
    从文件路径自动提取文件格式（小写、无后缀点）
    例：test.docx -> docx，test.MD -> md
    """
    file_path = Path(file_path)
    file_format = file_path.suffix.lower().lstrip(".")
    return file_format


def format_document_context(docs) -> str:
    """将检索到的文档片段格式化（LLM可识别的文本）"""
    return "\n\n---\n\n".join([f"文档内容：{doc.page_content}" for doc in docs])


def safe_delete_file(file_path: str | Path) -> bool:
    """
    安全删除文件
    返回：是否成功
    """
    try:
        file_path = Path(file_path)
        if file_path.exists():
            file_path.unlink()
            logger.debug(f"已删除文件: {file_path}")
            return True
        return False
    except Exception as e:
        logger.warning(f"删除文件失败: {file_path}, 错误: {e}")
        return False
