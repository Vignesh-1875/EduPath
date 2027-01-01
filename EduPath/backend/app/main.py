import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database.mongodb import close_db, connect_db, database_mode
from app.routes import assessment, auth, chat, profile, progress, roadmap, skills

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await close_db()


app = FastAPI(
    title="EduPath AI API",
    description="Personalized learning, skill-gap analysis, and adaptive roadmap API.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.frontend_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

for router in (auth.router, profile.router, roadmap.router, skills.router,
               assessment.router, progress.router, chat.router):
    app.include_router(router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled backend error for %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/")
async def root():
    return {"name": "EduPath AI API", "version": "1.0.0", "docs": "/docs"}


@app.get("/health")
async def health():
    mode = database_mode()
    return {"status": "ok" if mode != "disconnected" else "degraded", "database": mode}
