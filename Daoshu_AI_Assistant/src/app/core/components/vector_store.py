"""
向量存储组件
支持Chroma向量数据库的文档存储和检索
"""
import uuid
from pathlib import Path
from typing import List, Optional, Dict, Any

from app.config import settings, BASE_DIR
from app.core import create_embedding_instance
from app.utils import get_logger

logger = get_logger(__name__)


class VectorStore:
    """向量存储管理"""

    def __init__(self):
        self._embeddings = None
        self._vector_store = None
        self._collection_name_prefix = "kb_"

        # 确定持久化目录
        persist_dir = settings.CHROMA_PERSIST_DIR
        if not persist_dir:
            persist_dir = BASE_DIR / "data" / "chroma"
        self._persist_dir = Path(persist_dir)
        self._persist_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"向量存储初始化，持久化目录: {self._persist_dir}")

    async def _get_embeddings(self):
        """获取嵌入模型实例"""
        if self._embeddings is None:
            self._embeddings = create_embedding_instance(
                provider="dashscope",
                model=settings.EMBEDDING_MODEL,
                dashscope_api_key=settings.EMBEDDING_API_KEY
            )
        return self._embeddings

    async def _get_vector_store(self, knowledge_base_id: str):
        """获取指定知识库的向量存储"""
        from langchain_chroma import Chroma

        embeddings = await self._get_embeddings()
        collection_name = f"{self._collection_name_prefix}{knowledge_base_id}"

        vector_store = Chroma(
            collection_name=collection_name,
            embedding_function=embeddings,
            persist_directory=str(self._persist_dir)
        )
        return vector_store

    async def add_documents(
            self,
            knowledge_base_id: str,
            chunks: List[str],
            metadata: Optional[List[Dict[str, Any]]] = None
    ) -> List[str]:
        """
        添加文档块到向量存储
        
        Args:
            knowledge_base_id: 知识库ID
            chunks: 文本块列表
            metadata: 元数据列表（可选）
            
        Returns:
            添加的文档ID列表
        """
        vector_store = await self._get_vector_store(knowledge_base_id)

        if metadata is None:
            metadata = [{} for _ in chunks]

        # 确保每个元数据有唯一ID
        for i, meta in enumerate(metadata):
            if "id" not in meta:
                meta["id"] = str(uuid.uuid4())
            if "chunk_index" not in meta:
                meta["chunk_index"] = i

        # 添加到向量存储
        ids = [meta["id"] for meta in metadata]
        await vector_store.aadd_texts(
            texts=chunks,
            metadatas=metadata,
            ids=ids
        )

        logger.info(f"添加文档到向量存储: {len(chunks)} 块, 知识库: {knowledge_base_id}")
        return ids

    async def similarity_search(
            self,
            knowledge_base_id: str,
            query: str,
            k: int = 5,
            filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        相似度搜索
        
        Args:
            knowledge_base_id: 知识库ID
            query: 查询文本
            k: 返回结果数量
            filter_metadata: 元数据过滤条件
            
        Returns:
            搜索结果列表，包含文本内容、元数据和相似度分数
        """
        vector_store = await self._get_vector_store(knowledge_base_id)

        # 执行搜索
        docs = await vector_store.asimilarity_search_with_score(
            query=query,
            k=k,
            filter=filter_metadata
        )

        # 格式化结果
        results = []
        for doc, score in docs:
            results.append({
                "content": doc.page_content,
                "metadata": doc.metadata,
                "score": float(score)
            })

        logger.info(f"相似度搜索完成: {len(results)} 结果, 知识库: {knowledge_base_id}")
        return results

    async def delete_documents(
            self,
            knowledge_base_id: str,
            document_ids: Optional[List[str]] = None,
            filter_metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        删除文档
        
        Args:
            knowledge_base_id: 知识库ID
            document_ids: 文档ID列表（可选）
            filter_metadata: 元数据过滤条件（可选）
            
        Returns:
            是否成功
        """
        try:
            vector_store = await self._get_vector_store(knowledge_base_id)

            if document_ids:
                await vector_store.adelete(ids=document_ids)
            elif filter_metadata:
                # 通过元数据过滤删除（需要先查找）
                # 注意：Chroma的filter功能可能有限制
                logger.warning("通过元数据过滤删除暂不支持，请提供文档ID")
                return False
            else:
                # 删除整个集合
                from langchain_chroma import Chroma
                import chromadb

                collection_name = f"{self._collection_name_prefix}{knowledge_base_id}"

                client = chromadb.PersistentClient(path=str(self._persist_dir))
                try:
                    client.delete_collection(name=collection_name)
                    logger.info(f"删除向量集合成功: {collection_name}")
                except ValueError:
                    logger.warning(f"向量集合不存在: {collection_name}")

            logger.info(f"删除文档成功, 知识库: {knowledge_base_id}")
            return True
        except Exception as e:
            logger.error(f"删除文档失败: {e}", exc_info=True)
            return False

    async def get_document_count(self, knowledge_base_id: str) -> int:
        """获取知识库中的文档块数量"""
        try:
            vector_store = await self._get_vector_store(knowledge_base_id)
            collection = vector_store._collection
            return collection.count()
        except Exception:
            return 0


# 全局单例
_vector_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    """获取向量存储单例"""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store
