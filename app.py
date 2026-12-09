import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from promo.config import ROOT
from promo.database import initialize
from promo.routes import auth, chat, pages, synopsis, works


@asynccontextmanager
async def lifespan(app):
    initialize()
    async with httpx.AsyncClient(timeout=float(os.getenv("AI_TIMEOUT", "25"))) as client:
        app.state.ai = client
        yield


# 서버 시작 시 DB와 AI 클라이언트를 준비하고 종료 시 연결을 닫는다.
app = FastAPI(title="작품 홍보 챗봇", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
for router in (auth.router, chat.router, works.router, synopsis.router, pages.router):
    app.include_router(router)
