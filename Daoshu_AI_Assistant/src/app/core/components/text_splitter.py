"""
文本分割器
提供多种文本分割策略，参考LangChain、LlamaIndex等主流框架的最佳实践

核心原则：
1. 优先保持语义完整性
2. 使用token而非字符计算块大小
3. 合理的块重叠以保持上下文连贯
4. 支持中文和英文的优化分割
"""
import math
import re
from typing import List, Optional
from enum import Enum

import numpy as np

from app.config import settings
from app.core import create_embedding_instance
from app.utils import get_logger

logger = get_logger(__name__)


# 尝试导入tokenizer
try:
    import tiktoken
    TIKTOKEN_AVAILABLE = True
except ImportError:
    TIKTOKEN_AVAILABLE = False
    logger.warning("tiktoken未安装，将使用字符数计算。建议安装: pip install tiktoken")


class SplitStrategy(str, Enum):
    """文本分割策略"""
    FIXED_SIZE = "fixed_size"  # 固定大小分割
    PARAGRAPH = "paragraph"  # 按段落分割
    SENTENCE = "sentence"  # 按句子分割
    SEMANTIC = "semantic"  # 语义分割（需要embedding模型）
    RECURSIVE = "recursive"  # 递归字符分割（默认，主流框架标准做法）


class TextSplitter:
    """
    文本分割器
    参考LangChain RecursiveCharacterTextSplitter的设计思想
    """

    def __init__(
        self,
        strategy: SplitStrategy = SplitStrategy.RECURSIVE,
        chunk_size: int = 1000,  # 这里表示token数，如果没有tokenizer则回退到字符数
        chunk_overlap: int = 200,
        separators: Optional[List[str]] = None,
        model_name: str = "gpt-3.5-turbo",  # 用于tokenizer
        semantic_similarity_threshold: float = 0.7,  # 语义相似度阈值
    ):
        """
        初始化文本分割器
        
        Args:
            strategy: 分割策略
            chunk_size: 目标块大小（token数，或字符数作为回退）
            chunk_overlap: 块重叠大小
            separators: 分隔符列表（仅部分策略使用）
            model_name: 用于tokenizer的模型名称
            semantic_similarity_threshold: 语义相似度阈值（0-1），低于此值认为是语义边界
        """
        self.strategy = strategy
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.model_name = model_name
        self.semantic_similarity_threshold = semantic_similarity_threshold
        
        # 分隔符优先级：从大语义单元到小语义单元
        # 先尝试按双换行（段落）、单换行、句子结束符、空格、最后才按字符
        self.separators = separators or [
            "\n\n\n",  # 多个空行
            "\n\n",  # 双换行（段落）
            "\n",  # 单换行
            "。", "！", "？",  # 中文句子结束
            ".", "!", "?",  # 英文句子结束
            "；", ";",  # 分号
            "：", ":",  # 冒号
            "，", ",",  # 逗号
            " ",  # 空格
            "",  # 最后按字符分割
        ]
        
        # 初始化tokenizer
        self.tokenizer = None
        self._init_tokenizer()
        
        # 初始化embedding模型（懒加载）
        self._embeddings = None

    def _init_tokenizer(self):
        """初始化tokenizer"""
        if TIKTOKEN_AVAILABLE:
            try:
                self.tokenizer = tiktoken.encoding_for_model(self.model_name)
                logger.info(f"使用tiktoken tokenizer: {self.model_name}")
            except KeyError:
                # 如果模型不认识，使用cl100k_base（gpt-3.5-turbo和gpt-4使用的）
                try:
                    self.tokenizer = tiktoken.get_encoding("cl100k_base")
                    logger.info(f"使用tiktoken tokenizer: cl100k_base")
                except Exception as e:
                    logger.warning(f"初始化tokenizer失败: {e}，将使用字符数计算")

    async def _get_embeddings(self):
        """获取embedding模型实例"""
        if self._embeddings is None:
            self._embeddings = create_embedding_instance(
                provider="dashscope",
                model=settings.EMBEDDING_MODEL,
                dashscope_api_key=settings.EMBEDDING_API_KEY
            )
        return self._embeddings

    def _length_function(self, text: str) -> int:
        """
        计算文本长度
        优先使用tokenizer，没有则回退到字符数
        """
        if self.tokenizer:
            return len(self.tokenizer.encode(text))
        return len(text)

    async def split_text(self, text: str, filename: Optional[str] = None) -> List[str]:
        """
        分割文本
        
        Args:
            text: 待分割的文本
            filename: 文件名（用于日志）
            
        Returns:
            分割后的文本块列表
        """
        if not text.strip():
            return []

        try:
            if self.strategy == SplitStrategy.FIXED_SIZE:
                chunks = self._split_fixed_size(text)
            elif self.strategy == SplitStrategy.PARAGRAPH:
                chunks = self._split_paragraph(text)
            elif self.strategy == SplitStrategy.SENTENCE:
                chunks = self._split_sentence(text)
            elif self.strategy == SplitStrategy.RECURSIVE:
                chunks = self._split_recursive(text)
            elif self.strategy == SplitStrategy.SEMANTIC:
                chunks = await self._split_semantic(text)
            else:
                chunks = self._split_recursive(text)

            logger.info(f"文本分割完成: {len(chunks)} 块, 文件: {filename or 'unknown'}, 策略: {self.strategy.value}")
            
            # 记录块大小统计
            if chunks:
                lengths = [self._length_function(c) for c in chunks]
                avg_len = sum(lengths) / len(lengths)
                max_len = max(lengths)
                min_len = min(lengths)
                logger.info(f"块大小统计 - 平均: {avg_len:.0f}, 最大: {max_len}, 最小: {min_len}")
            
            return chunks

        except Exception as e:
            logger.error(f"文本分割失败: {e}", exc_info=True)
            # 回退到基础分割
            return self._split_fixed_size(text)

    def _split_fixed_size(self, text: str) -> List[str]:
        """固定大小分割（简单但效果一般）"""
        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + self.chunk_size
            chunk = text[start:end]
            chunks.append(chunk.strip())
            start = end - self.chunk_overlap

        return [c for c in chunks if c]

    def _split_paragraph(self, text: str) -> List[str]:
        """按段落分割"""
        paragraphs = re.split(r'\n\s*\n', text)
        chunks = []
        current_chunk = ""

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            current_length = self._length_function(current_chunk)
            para_length = self._length_function(para)
            
            if current_length + para_length <= self.chunk_size:
                current_chunk += ("\n\n" if current_chunk else "") + para
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                if para_length > self.chunk_size:
                    # 段落过长，用递归分割
                    sub_chunks = self._split_recursive(para)
                    chunks.extend(sub_chunks)
                else:
                    current_chunk = para

        if current_chunk:
            chunks.append(current_chunk)

        return chunks

    def _split_sentence(self, text: str) -> List[str]:
        """按句子分割"""
        # 中文和英文句子分隔符
        sentence_endings = r'([。！？.!?])'
        sentences = re.split(sentence_endings, text)

        chunks = []
        current_chunk = ""

        for i in range(0, len(sentences), 2):
            sentence = sentences[i]
            if i + 1 < len(sentences):
                sentence += sentences[i + 1]

            sentence = sentence.strip()
            if not sentence:
                continue

            current_length = self._length_function(current_chunk)
            sentence_length = self._length_function(sentence)
            
            if current_length + sentence_length <= self.chunk_size:
                current_chunk += (" " if current_chunk else "") + sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = sentence

        if current_chunk:
            chunks.append(current_chunk)

        return chunks

    def _split_recursive(self, text: str) -> List[str]:
        """
        递归字符分割
        这是LangChain等框架的标准做法：
        - 优先使用大的分隔符（保持语义完整性）
        - 逐步降级到小的分隔符
        """
        return self._recursive_split(text, self.separators)

    def _recursive_split(self, text: str, separators: List[str]) -> List[str]:
        """递归分割实现"""
        if not separators:
            return self._split_fixed_size(text)

        separator = separators[0]
        remaining_separators = separators[1:]

        if not separator:
            return self._split_fixed_size(text)

        splits = text.split(separator)
        chunks = []
        current_chunk = []
        current_length = 0  # 使用token长度（或字符长度）

        for split in splits:
            split = split.strip()
            if not split:
                continue

            split_length = self._length_function(split)
            separator_length = self._length_function(separator) if separator else 0

            if current_length + split_length + separator_length <= self.chunk_size:
                current_chunk.append(split)
                current_length += split_length + separator_length
            else:
                if current_chunk:
                    chunk = separator.join(current_chunk).strip()
                    if chunk:
                        chunks.append(chunk)

                if split_length > self.chunk_size:
                    # 单个分段过大，继续递归分割
                    sub_chunks = self._recursive_split(split, remaining_separators)
                    chunks.extend(sub_chunks)
                else:
                    current_chunk = [split]
                    current_length = split_length

        if current_chunk:
            chunk = separator.join(current_chunk).strip()
            if chunk:
                chunks.append(chunk)

        # 处理块重叠
        if self.chunk_overlap > 0 and len(chunks) > 1:
            return self._add_overlap(chunks)

        return chunks

    def _add_overlap(self, chunks: List[str]) -> List[str]:
        """添加块重叠"""
        overlapping_chunks = []
        
        for i, chunk in enumerate(chunks):
            if i == 0:
                overlapping_chunks.append(chunk)
                continue
            
            # 获取前一个块的最后部分作为重叠
            prev_chunk = chunks[i - 1]
            prev_tokens = self._tokenize(prev_chunk)
            overlap_tokens = prev_tokens[-self.chunk_overlap:] if len(prev_tokens) > self.chunk_overlap else prev_tokens
            overlap_text = self._detokenize(overlap_tokens)
            
            # 合并重叠部分和当前块
            new_chunk = overlap_text + chunk
            overlapping_chunks.append(new_chunk)
        
        return overlapping_chunks

    def _tokenize(self, text: str) -> List[int]:
        """分词"""
        if self.tokenizer:
            return self.tokenizer.encode(text)
        return list(text)  # 回退到字符

    def _detokenize(self, tokens: List[int]) -> str:
        """反分词"""
        if self.tokenizer:
            return self.tokenizer.decode(tokens)
        return ''.join(tokens)  # 回退到字符

    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """计算余弦相似度"""
        vec1_array = np.array(vec1)
        vec2_array = np.array(vec2)
        
        dot_product = np.dot(vec1_array, vec2_array)
        norm1 = np.linalg.norm(vec1_array)
        norm2 = np.linalg.norm(vec2_array)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)

    async def _split_semantic(self, text: str) -> List[str]:
        """
        语义分割
        使用embedding模型进行语义分割，参考LangChain SemanticChunker的思想
        
        算法步骤：
        1. 将文本先按句子分割成初始小块
        2. 为每个小块生成embedding
        3. 计算相邻块的余弦相似度
        4. 当相似度低于阈值时，认为是语义边界
        5. 根据语义边界合并成合适大小的块
        """
        logger.info(f"开始语义分割，相似度阈值: {self.semantic_similarity_threshold}")
        
        # 先按句子分割成初始小块
        sentence_chunks = self._split_sentence(text)
        
        if len(sentence_chunks) <= 1:
            logger.info("文本过短，无需语义分割")
            return sentence_chunks
        
        try:
            # 获取embedding模型
            embeddings = await self._get_embeddings()
            
            # 为每个句子生成embedding
            logger.info(f"为 {len(sentence_chunks)} 个句子生成embedding")
            sentence_embeddings = []
            batch_size = 10  # 批量处理
            
            for i in range(0, len(sentence_chunks), batch_size):
                batch = sentence_chunks[i:i + batch_size]
                try:
                    batch_embeddings = await embeddings.aembed_documents(batch)
                    sentence_embeddings.extend(batch_embeddings)
                except Exception as e:
                    logger.warning(f"批次embedding生成失败: {e}，使用零向量")
                    sentence_embeddings.extend([[0.0] * 10 for _ in batch])
            
            # 计算相邻句子的相似度
            similarities = []
            for i in range(len(sentence_embeddings) - 1):
                sim = self._cosine_similarity(
                    sentence_embeddings[i], 
                    sentence_embeddings[i + 1]
                )
                similarities.append(sim)
            
            # 计算相似度的统计指标，用于动态调整阈值
            if similarities:
                avg_similarity = np.mean(similarities)
                std_similarity = np.std(similarities)
                dynamic_threshold = max(
                    self.semantic_similarity_threshold,
                    avg_similarity - 0.5 * std_similarity
                )
                logger.info(f"相似度统计 - 平均: {avg_similarity:.3f}, 标准差: {std_similarity:.3f}, 动态阈值: {dynamic_threshold:.3f}")
            else:
                dynamic_threshold = self.semantic_similarity_threshold
            
            # 寻找语义边界并合并块
            chunks = []
            current_chunk = sentence_chunks[0]
            current_length = self._length_function(current_chunk)
            
            for i in range(len(similarities)):
                next_sentence = sentence_chunks[i + 1]
                next_length = self._length_function(next_sentence)
                
                # 检查是否应该合并
                should_merge = (
                    similarities[i] >= dynamic_threshold and 
                    current_length + next_length <= self.chunk_size
                )
                
                if should_merge:
                    # 合并句子
                    current_chunk += " " + next_sentence
                    current_length += next_length
                else:
                    # 发现语义边界，完成当前块
                    chunks.append(current_chunk.strip())
                    current_chunk = next_sentence
                    current_length = next_length
            
            # 添加最后一个块
            if current_chunk:
                chunks.append(current_chunk.strip())
            
            # 处理块重叠
            if self.chunk_overlap > 0 and len(chunks) > 1:
                chunks = self._add_overlap(chunks)
            
            logger.info(f"语义分割完成: {len(chunks)} 块")
            return chunks
            
        except Exception as e:
            logger.error(f"语义分割失败: {e}，回退到递归分割", exc_info=True)
            return self._split_recursive(text)
