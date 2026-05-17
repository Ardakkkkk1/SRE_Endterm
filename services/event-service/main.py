import time

from fastapi import FastAPI, HTTPException, Request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel
from starlette.responses import Response


SERVICE_NAME = "event-service"
app = FastAPI(title=SERVICE_NAME)

REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests", ["service", "method", "endpoint", "status"])
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "HTTP request duration", ["service", "endpoint"])
AVAILABLE_TICKETS = Gauge("available_tickets", "Available tickets per event", ["event_id"])

events = {
    "evt-101": {"event_id": "evt-101", "title": "Jazz Night", "venue": "Central Hall", "price": 35.0, "available": 120},
    "evt-102": {"event_id": "evt-102", "title": "Tech Conference", "venue": "Expo Center", "price": 80.0, "available": 75},
    "evt-103": {"event_id": "evt-103", "title": "City Football Final", "venue": "Main Stadium", "price": 50.0, "available": 200},
}


class Reservation(BaseModel):
    quantity: int = 1


def sync_ticket_metrics():
    for event_id, event in events.items():
        AVAILABLE_TICKETS.labels(event_id).set(event["available"])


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
    sync_ticket_metrics()
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/events")
def list_events():
    return list(events.values())


@app.get("/events/{event_id}")
def get_event(event_id: str):
    if event_id not in events:
        raise HTTPException(status_code=404, detail="event not found")
    return events[event_id]


@app.post("/events/{event_id}/reserve")
def reserve_event(event_id: str, reservation: Reservation):
    if event_id not in events:
        raise HTTPException(status_code=404, detail="event not found")
    if reservation.quantity < 1:
        raise HTTPException(status_code=400, detail="quantity must be positive")
    event = events[event_id]
    if event["available"] < reservation.quantity:
        raise HTTPException(status_code=409, detail="not enough tickets")
    event["available"] -= reservation.quantity
    return {"event_id": event_id, "reserved": reservation.quantity, "remaining": event["available"]}

