"""
知识库服务层
提供知识库管理、文档处理等核心业务逻辑
企业级实现
"""
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any, BinaryIO

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.components import (
    get_oss_storage,
    get_vector_store,
    DocumentParser,
    TextSplitter,
    SplitStrategy
)
from app.models import KnowledgeBase, Document
from app.schemas import (
    KnowledgeBaseCreate,
    KnowledgeBaseUpdate
)
from app.utils import get_logger

logger = get_logger(__name__)


class KnowledgeService:
    """知识库服务 - 企业级实现"""

    def __init__(self, db: AsyncSession):
        self.db = db

    # ==================== 知识库管理 ====================

    async def create_knowledge_base(
            self,
            user_id: int,
            data: KnowledgeBaseCreate
    ) -> KnowledgeBase:
        """
        创建知识库

        Args:
            user_id: 用户ID
            data: 知识库创建数据

        Returns:
            创建的知识库
        """
        kb = KnowledgeBase(
            name=data.name,
            description=data.description,
            is_public=data.is_public or False,
            user_id=user_id
        )
        self.db.add(kb)
        await self.db.commit()
        await self.db.refresh(kb)

        logger.info(f"✅ 知识库创建成功: {kb.name}, user_id: {user_id}")
        return kb

    async def get_knowledge_base(
            self,
            kb_id: int,
            user_id: int
    ) -> Optional[KnowledgeBase]:
        """
        获取知识库详情

        Args:
            kb_id: 知识库ID
            user_id: 用户ID

        Returns:
            知识库，不存在返回None
        """
        result = await self.db.execute(
            select(KnowledgeBase)
            .where(
                KnowledgeBase.id == kb_id,
                KnowledgeBase.user_id == user_id
            )
            .options(selectinload(KnowledgeBase.documents))
        )
        kb = result.scalar_one_or_none()
        return kb

    async def list_knowledge_bases(
            self,
            user_id: int,
            skip: int = 0,
            limit: int = 100
    ) -> List[KnowledgeBase]:
        """
        列出用户的所有知识库

        Args:
            user_id: 用户ID
            skip: 跳过数量
            limit: 返回数量限制

        Returns:
            知识库列表
        """
        result = await self.db.execute(
            select(KnowledgeBase)
            .where(KnowledgeBase.user_id == user_id)
            .options(selectinload(KnowledgeBase.documents))
            .order_by(KnowledgeBase.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def update_knowledge_base(
            self,
            kb_id: int,
            user_id: int,
            data: KnowledgeBaseUpdate
    ) -> Optional[KnowledgeBase]:
        """
        更新知识库

        Args:
            kb_id: 知识库ID
            user_id: 用户ID
            data: 更新数据

        Returns:
            更新后的知识库，不存在返回None
        """
        kb = await self.get_knowledge_base(kb_id, user_id)
        if not kb:
            return None

        if data.name is not None:
            kb.name = data.name
        if data.description is not None:
            kb.description = data.description
        if data.is_public is not None:
            kb.is_public = data.is_public

        await self.db.commit()
        await self.db.refresh(kb)

        logger.info(f"✅ 知识库更新成功: {kb.name}")
        return kb

    async def delete_knowledge_base(
            self,
            kb_id: int,
            user_id: int
    ) -> bool:
        """
        删除知识库（级联删除所有文档）

        Args:
            kb_id: 知识库ID
            user_id: 用户ID

        Returns:
            是否成功
        """
        kb = await self.get_knowledge_base(kb_id, user_id)
        if not kb:
            return False

        # 删除向量库中的数据
        vector_store = get_vector_store()
        try:
            await vector_store.delete_documents(str(kb_id))
        except Exception as e:
            logger.warning(f"⚠️  删除向量库数据失败: {e}")

        await self.db.delete(kb)
        await self.db.commit()

        logger.info(f"✅ 知识库删除成功: {kb_id}")
        return True

    # ==================== 文档管理 ====================

    async def upload_document(
            self,
            user_id: int,
            file_obj: BinaryIO,
            filename: str,
            kb_id: Optional[int] = None,
            split_strategy: str = "",
            chunk_size: int = 1000,
            chunk_overlap: int = 200
    ) -> Document:
        """
        上传文档（完整流程）

        Args:
            user_id: 用户ID
            file_obj: 文件对象
            filename: 文件名
            kb_id: 知识库ID（可选）
            split_strategy: 分割策略
            chunk_size: 分块大小
            chunk_overlap: 分块重叠

        Returns:
            创建的文档记录
        """
        # 验证知识库权限
        if kb_id:
            kb = await self.get_knowledge_base(kb_id, user_id)
            if not kb:
                raise ValueError("知识库不存在或无权限")

        # 上传文件到OSS
        oss_storage = get_oss_storage()
        file_info = await oss_storage.upload_file(
            file_obj=file_obj,
            filename=filename,
            prefix=f"kb_{kb_id}" if kb_id else "documents"
        )

        # 创建文档记录
        file_type = Path(filename).suffix.lower().lstrip('.') or 'unknown'

        doc = Document(
            filename=Path(file_info['object_key']).name,
            original_filename=filename,
            oss_key=file_info['object_key'],
            file_url=file_info['url'],
            file_size=file_info['file_size'],
            file_type=file_type,
            etag=file_info.get('etag'),
            knowledge_base_id=kb_id,
            split_strategy=split_strategy,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            processing_status='pending'
        )

        # 处理last_modified时间戳
        if file_info.get('last_modified'):
            try:
                if isinstance(file_info['last_modified'], datetime):
                    doc.last_modified = file_info['last_modified']
                else:
                    doc.last_modified = datetime.fromtimestamp(file_info['last_modified'])
            except (ValueError, TypeError):
                doc.last_modified = None

        self.db.add(doc)
        await self.db.commit()
        await self.db.refresh(doc)

        logger.info(f"✅ 文档上传成功: {doc.filename}, doc_id: {doc.id}")

        # 异步处理文档（这里直接处理，生产环境可以用任务队列）
        await self._process_document(doc.id)

        return doc

    async def _process_document(self, doc_id: int) -> None:
        """
        后台处理文档（解析、分割、向量化）

        Args:
            doc_id: 文档ID
        """
        try:
            # 获取文档
            result = await self.db.execute(select(Document).where(Document.id == doc_id))
            doc = result.scalar_one_or_none()
            if not doc:
                logger.error(f"❌ 文档不存在: {doc_id}")
                return

            # 更新状态为处理中
            doc.processing_status = 'processing'
            await self.db.commit()

            logger.info(f"🔄 开始处理文档: {doc.filename}")

            # 1. 从OSS获取文件内容
            oss_storage = get_oss_storage()
            file_content = await oss_storage.get_file_content(doc.oss_key)

            # 2. 解析文档
            temp_path = None
            try:
                # 保存到临时文件
                temp_dir = Path("data/temp")
                temp_dir.mkdir(parents=True, exist_ok=True)
                temp_path = temp_dir / f"{doc.id}_{doc.filename}"

                with open(temp_path, 'wb') as f:
                    f.write(file_content)

                # 解析文档
                text_content = await DocumentParser.parse(temp_path)

            finally:
                # 清理临时文件
                if temp_path and temp_path.exists():
                    temp_path.unlink()

            # 3. 文本分割
            strategy = SplitStrategy(doc.split_strategy)
            splitter = TextSplitter(
                strategy=strategy,
                chunk_size=doc.chunk_size,
                chunk_overlap=doc.chunk_overlap
            )
            chunks = await splitter.split_text(text_content, filename=doc.filename)

            # 4. 向量化存储（如果有关联知识库）
            if doc.knowledge_base_id and chunks:
                vector_store = get_vector_store()

                # 准备元数据
                metadata_list = []
                for i, chunk in enumerate(chunks):
                    metadata_list.append({
                        'document_id': doc.id,
                        'document_name': doc.original_filename or doc.filename,
                        'chunk_index': i,
                        'file_type': doc.file_type
                    })

                await vector_store.add_documents(
                    knowledge_base_id=str(doc.knowledge_base_id),
                    chunks=chunks,
                    metadata=metadata_list
                )

            # 更新状态为完成
            doc.is_processed = True
            doc.processing_status = 'completed'
            doc.chunk_count = len(chunks)

            await self.db.commit()

            logger.info(f"✅ 文档处理完成: {doc.filename}, chunks: {len(chunks)}")

        except Exception as e:
            # 更新状态为失败
            try:
                result = await self.db.execute(select(Document).where(Document.id == doc_id))
                doc = result.scalar_one_or_none()
                if doc:
                    doc.processing_status = 'failed'
                    doc.processing_error = str(e)[:2000]
                    await self.db.commit()
            except Exception:
                pass

            logger.error(f"❌ 文档处理失败: {doc_id}, error: {e}", exc_info=True)

    async def get_document(
            self,
            doc_id: int,
            user_id: Optional[int] = None
    ) -> Optional[Document]:
        """
        获取文档详情

        Args:
            doc_id: 文档ID
            user_id: 用户ID（用于权限验证）

        Returns:
            文档，不存在返回None
        """
        query = select(Document)

        # 如果指定了用户ID，需要验证权限
        if user_id:
            query = query.join(
                KnowledgeBase,
                Document.knowledge_base_id == KnowledgeBase.id
            ).where(
                KnowledgeBase.user_id == user_id,
                Document.id == doc_id
            )
        else:
            query = query.where(Document.id == doc_id)

        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def list_documents(
            self,
            kb_id: Optional[int] = None,
            user_id: Optional[int] = None,
            skip: int = 0,
            limit: int = 100
    ) -> List[Document]:
        """
        列出文档

        Args:
            kb_id: 知识库ID（可选）
            user_id: 用户ID（可选，用于权限验证）
            skip: 跳过数量
            limit: 返回数量限制

        Returns:
            文档列表
        """
        query = select(Document)

        if kb_id:
            query = query.where(Document.knowledge_base_id == kb_id)

        # 验证用户权限
        if user_id:
            query = query.join(
                KnowledgeBase,
                Document.knowledge_base_id == KnowledgeBase.id
            ).where(
                KnowledgeBase.user_id == user_id
            )

        query = query.order_by(Document.created_at.desc()).offset(skip).limit(limit)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def delete_document(
            self,
            doc_id: int,
            user_id: int
    ) -> bool:
        """
        删除文档

        Args:
            doc_id: 文档ID
            user_id: 用户ID

        Returns:
            是否成功
        """
        doc = await self.get_document(doc_id, user_id)
        if not doc:
            return False

        # 从OSS删除文件
        oss_storage = get_oss_storage()
        try:
            await oss_storage.delete_file(doc.oss_key)
        except Exception as e:
            logger.warning(f"⚠️ 删除OSS文件失败: {e}")

        # 从向量库删除（如果有关联知识库）
        if doc.knowledge_base_id:
            vector_store = get_vector_store()
            try:
                # 这里需要改进：应该只删除这个文档的块
                # 目前的向量库实现可能不支持按元数据过滤删除
                # 暂时跳过，等后续改进
                pass
            except Exception as e:
                logger.warning(f"⚠️  删除向量库数据失败: {e}")

        await self.db.delete(doc)
        await self.db.commit()

        logger.info(f"✅ 文档删除成功: {doc.filename}")
        return True

    # ==================== 向量检索 ====================

    async def search_knowledge_base(
            self,
            kb_id: int,
            user_id: int,
            query: str,
            top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        检索知识库

        Args:
            kb_id: 知识库ID
            user_id: 用户ID
            query: 查询文本
            top_k: 返回结果数量

        Returns:
            检索结果列表
        """
        # 验证知识库权限
        kb = await self.get_knowledge_base(kb_id, user_id)
        if not kb:
            raise ValueError("知识库不存在或无权限")

        # 执行向量检索
        vector_store = get_vector_store()
        results = await vector_store.similarity_search(
            knowledge_base_id=str(kb_id),
            query=query,
            k=top_k
        )

        logger.info(f"🔍 知识库检索完成: {len(results)} 结果, kb_id: {kb_id}")
        return results

    async def reprocess_document(self, doc_id: int, user_id: int) -> bool:
        """
        重新处理文档

        Args:
            doc_id: 文档ID
            user_id: 用户ID

        Returns:
            是否成功
        """
        doc = await self.get_document(doc_id, user_id)
        if not doc:
            return False

        # 重置状态
        doc.is_processed = False
        doc.processing_status = 'pending'
        doc.processing_error = None
        await self.db.commit()

        # 重新处理
        await self._process_document(doc_id)
        return True
