import time
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel
from starlette.responses import Response


SERVICE_NAME = "auth-service"
app = FastAPI(title=SERVICE_NAME)

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["service", "method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration",
    ["service", "endpoint"],
)

users: dict[str, dict[str, str]] = {
    "demo": {"password": "demo123", "user_id": "u-1001"}
}
tokens: dict[str, str] = {}


class Credentials(BaseModel):
    username: str
    password: str


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    route = request.url.path
    REQUEST_COUNT.labels(SERVICE_NAME, request.method, route, response.status_code).inc()
    REQUEST_LATENCY.labels(SERVICE_NAME, route).observe(time.perf_counter() - start)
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


@app.post("/register")
def register(credentials: Credentials):
    if credentials.username in users:
        raise HTTPException(status_code=409, detail="user already exists")
    user_id = f"u-{uuid4().hex[:8]}"
    users[credentials.username] = {
        "password": credentials.password,
        "user_id": user_id,
    }
    return {"user_id": user_id, "username": credentials.username}


@app.post("/login")
def login(credentials: Credentials):
    user = users.get(credentials.username)
    if not user or user["password"] != credentials.password:
        raise HTTPException(status_code=401, detail="invalid credentials")
    token = f"token-{uuid4().hex}"
    tokens[token] = user["user_id"]
    return {"token": token, "user_id": user["user_id"]}


@app.get("/verify/{token}")
def verify(token: str):
    user_id = tokens.get(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="invalid token")
    return {"valid": True, "user_id": user_id}

