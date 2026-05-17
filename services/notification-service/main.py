import time
from uuid import uuid4

from fastapi import FastAPI, Request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel
from starlette.responses import Response


SERVICE_NAME = "notification-service"
app = FastAPI(title=SERVICE_NAME)

REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests", ["service", "method", "endpoint", "status"])
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "HTTP request duration", ["service", "endpoint"])
NOTIFICATIONS_TOTAL = Counter("notifications_total", "Total notifications", ["channel"])


class NotificationRequest(BaseModel):
    user_id: str
    booking_id: str
    message: str
    channel: str = "email"


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    REQUEST_COUNT.labels(SERVICE_NAME, request.method, request.url.path, response.status_code).inc()
    REQUEST_LATENCY.labels(SERVICE_NAME, request.url.path).observe(time.perf_counter() - start)
    return response


@app.get("/health")
def health():
    return {"service": SERVICE_NAME, "status": "healthy"}


@app.get("/ready")
def ready():
    return {"service": SERVICE_NAME, "status": "ready"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/notifications")
def notify(payload: NotificationRequest):
    NOTIFICATIONS_TOTAL.labels(payload.channel).inc()
    return {
        "notification_id": f"ntf-{uuid4().hex[:10]}",
        "booking_id": payload.booking_id,
        "channel": payload.channel,
        "status": "sent",
    }

