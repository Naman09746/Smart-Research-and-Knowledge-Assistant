# app/main.py
"""
FastAPI entrypoint for the Multi-Agent AI Document Intelligence system.

Responsibilities:
- Create and configure FastAPI app
- Wire routers (upload, query, compare, auth)
- Configure logging, CORS, and observability hooks
- Initialize heavy resources on startup (DB, models)
- Graceful shutdown and cleanup
"""

import asyncio
import logging
from typing import Any, Dict

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.utils.logging_config import logger as app_logger
from app.models.db_models import create_db_tables, test_connection, _engine as db_engine
from app.routers import upload, query, compare, auth
from app.agents.orchestrator import Orchestrator

# Optional: Prometheus exporter (best-effort—no hard dependency)
try:
    from prometheus_client import start_http_server as _start_prometheus
    prometheus_available = True
except Exception:
    prometheus_available = False

# App metadata
app = FastAPI(
    title="Multi-Agent AI Document Intelligence",
    description="FastAPI service for document ingestion, semantic retrieval, and multi-agent RAG",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure logging
LOG = logging.getLogger("uvicorn.access")
LOG.setLevel(settings.LOG_LEVEL.upper() if hasattr(settings, "LOG_LEVEL") else "INFO")
app_logger.info("Starting application with env=%s", settings.APP_ENV)

# Basic CORS — tighten origins in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.APP_ENV != "production" else ["https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router, prefix="/auth")
app.include_router(upload.router, prefix="/upload")
app.include_router(query.router, prefix="/query")
app.include_router(compare.router, prefix="/compare")

# Instantiate orchestrator once (can be shared; agents loaded on startup)
orchestrator = Orchestrator()


# -------------------------
# Exception handlers
# -------------------------
@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    """Return a unified error response and log the exception."""
    app_logger.exception("Unhandled exception: %s", exc)
    # Avoid leaking sensitive info in production
    detail = str(exc) if settings.APP_ENV != "production" else "Internal server error"
    return JSONResponse(status_code=500, content={"error": detail})


# -------------------------
# Startup & Shutdown hooks
# -------------------------
@app.on_event("startup")
async def on_startup() -> None:
    """
    Startup sequence:
    - Optionally start Prometheus exporter
    - Validate DB connectivity and create dev tables (if configured)
    - Initialize heavy agents/models (load HF models)
    """
    app_logger.info("Application startup initiated.")

    # 1) Prometheus (optional)
    if prometheus_available:
        try:
            prom_port = int(getattr(settings, "PROMETHEUS_PORT", 8001))
            _start_prometheus(prom_port)
            app_logger.info("Prometheus metrics server started on port %d", prom_port)
        except Exception:
            app_logger.exception("Prometheus failed to start (continuing without prometheus).")

    # 2) Database connectivity check
    app_logger.info("Checking database connectivity...")
    try:
        ok = await test_connection()
        if not ok:
            app_logger.error("Database connectivity test failed.")
            # In production, you may want to raise to prevent startup.
        else:
            app_logger.info("Database OK.")
    except Exception:
        app_logger.exception("Database test raised exception (continuing).")

    # 3) Create DB tables in non-production for convenience (use Alembic in prod)
    if settings.APP_ENV in ("development", "dev", "local"):
        try:
            app_logger.info("Creating DB tables (development mode).")
            await create_db_tables()
        except Exception:
            app_logger.exception("Failed to create DB tables (continuing).")

    # 4) Initialize ML agents (load models)
    try:
        app_logger.info("Initializing orchestrator agents (loading models). This may take time.")
        # orchestrator.initialize_all should load heavy HF models asynchronously
        # If your initialize_all is synchronous, wrap in executor or call directly.
        if asyncio.iscoroutinefunction(orchestrator.initialize_all):
            await orchestrator.initialize_all()
        else:
            # sync fallback
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, orchestrator.initialize_all)
        app_logger.info("Orchestrator agents initialized successfully.")
    except Exception:
        app_logger.exception("Failed to initialize orchestrator agents. Agents may be unavailable.")


@app.on_event("shutdown")
async def on_shutdown() -> None:
    app_logger.info("Application shutdown initiated.")
    try:
        # Close DB engine connections gracefully
        await db_engine.dispose()
        app_logger.info("Database engine disposed.")
    except Exception:
        app_logger.exception("Error while disposing DB engine.")

    # If orchestrator/agents need explicit cleanup, call here (e.g., free GPU caches)
    try:
        if hasattr(orchestrator, "shutdown") and callable(getattr(orchestrator, "shutdown")):
            maybe_shutdown = orchestrator.shutdown
            if asyncio.iscoroutinefunction(maybe_shutdown):
                await maybe_shutdown()
            else:
                await asyncio.get_running_loop().run_in_executor(None, maybe_shutdown)
            app_logger.info("Orchestrator shutdown completed.")
    except Exception:
        app_logger.exception("Error during orchestrator shutdown.")


# -------------------------
# Lightweight health endpoints
# -------------------------
@app.get("/healthz", tags=["Health"])
async def healthz() -> Dict[str, Any]:
    """Basic liveness check; returns service and agent health metadata."""
    status: Dict[str, Any] = {"status": "ok", "env": settings.APP_ENV}
    try:
        # DB quick ping
        db_ok = await test_connection()
        status["db"] = "ok" if db_ok else "unhealthy"
    except Exception:
        status["db"] = "unknown"

    # Agent health (best-effort)
    try:
        agent_health = {}
        for name, agent in [
            ("reader", getattr(orchestrator, "reader", None)),
            ("analyzer", getattr(orchestrator, "analyzer", None)),
            ("summarizer", getattr(orchestrator, "summarizer", None)),
            ("reporter", getattr(orchestrator, "reporter", None)),
        ]:
            if agent is None or not hasattr(agent, "health_check"):
                agent_health[name] = {"present": bool(agent), "healthy": "unknown"}
            else:
                try:
                    agent_health[name] = await agent.health_check()
                except Exception:
                    agent_health[name] = {"present": True, "healthy": False}
        status["agents"] = agent_health
    except Exception:
        status["agents"] = {"error": "agent health check failed"}

    return status


@app.get("/readyz", tags=["Health"])
async def readyz() -> Dict[str, Any]:
    """
    Readiness check; indicates whether service is ready to serve traffic.
    In production tie this to warm models, DB migrations completed, and external services.
    """
    ready = True
    reasons = []

    # DB
    try:
        db_ok = await test_connection()
        if not db_ok:
            ready = False
            reasons.append("db-unavailable")
    except Exception:
        ready = False
        reasons.append("db-check-failed")

    # Agents readiness (ensure summarizer/analyzer loaded)
    try:
        for a in ("analyzer", "summarizer"):
            agent = getattr(orchestrator, a, None)
            if not agent or not getattr(agent, "_initialized", False):
                ready = False
                reasons.append(f"{a}-not-ready")
    except Exception:
        ready = False
        reasons.append("agent-readiness-check-failed")

    return {"ready": ready, "reasons": reasons}


# -------------------------
# Simple root / meta endpoint
# -------------------------
@app.get("/", tags=["Meta"])
async def root() -> Dict[str, Any]:
    return {
        "service": "multi-agent-ai",
        "version": "1.0.0",
        "env": settings.APP_ENV,
        "docs": "/docs",
    }
