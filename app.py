import os
import secrets
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from promo.config import ROOT
from promo import database
from promo.operational_logging import LOG, persistent_logging
from promo.routes import auth, chat, pages, synopsis, works


@asynccontextmanager
async def lifespan(app):
    with persistent_logging(database.DB.parent / "logs" / "runtime.log"):
        LOG.info("service_starting")
        try:
            database.initialize()
            async with httpx.AsyncClient(timeout=float(os.getenv("AI_TIMEOUT", "25"))) as client:
                app.state.ai = client
                LOG.info("service_ready")
                yield
        except Exception:
            LOG.exception("service_lifespan_failure")
            raise
        LOG.info("service_stopped")


# 서버 시작 시 DB와 AI 클라이언트를 준비하고 종료 시 연결을 닫는다.
app = FastAPI(title="작품 홍보 챗봇", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
for router in (auth.router, chat.router, works.router, synopsis.router, pages.router):
    app.include_router(router)


@app.middleware("http")
async def api_response_headers(request: Request, call_next):
    is_chat = request.method == "POST" and request.url.path.rstrip("/") == "/api/chat"
    if is_chat:
        request.state.request_id = secrets.token_hex(8)
    response = await call_next(request)
    if is_chat:
        response.headers["X-Request-ID"] = request.state.request_id
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health", tags=["운영"])
async def health():
    return {"status": "ok"}
