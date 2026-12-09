import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from promo.config import ROOT
from promo.database import initialize
from promo.routes import auth, chat, history, synopsis, works


@asynccontextmanager
async def lifespan(app):
    initialize()
    async with httpx.AsyncClient(timeout=float(os.getenv("AI_TIMEOUT", "25"))) as client:
        app.state.ai = client
        yield


# 서버 시작 시 DB와 AI 클라이언트를 준비하고 종료 시 연결을 닫는다.
app = FastAPI(title="작품 홍보 챗봇", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
for router in (auth.router, chat.router, history.router, synopsis.router, works.router):
    app.include_router(router)
# 인증, 채팅, 기록 조회 라우터를 같은 애플리케이션에 연결한다.


@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")


# 브라우저에서 기본 주소를 열면 챗봇 화면을 반환한다.
