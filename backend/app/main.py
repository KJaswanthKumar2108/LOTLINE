from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import configure_logging, get_settings
from app.database import Base, SessionLocal, check_db_health, engine
from app.routers import (
    actions,
    audit,
    auth,
    batches,
    dashboard,
    documents,
    graph,
    incidents,
    investigations,
    memory,
    suppliers,
)
from app.services.demo_seed import seed_demo_data
from app.services.hindsight_service import hindsight_service

logger = configure_logging()
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    diag = settings.startup_diagnostics()
    logger.info("Starting LOTLINE API (%s)", diag)
    if settings.APP_ENV == "production" and settings.JWT_SECRET == "lotline-dev-secret-change-in-production":
        raise RuntimeError("Refusing to start in production with insecure default JWT_SECRET.")
    if settings.APP_ENV == "production" and settings.effective_demo_mode and settings.DEMO_USER_PASSWORD == "LotlineDemo2026!":
        raise RuntimeError("Refusing to start demo mode in production with the default demo password.")
    try:
        Base.metadata.create_all(bind=engine)
        if settings.effective_demo_mode:
            with SessionLocal() as db:
                seed_res = seed_demo_data(db, reset=False)
                logger.info("Demo seed check: %s", seed_res)
    except Exception as exc:
        logger.error("Database initialization failed on startup: %s", type(exc).__name__)
    yield
    hindsight_service.close()


app = FastAPI(
    title="LOTLINE — Institutional Memory Intelligence Platform",
    description="Outcome-driven institutional memory and food-safety operational intelligence powered by Hindsight.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_: Request, exc: Exception):
    logger.exception("Unhandled server exception: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please check server logs."},
    )


@app.get("/api/health")
def health_check():
    db_ok = check_db_health()
    diag = settings.startup_diagnostics()
    return {
        "status": "ok" if db_ok else "degraded",
        "database": "connected" if db_ok else "unreachable",
        **diag,
    }


app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(documents.router)
app.include_router(suppliers.router)
app.include_router(batches.router)
app.include_router(incidents.router)
app.include_router(investigations.router)
app.include_router(actions.router)
app.include_router(memory.router)
app.include_router(graph.router)
app.include_router(audit.router)
