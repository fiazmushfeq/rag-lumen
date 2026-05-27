"""FastAPI application entry point.

Lifecycle
---------
startup  — acquire the asyncpg connection pool, apply schema.sql idempotently.
shutdown — drain and close the pool.

Middleware
----------
An HTTP middleware wraps every request to record Prometheus counters and
latency histograms, keyed by method + path.

Metrics
-------
GET /metrics is served by prometheus_client's ASGI sub-app, mounted at the
root level so it is excluded from the instrumentation middleware.
"""

from __future__ import annotations

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from prometheus_client import make_asgi_app

from app.api.routes import health, ingest, query
from app.db.client import close_pool, get_pool, init_schema
from app.metrics import REQUEST_COUNT, REQUEST_LATENCY


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool = await get_pool()
    await init_schema(pool)
    yield
    await close_pool()


app = FastAPI(title="rag-kb", version="0.1.0", lifespan=lifespan)

# Mount Prometheus metrics sub-app before middleware so /metrics is not instrumented
app.mount("/metrics", make_asgi_app())


@app.middleware("http")
async def prometheus_middleware(request: Request, call_next) -> Response:
    start = time.perf_counter()
    response: Response = await call_next(request)
    duration = time.perf_counter() - start

    path = request.url.path
    method = request.method
    REQUEST_COUNT.labels(method=method, path=path, status=str(response.status_code)).inc()
    REQUEST_LATENCY.labels(method=method, path=path).observe(duration)

    return response


app.include_router(health.router)
app.include_router(ingest.router)
app.include_router(query.router)
