import os
import time

import requests
from fastapi import FastAPI, HTTPException, Request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel
from starlette.responses import Response


SERVICE_NAME = "api-gateway"
app = FastAPI(title=SERVICE_NAME)

REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests", ["service", "method", "endpoint", "status"])
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "HTTP request duration", ["service", "endpoint"])

AUTH_URL = os.getenv("AUTH_SERVICE_URL", "http://auth-service:8000")
USER_URL = os.getenv("USER_SERVICE_URL", "http://user-service:8000")
EVENT_URL = os.getenv("EVENT_SERVICE_URL", "http://event-service:8000")
BOOKING_URL = os.getenv("BOOKING_SERVICE_URL", "http://booking-service:8000")
PAYMENT_URL = os.getenv("PAYMENT_SERVICE_URL", "http://payment-service:8000")
NOTIFICATION_URL = os.getenv("NOTIFICATION_SERVICE_URL", "http://notification-service:8000")


class Credentials(BaseModel):
    username: str = "demo"
    password: str = "demo123"


class BookingRequest(BaseModel):
    user_id: str = "u-1001"
    event_id: str
    quantity: int = 1


def call(method: str, url: str, **kwargs):
    try:
        response = requests.request(method, url, timeout=4, **kwargs)
        if response.status_code >= 400:
            raise HTTPException(status_code=response.status_code, detail=response.text)
        return response.json()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"upstream unavailable: {exc}") from exc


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


@app.post("/api/login")
def login(credentials: Credentials):
    return call("POST", f"{AUTH_URL}/login", json=credentials.model_dump())


@app.get("/api/users/{user_id}")
def get_user(user_id: str):
    return call("GET", f"{USER_URL}/users/{user_id}")


@app.get("/api/events")
def list_events():
    return call("GET", f"{EVENT_URL}/events")


@app.post("/api/bookings")
def create_booking(payload: BookingRequest):
    return call("POST", f"{BOOKING_URL}/bookings", json=payload.model_dump())


@app.get("/api/bookings")
def list_bookings():
    return call("GET", f"{BOOKING_URL}/bookings")


@app.get("/api/status")
def status():
    services = {
        "auth": AUTH_URL,
        "user": USER_URL,
        "event": EVENT_URL,
        "booking": BOOKING_URL,
        "payment": PAYMENT_URL,
        "notification": NOTIFICATION_URL,
    }
    result = {}
    for name, url in services.items():
        try:
            response = requests.get(f"{url}/health", timeout=2)
            result[name] = "healthy" if response.ok else "unhealthy"
        except Exception:
            result[name] = "unavailable"
    return result

