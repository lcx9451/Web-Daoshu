"""知识库相关的Schema"""
from typing import Optional, List, Any, Dict
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class SplitStrategy(str, Enum):
    """文本分割策略"""
    FIXED_SIZE = "fixed_size"
    PARAGRAPH = "paragraph"
    SENTENCE = "sentence"
    SEMANTIC = "semantic"
    RECURSIVE = "recursive"


class KnowledgeBaseBase(BaseModel):
    """知识库基础模型"""
    name: str = Field(..., description="知识库名称", min_length=1, max_length=200)
    description: Optional[str] = Field(None, description="知识库描述")
    is_public: bool = Field(False, description="是否公开")


class KnowledgeBaseCreate(KnowledgeBaseBase):
    """创建知识库请求模型"""
    pass


class KnowledgeBaseUpdate(KnowledgeBaseBase):
    """更新知识库请求模型"""
    name: Optional[str] = Field(None, description="知识库名称")
    is_public: Optional[bool] = Field(None, description="是否公开")


class KnowledgeBaseResponse(BaseModel):
    """知识库响应模型"""
    id: int = Field(..., description="知识库ID")
    name: str = Field(..., description="知识库名称")
    description: Optional[str] = Field(None, description="知识库描述")
    is_public: bool = Field(..., description="是否公开")
    document_count: int = Field(..., description="文档数量")
    created_at: Optional[datetime] = Field(None, description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")

    model_config = {"from_attributes": True}


class DocumentUploadRequest(BaseModel):
    """文档上传请求模型"""
    knowledge_base_id: Optional[int] = Field(None, description="关联的知识库ID")
    split_strategy: SplitStrategy = Field(SplitStrategy.RECURSIVE, description="文本分割策略")
    chunk_size: int = Field(1000, description="分块大小", ge=100, le=5000)
    chunk_overlap: int = Field(200, description="分块重叠大小", ge=0, le=1000)


class DocumentUploadResponse(BaseModel):
    """文档上传响应模型"""
    document_id: int = Field(..., description="文档ID")
    file_name: str = Field(..., description="文件名")
    file_url: str = Field(..., description="文件URL")
    file_size: int = Field(..., description="文件大小(字节)")
    file_type: str = Field(..., description="文件类型")
    knowledge_base_id: Optional[int] = Field(None, description="关联的知识库ID")
    chunk_count: int = Field(..., description="分块数量")
    is_processed: bool = Field(..., description="是否处理完成")
    uploaded_at: datetime = Field(..., description="上传时间")


class DocumentInfo(BaseModel):
    """文档信息模型"""
    id: int = Field(..., description="文档ID")
    filename: str = Field(..., description="文件名")
    original_filename: Optional[str] = Field(None, description="原始文件名")
    file_url: str = Field(..., description="文件URL")
    file_size: int = Field(..., description="文件大小(字节)")
    file_type: str = Field(..., description="文件类型")
    chunk_count: int = Field(..., description="分块数量")
    is_processed: bool = Field(..., description="是否处理完成")
    processing_status: str = Field(..., description="处理状态")
    split_strategy: Optional[str] = Field(None, description="分割策略")
    created_at: Optional[datetime] = Field(None, description="上传时间")

    model_config = {"from_attributes": True}


class KnowledgeBaseDetailResponse(KnowledgeBaseResponse):
    """知识库详情响应模型"""
    documents: List[DocumentInfo] = Field(default_factory=list, description="文档列表")


class SearchResult(BaseModel):
    """搜索结果项"""
    content: str = Field(..., description="内容")
    document_name: Optional[str] = Field(None, description="文档名称")
    document_id: Optional[int] = Field(None, description="文档ID")
    chunk_index: Optional[int] = Field(None, description="分块索引")
    relevance_score: float = Field(..., description="相关性分数")
    metadata: Optional[Dict[str, Any]] = Field(None, description="元数据")


class SearchRequest(BaseModel):
    """搜索请求模型"""
    query: str = Field(..., description="查询内容", min_length=1)
    knowledge_base_id: int = Field(..., description="知识库ID")
    top_k: int = Field(5, description="返回结果数量", ge=1, le=20)
    document_ids: Optional[List[int]] = Field(None, description="限制在指定文档中搜索")


class SearchResponse(BaseModel):
    """搜索响应模型"""
    query: str = Field(..., description="查询内容")
    total_results: int = Field(..., description="总结果数")
    results: List[SearchResult] = Field(..., description="搜索结果列表")


class ChatRequest(BaseModel):
    """知识库问答请求模型"""
    query: str = Field(..., description="用户问题", min_length=1)
    knowledge_base_id: int = Field(..., description="知识库ID")
    document_ids: Optional[List[int]] = Field(None, description="限制在指定文档中")
    top_k: int = Field(5, description="参考文档数量", ge=1, le=20)
    temperature: float = Field(0.7, description="模型温度", ge=0.0, le=2.0)
