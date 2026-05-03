"""
文档解析器
支持多种文档格式的解析和文本提取
"""
from typing import List, IO
from pathlib import Path
import io

from app.utils import get_logger

logger = get_logger(__name__)


class DocumentParser:
    """文档解析器 - 支持多种格式"""

    # 支持的文档类型
    SUPPORTED_EXTENSIONS = {
        ".pdf", ".txt", ".md", ".markdown",
        ".docx", ".html", ".csv", ".json",
    }

    @classmethod
    def is_supported(cls, filename: str) -> bool:
        """检查文件是否支持"""
        ext = Path(filename).suffix.lower()
        return ext in cls.SUPPORTED_EXTENSIONS

    @classmethod
    async def parse(cls, file_path: Path) -> str:
        """
        解析文档并提取文本内容
        
        Args:
            file_path: 文件路径
            
        Returns:
            提取的文本内容
        """
        ext = file_path.suffix.lower()

        try:
            if ext == ".pdf":
                return await cls._parse_pdf(file_path)
            elif ext in [".txt", ".md", ".markdown"]:
                return await cls._parse_text(file_path)
            elif ext in [".doc", ".docx"]:
                return await cls._parse_doc(file_path)
            elif ext in [".html", ".htm"]:
                return await cls._parse_html(file_path)
            else:
                logger.warning(f"不支持的文件类型，尝试作为文本解析: {ext}")
                return await cls._parse_text(file_path)
        except Exception as e:
            logger.error(f"文档解析失败: {file_path}, 错误: {e}", exc_info=True)
            raise

    @classmethod
    async def _parse_pdf(cls, file_path: Path) -> str:
        """解析PDF文件"""
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(file_path))
            text_parts = []
            for page in reader.pages:
                text = page.extract_text() or ""
                text_parts.append(text)
            return "\n\n".join(text_parts)
        except ImportError:
            logger.error("pypdf未安装，无法解析PDF")
            raise

    @classmethod
    async def _parse_text(cls, file_path: Path) -> str:
        """解析文本文件"""
        import chardet
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            result = chardet.detect(raw_data)
            encoding = result.get('encoding', 'utf-8')

        try:
            return raw_data.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            return raw_data.decode('utf-8', errors='replace')

    @classmethod
    async def _parse_doc(cls, file_path: Path) -> str:
        """解析Word文档"""
        try:
            if file_path.suffix.lower() == ".docx":
                from docx import Document
                doc = Document(str(file_path))
                text_parts = [para.text for para in doc.paragraphs]
                return "\n".join(text_parts)
            else:
                # 尝试使用docx2txt解析.doc文件
                try:
                    import docx2txt
                    return docx2txt.process(str(file_path))
                except ImportError:
                    logger.error("docx2txt未安装，无法解析DOC文件")
                    raise
        except Exception as e:
            logger.error(f"Word文档解析失败: {e}", exc_info=True)
            raise

    @classmethod
    async def _parse_html(cls, file_path: Path) -> str:
        """解析HTML文件"""
        try:
            from bs4 import BeautifulSoup
            with open(file_path, 'r', encoding='utf-8') as f:
                soup = BeautifulSoup(f.read(), 'html.parser')
            return soup.get_text(separator='\n', strip=True)
        except ImportError:
            logger.error("beautifulsoup4未安装，无法解析HTML")
            raise
