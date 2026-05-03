"""
知识库API - 企业级实现
提供知识库管理、文档上传、向量检索、问答等功能
"""
import asyncio
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict, Any

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import get_current_user
from app.config import settings
from app.core.agent_modes.multimodal import knowledge_chat_tongyi
from app.core.components import DocumentParser, get_oss_storage, get_vector_store
from app.core.components.text_splitter import TextSplitter, SplitStrategy
from app.db import get_db
from app.models import User, KnowledgeBase, Document
from app.schemas import (
    KnowledgeBaseCreate, KnowledgeBaseUpdate, KnowledgeBaseResponse,
    KnowledgeBaseDetailResponse, DocumentInfo, DocumentUploadResponse, SearchRequest, SearchResponse, SearchResult,
    ChatRequest
)
from app.services import KnowledgeService
from app.utils import get_logger, success_response

logger = get_logger(__name__)
router = APIRouter(prefix="/knowledge", tags=["知识库管理"])


def get_knowledge_service(db: AsyncSession = Depends(get_db)) -> KnowledgeService:
    """获取知识库服务"""
    return KnowledgeService(db)


# ==================== 知识库管理 ====================

@router.get("/bases", response_model=Dict[str, Any], summary="获取知识库列表")
async def list_knowledge_bases(
        current_user: User = Depends(get_current_user),
        kb_service: KnowledgeService = Depends(get_knowledge_service),
        db: AsyncSession = Depends(get_db)
):
    """获取当前用户的知识库列表"""
    try:
        knowledge_bases = await kb_service.list_knowledge_bases(user_id=current_user.id)
        logger.info(f"查询到知识库数量: {len(knowledge_bases)}")

        kb_responses = []
        for kb in knowledge_bases:
            logger.info(f"处理知识库: id={kb.id}, name={kb.name}, created_at={kb.created_at}, updated_at={kb.updated_at}")
            doc_count_result = await db.execute(
                select(func.count(Document.id)).where(Document.knowledge_base_id == kb.id)
            )
            doc_count = doc_count_result.scalar() or 0
            logger.info(f"知识库 {kb.id} 文档数: {doc_count}")
            
            kb_response = KnowledgeBaseResponse(
                id=kb.id,
                name=kb.name,
                description=kb.description,
                is_public=kb.is_public,
                document_count=doc_count,
                created_at=kb.created_at,
                updated_at=kb.updated_at
            )
            kb_responses.append(kb_response)

        logger.info(f"✅ 获取知识库列表成功: {len(kb_responses)} 个")
        return success_response(
            message="获取知识库列表成功",
            data={
                "count": len(kb_responses),
                "knowledge_bases": kb_responses
            }
        )
    except Exception as e:
        import traceback
        logger.error(f"❌ 获取知识库列表失败: {e}", exc_info=True)
        logger.error(f"详细错误堆栈: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"获取知识库列表失败: {str(e)}")


@router.post("/bases", response_model=Dict[str, Any], summary="创建知识库")
async def create_knowledge_base(
        kb_data: KnowledgeBaseCreate,
        current_user: User = Depends(get_current_user),
        kb_service: KnowledgeService = Depends(get_knowledge_service)
):
    """创建新的知识库"""
    try:
        knowledge_base = await kb_service.create_knowledge_base(
            user_id=current_user.id,
            data=kb_data
        )

        # 构建响应
        kb_response = KnowledgeBaseResponse(
            id=knowledge_base.id,
            name=knowledge_base.name,
            description=knowledge_base.description,
            is_public=knowledge_base.is_public,
            document_count=0,
            created_at=knowledge_base.created_at,
            updated_at=knowledge_base.updated_at
        )

        logger.info(f"✅ 创建知识库成功: {knowledge_base.name}, ID: {knowledge_base.id}")
        return success_response(
            message="知识库创建成功",
            data=kb_response
        )
    except Exception as e:
        logger.error(f"❌ 创建知识库失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="创建知识库失败")


@router.get("/bases/{kb_id}", response_model=Dict[str, Any], summary="获取知识库详情")
async def get_knowledge_base(
        kb_id: int,
        current_user: User = Depends(get_current_user),
        kb_service: KnowledgeService = Depends(get_knowledge_service)
):
    """获取指定知识库的详情"""
    try:
        knowledge_base = await kb_service.get_knowledge_base(
            kb_id=kb_id,
            user_id=current_user.id
        )

        if not knowledge_base:
            raise HTTPException(status_code=404, detail="知识库不存在")

        # 转换文档信息
        documents = [
            DocumentInfo(
                id=doc.id,
                filename=doc.filename,
                file_url=doc.file_url,
                file_size=doc.file_size,
                file_type=doc.file_type,
                chunk_count=doc.chunk_count,
                is_processed=doc.is_processed,
                split_strategy=doc.split_strategy,
                created_at=doc.created_at
            )
            for doc in (knowledge_base.documents or [])
        ]

        # 构建响应
        kb_response = KnowledgeBaseDetailResponse(
            id=knowledge_base.id,
            name=knowledge_base.name,
            description=knowledge_base.description,
            is_public=knowledge_base.is_public,
            document_count=len(documents),
            created_at=knowledge_base.created_at,
            updated_at=knowledge_base.updated_at,
            documents=documents
        )

        logger.info(f"✅ 获取知识库详情成功: {knowledge_base.name}")
        return success_response(
            message="获取知识库详情成功",
            data=kb_response
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 获取知识库详情失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="获取知识库详情失败")


@router.put("/bases/{kb_id}", response_model=Dict[str, Any], summary="更新知识库")
async def update_knowledge_base(
        kb_id: int,
        kb_data: KnowledgeBaseUpdate,
        current_user: User = Depends(get_current_user),
        kb_service: KnowledgeService = Depends(get_knowledge_service),
        db: AsyncSession = Depends(get_db)
):
    """更新知识库信息"""
    try:
        knowledge_base = await kb_service.update_knowledge_base(
            kb_id=kb_id,
            user_id=current_user.id,
            data=kb_data
        )

        if not knowledge_base:
            raise HTTPException(status_code=404, detail="知识库不存在")

        doc_count_result = await db.execute(
            select(func.count(Document.id)).where(Document.knowledge_base_id == knowledge_base.id)
        )
        doc_count = doc_count_result.scalar() or 0

        # 构建响应
        kb_response = KnowledgeBaseResponse(
            id=knowledge_base.id,
            name=knowledge_base.name,
            description=knowledge_base.description,
            is_public=knowledge_base.is_public,
            document_count=doc_count,
            created_at=knowledge_base.created_at,
            updated_at=knowledge_base.updated_at
        )

        logger.info(f"✅ 更新知识库成功: {knowledge_base.name}")
        return success_response(
            message="知识库更新成功",
            data=kb_response
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 更新知识库失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="更新知识库失败")


@router.delete("/bases/{kb_id}", response_model=Dict[str, Any], summary="删除知识库")
async def delete_knowledge_base(
        kb_id: int,
        current_user: User = Depends(get_current_user),
        kb_service: KnowledgeService = Depends(get_knowledge_service)
):
    """删除知识库及其所有文档"""
    try:
        success = await kb_service.delete_knowledge_base(
            kb_id=kb_id,
            user_id=current_user.id
        )

        if not success:
            raise HTTPException(status_code=404, detail="知识库不存在")

        logger.info(f"✅ 删除知识库成功: {kb_id}")
        return success_response(message="知识库删除成功", data={"kb_id": kb_id})
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 删除知识库失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="删除知识库失败")


# ==================== 文档管理 ====================

@router.post("/documents/upload", response_model=Dict[str, Any], summary="上传文档")
async def upload_document(
        file: UploadFile = File(...),
        knowledge_base_id: Optional[int] = Form(None),
        split_strategy: str = Form("recursive"),
        chunk_size: int = Form(1000),
        chunk_overlap: int = Form(200),
        current_user: User = Depends(get_current_user),
        kb_service: KnowledgeService = Depends(get_knowledge_service)
):
    """
    上传文档到知识库（完整流程）
    
    步骤：
    1. 验证文件类型
    2. 上传文件到OSS
    3. 创建文档记录
    4. 解析文档内容
    5. 文本分割
    6. 向量化存储
    """
    try:
        # 1. 验证文件类型
        if not DocumentParser.is_supported(file.filename or ""):
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件类型，支持的类型: {list(DocumentParser.SUPPORTED_EXTENSIONS)}"
            )

        # 2. 读取文件内容
        file_content = await file.read()
        file_obj = io.BytesIO(file_content)

        # 3. 使用服务层上传并处理文档
        document = await kb_service.upload_document(
            user_id=current_user.id,
            file_obj=file_obj,
            filename=file.filename or "unknown_file",
            kb_id=knowledge_base_id,
            split_strategy=split_strategy,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )

        # 4. 构建响应
        response = DocumentUploadResponse(
            document_id=document.id,
            file_name=document.original_filename or document.filename,
            file_url=document.file_url,
            file_size=document.file_size,
            file_type=document.file_type,
            knowledge_base_id=document.knowledge_base_id,
            chunk_count=document.chunk_count,
            is_processed=document.is_processed,
            uploaded_at=document.created_at
        )

        logger.info(f"✅ 文档上传成功: {document.filename}")
        return success_response(message="文档上传成功", data=response)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 上传文档失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"上传文档失败: {str(e)}")


@router.post("/documents/preview-split", response_model=Dict[str, Any], summary="预览分割效果")
async def preview_split_strategy(
        file: UploadFile = File(...),
        chunk_size: int = Form(1000),
        chunk_overlap: int = Form(200),
        current_user: User = Depends(get_current_user)
):
    """
    预览文档在所有分割策略下的效果
    
    步骤：
    1. 读取并解析文件
    2. 用所有分割策略分割
    3. 返回所有策略的预览结果
    """
    try:
        # 1. 验证文件类型
        if not DocumentParser.is_supported(file.filename or ""):
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件类型，支持的类型: {list(DocumentParser.SUPPORTED_EXTENSIONS)}"
            )

        # 2. 读取文件内容
        file_content = await file.read()
        temp_path = None
        
        try:
            temp_dir = Path("data/temp")
            temp_dir.mkdir(parents=True, exist_ok=True)
            temp_path = temp_dir / f"preview_{Path(file.filename).name}"

            with open(temp_path, 'wb') as f:
                f.write(file_content)

            text = await DocumentParser.parse(temp_path)

        finally:
            if temp_path and temp_path.exists():
                temp_path.unlink()

        strategies = [
            SplitStrategy.RECURSIVE,
            SplitStrategy.FIXED_SIZE, 
            SplitStrategy.PARAGRAPH,
            SplitStrategy.SENTENCE,
            SplitStrategy.SEMANTIC
        ]
        
        results = {}
        for strategy in strategies:
            splitter = TextSplitter(
                strategy=strategy,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap
            )
            chunks = await splitter.split_text(text, filename=file.filename)
            
            # 准备预览（只返回前几个块）
            preview_chunks = []
            for i, chunk in enumerate(chunks[:5]):  # 预览前5个块
                preview_chunks.append({
                    "index": i,
                    "content": chunk[:500] + "..." if len(chunk) > 500 else chunk,
                    "length": len(chunk)
                })
            
            results[strategy.value] = {
                "strategy": strategy.value,
                "total_chunks": len(chunks),
                "chunks": preview_chunks,
                "avg_length": sum(len(c) for c in chunks) // len(chunks) if chunks else 0
            }
        
        logger.info(f"✅ 分割预览成功: {file.filename}")
        return success_response(
            message="分割预览成功", 
            data={
                "filename": file.filename,
                "total_text_length": len(text),
                "strategies": results
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 分割预览失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"分割预览失败: {str(e)}")


@router.get("/documents", response_model=Dict[str, Any], summary="获取文档列表")
async def list_documents(
        knowledge_base_id: Optional[int] = None,
        current_user: User = Depends(get_current_user),
        kb_service: KnowledgeService = Depends(get_knowledge_service)
):
    """获取文档列表"""
    try:
        documents = await kb_service.list_documents(
            kb_id=knowledge_base_id,
            user_id=current_user.id
        )

        document_infos = [
            DocumentInfo(
                id=doc.id,
                filename=doc.filename,
                original_filename=doc.original_filename,
                file_url=doc.file_url,
                file_size=doc.file_size,
                file_type=doc.file_type,
                chunk_count=doc.chunk_count,
                is_processed=doc.is_processed,
                processing_status=doc.processing_status,
                split_strategy=doc.split_strategy,
                created_at=doc.created_at
            )
            for doc in documents
        ]

        logger.info(f"✅ 获取文档列表成功: {len(document_infos)} 个")
        return success_response(
            message="获取文档列表成功",
            data={"count": len(document_infos), "documents": document_infos}
        )
    except Exception as e:
        logger.error(f"❌ 获取文档列表失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="获取文档列表失败")


@router.get("/documents/{doc_id}", response_model=Dict[str, Any], summary="获取文档详情")
async def get_document(
        doc_id: int,
        current_user: User = Depends(get_current_user),
        kb_service: KnowledgeService = Depends(get_knowledge_service)
):
    """获取文档详情"""
    try:
        document = await kb_service.get_document(
            doc_id=doc_id,
            user_id=current_user.id
        )

        if not document:
            raise HTTPException(status_code=404, detail="文档不存在")

        doc_info = DocumentInfo(
            id=document.id,
            filename=document.filename,
            file_url=document.file_url,
            file_size=document.file_size,
            file_type=document.file_type,
            chunk_count=document.chunk_count,
            is_processed=document.is_processed,
            split_strategy=document.split_strategy,
            created_at=document.created_at
        )

        oss = get_oss_storage()

        object_key = doc_info.filename
        content = await oss.get_file_content(object_key)

        temp_dir = Path("data/temp")
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_path = temp_dir / f"temp_{Path(object_key).name}"

        try:
            with open(temp_path, 'wb') as f:
                f.write(content)

            if not DocumentParser.is_supported(object_key):
                raise HTTPException(
                    status_code=400,
                    detail=f"不支持的文件类型: {Path(object_key).suffix}"
                )

            text = await DocumentParser.parse(temp_path)

        finally:
            if temp_path.exists():
                temp_path.unlink()

        logger.info(f"✅ 获取文档详情成功: {document.filename}")
        return success_response(
            message="获取文档详情成功",
            data={
                "document": doc_info,
                "content": text,
                "processing_status": document.processing_status,
                "processing_error": document.processing_error
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 获取文档详情失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="获取文档详情失败")


@router.delete("/documents/{doc_id}", response_model=Dict[str, Any], summary="删除文档")
async def delete_document(
        doc_id: int,
        current_user: User = Depends(get_current_user),
        kb_service: KnowledgeService = Depends(get_knowledge_service)
):
    """删除文档"""
    try:
        success = await kb_service.delete_document(
            doc_id=doc_id,
            user_id=current_user.id
        )

        if not success:
            raise HTTPException(status_code=404, detail="文档不存在")

        logger.info(f"✅ 删除文档成功: {doc_id}")
        return success_response(message="文档删除成功", data={"doc_id": doc_id})
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 删除文档失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="删除文档失败")


@router.post("/documents/{doc_id}/reprocess", response_model=Dict[str, Any], summary="重新处理文档")
async def reprocess_document(
        doc_id: int,
        current_user: User = Depends(get_current_user),
        kb_service: KnowledgeService = Depends(get_knowledge_service)
):
    """重新处理文档"""
    try:
        success = await kb_service.reprocess_document(
            doc_id=doc_id,
            user_id=current_user.id
        )

        if not success:
            raise HTTPException(status_code=404, detail="文档不存在")

        logger.info(f"✅ 重新处理文档成功: {doc_id}")
        return success_response(message="文档重新处理中", data={"doc_id": doc_id})
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 重新处理文档失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="重新处理文档失败")


# ==================== 搜索和问答 ====================

@router.post("/search", response_model=Dict[str, Any], summary="搜索知识库")
async def search_knowledge_base(
        search_request: SearchRequest,
        current_user: User = Depends(get_current_user),
        kb_service: KnowledgeService = Depends(get_knowledge_service)
):
    """搜索知识库中的内容"""
    try:
        raw_results = await kb_service.search_knowledge_base(
            kb_id=search_request.knowledge_base_id,
            user_id=current_user.id,
            query=search_request.query,
            top_k=search_request.top_k
        )

        # 格式化结果
        search_results = []
        for raw_result in raw_results:
            metadata = raw_result.get("metadata", {})
            search_result = SearchResult(
                content=raw_result.get("content", ""),
                document_name=metadata.get("document_name"),
                document_id=metadata.get("document_id"),
                chunk_index=metadata.get("chunk_index"),
                relevance_score=raw_result.get("score", 0.0),
                metadata=metadata
            )
            search_results.append(search_result)

        response = SearchResponse(
            query=search_request.query,
            total_results=len(search_results),
            results=search_results
        )

        logger.info(f"✅ 知识库搜索完成: {search_request.query}")
        return success_response(message="搜索成功", data=response)
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"❌ 搜索知识库失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="搜索失败")


@router.post("/chat", summary="知识库问答（流式）")
async def chat_with_knowledge_base(
        chat_request: ChatRequest,
        current_user: User = Depends(get_current_user)
):
    """
    基于知识库进行问答（流式输出）
    
    使用 knowledge_chat_tongyi 函数处理，支持流式响应
    """
    try:
        # 生成唯一的thread_id
        thread_id = f"kb_chat_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{current_user.id}"

        async def generate():
            try:
                async for data in knowledge_chat_tongyi(
                        model=settings.LLM_MODEL,
                        api_key=settings.QWEN_API_KEY,
                        thread_id=thread_id,
                        user_id=str(current_user.id),
                        question=chat_request.query,
                        knowledge_base_id=chat_request.knowledge_base_id,
                        document_ids=chat_request.document_ids,
                        top_k=chat_request.top_k,
                        temperature=chat_request.temperature
                ):
                    yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
                    await asyncio.sleep(0.01)
            except Exception as e:
                error_data = {"type": "error", "content": f"聊天失败: {str(e)}"}
                yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

        # 返回流式响应
        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 知识库问答失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"问答失败: {str(e)}")


# ==================== 调试端点 ====================

@router.get("/debug/vector-store/{kb_id}", response_model=Dict[str, Any], summary="调试向量库")
async def debug_vector_store(
        kb_id: int,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    """调试向量库，检查其中的数据"""
    try:
        from app.core.components.vector_store import get_vector_store

        vector_store = get_vector_store()

        result = await db.execute(
            select(KnowledgeBase).where(
                KnowledgeBase.id == kb_id,
                KnowledgeBase.user_id == current_user.id
            )
        )
        kb = result.scalar_one_or_none()

        if not kb:
            raise HTTPException(status_code=404, detail="知识库不存在")

        try:
            from langchain_chroma import Chroma
            from langchain_community.embeddings import DashScopeEmbeddings
            
            embeddings = DashScopeEmbeddings(
                model=settings.EMBEDDING_MODEL,
                dashscope_api_key=settings.EMBEDDING_API_KEY or settings.QWEN_API_KEY
            )
            
            # 创建向量存储实例
            collection_name = f"kb_{kb_id}"
            persist_dir = settings.CHROMA_PERSIST_DIR or "data/chroma"
            
            chroma_store = Chroma(
                collection_name=collection_name,
                embedding_function=embeddings,
                persist_directory=str(persist_dir)
            )
            
            # 获取集合信息
            collection = chroma_store._collection
            count = collection.count()
            
            # 获取所有文档
            all_data = collection.get()
            
            result_data = {
                "knowledge_base_id": kb_id,
                "collection_name": collection_name,
                "total_chunks": count,
                "documents": []
            }
            
            # 处理文档数据
            if all_data and all_data.get("metadatas"):
                doc_groups = {}
                for i, metadata in enumerate(all_data.get("metadatas", [])):
                    doc_id = metadata.get("document_id", "unknown")
                    if doc_id not in doc_groups:
                        doc_groups[doc_id] = {
                            "document_id": doc_id,
                            "document_name": metadata.get("document_name", "unknown"),
                            "chunks": 0,
                            "chunk_indices": []
                        }
                    doc_groups[doc_id]["chunks"] += 1
                    doc_groups[doc_id]["chunk_indices"].append(metadata.get("chunk_index", i))
                
                result_data["documents"] = list(doc_groups.values())
            
            # 获取一些示例内容
            if count > 0:
                sample_size = min(3, count)
                result_data["sample_chunks"] = []
                for i in range(sample_size):
                    if i < len(all_data.get("documents", [])):
                        result_data["sample_chunks"].append({
                            "index": i,
                            "content": all_data["documents"][i][:200] + "..." if len(all_data["documents"][i]) > 200 else all_data["documents"][i],
                            "metadata": all_data["metadatas"][i]
                        })
            
            logger.info(f"✅ 调试向量库完成: {kb_id}, 总块数: {count}")
            return success_response(message="调试成功", data=result_data)
            
        except Exception as e:
            logger.error(f"❌ 获取向量库信息失败: {e}", exc_info=True)
            return success_response(
                message="向量库为空或获取失败",
                data={
                    "knowledge_base_id": kb_id,
                    "total_chunks": 0,
                    "error": str(e)
                }
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 调试向量库失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="调试失败")
