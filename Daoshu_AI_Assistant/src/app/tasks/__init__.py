"""
异步任务模块
提供 Celery 任务支持
"""
from .email_task import celery_app, send_email_task

__all__ = [
    "celery_app",
    "send_email_task"
]
