from celery import Celery

from app.config import settings
from app.utils import get_logger

logger = get_logger(__name__)

celery_app = Celery(
    "tasks",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)


@celery_app.task
def send_email_task(to_email: str, subject: str, body: str):
    logger.info("Sending email", to=to_email, subject=subject)
    return {"status": "sent", "to": to_email}
