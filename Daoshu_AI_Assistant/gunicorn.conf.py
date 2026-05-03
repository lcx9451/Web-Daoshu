import multiprocessing
import os

bind = os.getenv("GUNICORN_BIND", "0.0.0.0:8000")

workers = int(os.getenv("GUNICORN_WORKERS", multiprocessing.cpu_count() * 2 + 1))

worker_class = "uvicorn.workers.UvicornWorker"

worker_connections = 1000

max_requests = 1000
max_requests_jitter = 50

timeout = int(os.getenv("GUNICORN_TIMEOUT", "120"))
graceful_timeout = 30
keepalive = 5

limit_request_line = 4094
limit_request_fields = 100
limit_request_field_size = 8190

accesslog = "-"
errorlog = "-"
loglevel = os.getenv("GUNICORN_LOG_LEVEL", "info")

proc_name = "daoshu_ai"

pidfile = "/tmp/daoshu_ai.pid"

preload_app = True

def on_starting(server):
    server.log.info("Daoshu AI Assistant starting...")

def when_ready(server):
    server.log.info("Daoshu AI Assistant is ready.")

def on_exit(server):
    server.log.info("Daoshu AI Assistant shutting down...")
