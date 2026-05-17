import os
import time
from uuid import uuid4

import psycopg
import requests
from fastapi import FastAPI, HTTPException, Request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel
from starlette.responses import Response


SERVICE_NAME = "booking-service"
app = FastAPI(title=SERVICE_NAME)

REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests", ["service", "method", "endpoint", "status"])
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "HTTP request duration", ["service", "endpoint"])
BOOKINGS_TOTAL = Counter("bookings_total", "Total booking attempts", ["status"])

EVENT_SERVICE_URL = os.getenv("EVENT_SERVICE_URL", "http://event-service:8000")
PAYMENT_SERVICE_URL = os.getenv("PAYMENT_SERVICE_URL", "http://payment-service:8000")
NOTIFICATION_SERVICE_URL = os.getenv("NOTIFICATION_SERVICE_URL", "http://notification-service:8000")


class BookingRequest(BaseModel):
    user_id: str = "u-1001"
    event_id: str
    quantity: int = 1


def database_url() -> str:
    host = os.getenv("POSTGRES_HOST", "postgres")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB", "tickets")
    user = os.getenv("POSTGRES_USER", "tickets")
    password = os.getenv("POSTGRES_PASSWORD", "tickets")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


def db_connection():
    return psycopg.connect(database_url(), connect_timeout=3)


def ensure_schema():
    with db_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                booking_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                event_id TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                amount NUMERIC NOT NULL,
                status TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT now()
            )
            """
        )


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
    try:
        ensure_schema()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"database not ready: {exc}") from exc
    return {"service": SERVICE_NAME, "status": "ready"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/bookings")
def create_booking(payload: BookingRequest):
    if payload.quantity < 1:
        raise HTTPException(status_code=400, detail="quantity must be positive")

    try:
        ensure_schema()
        event_response = requests.get(f"{EVENT_SERVICE_URL}/events/{payload.event_id}", timeout=3)
        event_response.raise_for_status()
        event = event_response.json()

        reserve_response = requests.post(
            f"{EVENT_SERVICE_URL}/events/{payload.event_id}/reserve",
            json={"quantity": payload.quantity},
            timeout=3,
        )
        reserve_response.raise_for_status()

        booking_id = f"bkg-{uuid4().hex[:10]}"
        amount = float(event["price"]) * payload.quantity

        payment_response = requests.post(
            f"{PAYMENT_SERVICE_URL}/payments",
            json={"booking_id": booking_id, "amount": amount, "currency": "USD"},
            timeout=3,
        )
        payment_response.raise_for_status()

        with db_connection() as conn:
            conn.execute(
                """
                INSERT INTO bookings (booking_id, user_id, event_id, quantity, amount, status)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (booking_id, payload.user_id, payload.event_id, payload.quantity, amount, "confirmed"),
            )

        requests.post(
            f"{NOTIFICATION_SERVICE_URL}/notifications",
            json={
                "user_id": payload.user_id,
                "booking_id": booking_id,
                "message": f"Booking {booking_id} confirmed for {event['title']}",
                "channel": "email",
            },
            timeout=3,
        )
        BOOKINGS_TOTAL.labels("confirmed").inc()
        return {
            "booking_id": booking_id,
            "status": "confirmed",
            "event": event["title"],
            "quantity": payload.quantity,
            "amount": amount,
        }
    except Exception as exc:
        BOOKINGS_TOTAL.labels("failed").inc()
        raise HTTPException(status_code=503, detail=f"booking failed: {exc}") from exc


@app.get("/bookings")
def list_bookings():
    try:
        ensure_schema()
        with db_connection() as conn:
            rows = conn.execute(
                "SELECT booking_id, user_id, event_id, quantity, amount, status, created_at FROM bookings ORDER BY created_at DESC"
            ).fetchall()
        return [
            {
                "booking_id": row[0],
                "user_id": row[1],
                "event_id": row[2],
                "quantity": row[3],
                "amount": float(row[4]),
                "status": row[5],
                "created_at": row[6].isoformat(),
            }
            for row in rows
        ]
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"database error: {exc}") from exc

