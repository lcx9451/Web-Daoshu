"""
通用 Schema 模块
=============

定义通用的 API 响应格式、分页参数等
"""

from datetime import datetime
from typing import Any, Dict, Generic, List, Optional, TypeVar
from pydantic import BaseModel, Field, ConfigDict


# 定义泛型类型
T = TypeVar("T")


class Response(BaseModel, Generic[T]):
    """
    通用 API 响应格式

    所有 API 响应都应该使用此格式
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "code": 200,
                "message": "操作成功",
                "data": None,
                "request_id": "abc123"
            }
        }
    )

    code: int = Field(
        default=200,
        description="响应状态码，200 表示成功"
    )
    message: str = Field(
        default="操作成功",
        description="响应消息"
    )
    data: Optional[T] = Field(
        default=None,
        description="响应数据"
    )
    request_id: Optional[str] = Field(
        default=None,
        description="请求 ID，用于追踪"
    )

    @classmethod
    def success(
        cls,
        data: Optional[T] = None,
        message: str = "操作成功",
        code: int = 200,
        request_id: Optional[str] = None
    ) -> "Response[T]":
        """
        创建成功响应

        Args:
            data: 响应数据
            message: 响应消息
            code: 状态码
            request_id: 请求 ID

        Returns:
            Response 实例
        """
        return cls(
            code=code,
            message=message,
            data=data,
            request_id=request_id
        )

    @classmethod
    def error(
        cls,
        message: str = "操作失败",
        code: int = 400,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        request_id: Optional[str] = None
    ) -> "Response[T]":
        """
        创建错误响应

        Args:
            message: 错误消息
            code: 状态码
            error_code: 错误代码
            details: 错误详情
            request_id: 请求 ID

        Returns:
            Response 实例
        """
        error_data = {
            "error_code": error_code or "UNKNOWN_ERROR",
            "details": details
        }
        return cls(
            code=code,
            message=message,
            data=error_data,
            request_id=request_id
        )


class PageResponse(BaseModel, Generic[T]):
    """
    分页响应格式

    用于返回分页数据
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total": 0,
                "page": 1,
                "page_size": 20,
                "total_pages": 0
            }
        }
    )

    items: List[T] = Field(
        description="分页数据列表"
    )
    total: int = Field(
        description="总记录数"
    )
    page: int = Field(
        ge=1,
        description="当前页码"
    )
    page_size: int = Field(
        ge=1,
        le=1000,
        description="每页记录数"
    )
    total_pages: int = Field(
        ge=0,
        description="总页数"
    )

    @classmethod
    def create(
        cls,
        items: List[T],
        total: int,
        page: int,
        page_size: int
    ) -> "PageResponse[T]":
        """
        创建分页响应

        Args:
            items: 数据列表
            total: 总记录数
            page: 当前页码
            page_size: 每页记录数

        Returns:
            PageResponse 实例
        """
        total_pages = (total + page_size - 1) // page_size
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )


class PaginationParams(BaseModel):
    """
    分页请求参数

    用于接收分页查询参数
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "page": 1,
                "page_size": 20
            }
        }
    )

    page: int = Field(
        default=1,
        ge=1,
        description="页码，从 1 开始"
    )
    page_size: int = Field(
        default=20,
        ge=1,
        le=1000,
        description="每页记录数，最大 1000"
    )

    @property
    def skip(self) -> int:
        """
        计算要跳过的记录数

        Returns:
            跳过的记录数
        """
        return (self.page - 1) * self.page_size


class SortParams(BaseModel):
    """
    排序参数

    用于接收排序参数
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "sort_by": "created_at",
                "sort_order": "desc"
            }
        }
    )

    sort_by: Optional[str] = Field(
        default=None,
        description="排序字段"
    )
    sort_order: Optional[str] = Field(
        default=None,
        pattern="^(asc|desc)$",
        description="排序方向，asc 或 desc"
    )


class HealthResponse(BaseModel):
    """
    健康检查响应

    用于健康检查接口
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "timestamp": "2024-01-01T00:00:00Z"
            }
        }
    )

    status: str = Field(
        description="服务状态"
    )
    version: str = Field(
        description="服务版本"
    )
    timestamp: datetime = Field(
        description="当前时间"
    )
