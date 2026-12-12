"""Orders API: a small service to monitor, break on purpose, and investigate.

Exposes Prometheus metrics at /metrics. When CHAOS_ENABLED=true, /admin/fault lets the
chaos scripts inject latency, errors, or a simulated database outage.
"""

import logging
import os
import random
import sqlite3
import threading
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel, Field

from app.faults import FaultState

DB_PATH = os.getenv("DB_PATH", "orders.db")
CHAOS_ENABLED = os.getenv("CHAOS_ENABLED", "false").lower() == "true"
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("orders")

# --- Metrics (golden signals) -------------------------------------------------
REQUESTS = Counter(
    "orders_http_requests_total", "HTTP requests", ["method", "route", "status"]
)
LATENCY = Histogram(
    "orders_http_request_duration_seconds",
    "HTTP request latency",
    ["method", "route"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
IN_FLIGHT = Gauge("orders_http_requests_in_flight", "Requests being served")
DB_ERRORS = Counter("orders_db_errors_total", "Database errors")
ORDERS_CREATED = Counter("orders_created_total", "Orders created")
BUILD_INFO = Gauge("orders_build_info", "Build information", ["version"])
FAULT_ACTIVE = Gauge("orders_fault_active", "Injected fault currently active", ["kind"])

faults = FaultState()
_db_lock = threading.Lock()


def get_db() -> sqlite3.Connection:
    if faults.db_down:
        DB_ERRORS.inc()
        raise sqlite3.OperationalError("database unavailable (injected fault)")
    conn = sqlite3.connect(DB_PATH, timeout=2)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS orders ("
            " id INTEGER PRIMARY KEY AUTOINCREMENT,"
            " item TEXT NOT NULL,"
            " quantity INTEGER NOT NULL,"
            " created_at REAL NOT NULL)"
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    BUILD_INFO.labels(version=APP_VERSION).set(1)
    log.info("starting orders api version=%s chaos_enabled=%s", APP_VERSION, CHAOS_ENABLED)
    yield


app = FastAPI(title="Orders API", version=APP_VERSION, lifespan=lifespan)


@app.middleware("http")
async def observe(request: Request, call_next):
    route = request.scope.get("route")
    path = getattr(route, "path", request.url.path)
    if path == "/metrics":
        return await call_next(request)

    IN_FLIGHT.inc()
    start = time.perf_counter()
    status = 500
    try:
        if not path.startswith("/admin"):
            if faults.latency_ms:
                time.sleep(faults.latency_ms / 1000)
            if faults.error_rate and random.random() < faults.error_rate:
                raise HTTPException(status_code=500, detail="injected error")
        response = await call_next(request)
        status = response.status_code
        return response
    except HTTPException as exc:
        status = exc.status_code
        log.error("request failed path=%s status=%s detail=%s", path, status, exc.detail)
        return Response(content=f'{{"detail":"{exc.detail}"}}', status_code=status,
                        media_type="application/json")
    finally:
        # Route templates are resolved after routing, so re-read them here.
        route = request.scope.get("route")
        path = getattr(route, "path", path)
        elapsed = time.perf_counter() - start
        LATENCY.labels(request.method, path).observe(elapsed)
        REQUESTS.labels(request.method, path, str(status)).inc()
        IN_FLIGHT.dec()


class OrderIn(BaseModel):
    item: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=1, le=1000)


@app.get("/health")
def health():
    """Liveness plus a real dependency check, so 'up' means 'can serve orders'."""
    try:
        with get_db() as conn:
            conn.execute("SELECT 1")
    except sqlite3.Error as exc:
        log.error("health check failed: %s", exc)
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ok", "version": APP_VERSION}


@app.post("/orders", status_code=201)
def create_order(order: OrderIn):
    try:
        with _db_lock, get_db() as conn:
            cur = conn.execute(
                "INSERT INTO orders (item, quantity, created_at) VALUES (?, ?, ?)",
                (order.item, order.quantity, time.time()),
            )
            order_id = cur.lastrowid
    except sqlite3.Error as exc:
        log.error("create order failed: %s", exc)
        raise HTTPException(status_code=503, detail="database unavailable")
    ORDERS_CREATED.inc()
    return {"id": order_id, "item": order.item, "quantity": order.quantity}


@app.get("/orders")
def list_orders(limit: int = 20):
    limit = max(1, min(limit, 100))
    try:
        with get_db() as conn:
            rows = conn.execute(
                "SELECT id, item, quantity, created_at FROM orders ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
    except sqlite3.Error as exc:
        log.error("list orders failed: %s", exc)
        raise HTTPException(status_code=503, detail="database unavailable")
    return [dict(r) for r in rows]


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


# --- Fault injection (local labs only) ---------------------------------------
class FaultIn(BaseModel):
    latency_ms: int = Field(default=0, ge=0, le=10_000)
    error_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    db_down: bool = False


@app.get("/admin/fault")
def get_fault():
    _require_chaos()
    return faults.as_dict()


@app.post("/admin/fault")
def set_fault(fault: FaultIn):
    _require_chaos()
    faults.set(fault.latency_ms, fault.error_rate, fault.db_down)
    FAULT_ACTIVE.labels("latency").set(1 if fault.latency_ms else 0)
    FAULT_ACTIVE.labels("errors").set(1 if fault.error_rate else 0)
    FAULT_ACTIVE.labels("db").set(1 if fault.db_down else 0)
    log.warning("fault injected %s", faults.as_dict())
    return faults.as_dict()


def _require_chaos() -> None:
    if not CHAOS_ENABLED:
        raise HTTPException(status_code=404, detail="not found")
