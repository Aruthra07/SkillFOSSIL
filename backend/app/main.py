from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import DATA_DIR, settings
from app.core.database import Base, SessionLocal, engine
from app.routers import (
    admin,
    atlas,
    auth,
    collections,
    culture_graph,
    discovery,
    dispatch,
    echo_archive,
    gi,
    heritage_ar,
    memory_bridge,
    skill_fossil,
    travel,
    voyage,
)
from app.seed.seed_data import seed_archive

logger = logging.getLogger("skillfossil.startup")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            seed_archive(db)
        finally:
            db.close()
    except Exception:
        logger.exception("Database initialization warning during lifespan (DATA_DIR=%s)", DATA_DIR)
        raise
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Unified Cultural Heritage, Oral History, Personal Memory, Traditional Skill & Monument Preservation API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(self), microphone=(self), camera=(self)"
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal archive error occurred.", "type": type(exc).__name__},
    )


API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(discovery.router, prefix=API_PREFIX)
app.include_router(culture_graph.router, prefix=API_PREFIX)
app.include_router(echo_archive.router, prefix=API_PREFIX)
app.include_router(memory_bridge.router, prefix=API_PREFIX)
app.include_router(skill_fossil.router, prefix=API_PREFIX)
app.include_router(heritage_ar.router, prefix=API_PREFIX)
app.include_router(collections.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)
app.include_router(atlas.router, prefix=API_PREFIX)
app.include_router(gi.router, prefix=API_PREFIX)
app.include_router(travel.router, prefix=API_PREFIX)
app.include_router(dispatch.router, prefix=API_PREFIX)
app.include_router(voyage.router, prefix=API_PREFIX)


@app.get("/")
def root():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "api_prefix": API_PREFIX,
        "health": "/health",
        "docs": "/docs",
    }


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


@app.get("/health")
def health():
    return {"status": "ok", "service": settings.APP_NAME}
