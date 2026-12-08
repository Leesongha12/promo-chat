import hashlib
import logging
import os
import secrets
import sqlite3
import time
from contextlib import asynccontextmanager, closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
DB = ROOT / os.getenv("DB_PATH", "data/promo.sqlite3")
LOG = logging.getLogger("uvicorn.error")
CHANNELS = {
    "shorts": "30초 분량. 첫 3초 훅, 시간대별 화면·자막·내레이션, 마지막 행동 유도 문구",
    "instagram": "첫 줄 훅, 줄바꿈을 살린 캡션, 행동 유도 문구, 관련 해시태그 3~5개",
    "x": "짧은 게시물 한 개. 핵심 훅과 행동 유도 문구 포함, 한국어 기준 120자 이내 목표",
}
SYSTEM = (
    "웹소설과 웹툰 작가를 위한 한국어 홍보 문안 편집자입니다. "
    "제공된 작품 설정과 수정 요청을 반영하세요. 결말과 반전은 공개 허락이 있을 때만 쓰세요. "
    "공개일, 링크, 수상, 작품 설정은 지어내지 마세요. 정보가 부족하면 질문하세요."
)


def connect():
    db = sqlite3.connect(DB, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


@asynccontextmanager
async def lifespan(app):
    DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as db, db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
                salt TEXT NOT NULL, password_hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                expires_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                created_at TEXT NOT NULL, channel TEXT NOT NULL,
                question TEXT NOT NULL, answer TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS chats_user ON chats(user_id, id);
        """)
    async with httpx.AsyncClient(timeout=float(os.getenv("AI_TIMEOUT", "25"))) as client:
        app.state.ai = client
        yield


app = FastAPI(title="작품 홍보 챗봇", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_-]+$")
    password: str = Field(min_length=8, max_length=128)


class ChatInput(BaseModel):
    channel: Literal["shorts", "instagram", "x"]
    question: str = Field(min_length=1, max_length=3000)

    @field_validator("question", mode="before")
    @classmethod
    def strip_question(cls, value):
        return value.strip() if isinstance(value, str) else value


def password_hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def user_for(request):
    token = request.cookies.get("session", "")
    with closing(connect()) as db:
        row = db.execute(
            "SELECT users.id, username FROM sessions JOIN users ON users.id = sessions.user_id "
            "WHERE token_hash = ? AND expires_at > ?", (token_hash(token), int(time.time())),
        ).fetchone()
    if row is None:
        raise HTTPException(401, "로그인해 주세요.")
    return row


@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/me")
def me(request: Request):
    return {"username": user_for(request)["username"], "mode": os.getenv("AI_MODE", "demo")}


@app.post("/api/register", status_code=201)
def register(body: Credentials):
    salt = secrets.token_hex(16)
    try:
        with closing(connect()) as db, db:
            db.execute("INSERT INTO users(username, salt, password_hash) VALUES (?, ?, ?)",
                       (body.username, salt, password_hash(body.password, salt)))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "이미 사용 중인 아이디입니다.")
    return {"ok": True}


@app.post("/api/login")
def login(body: Credentials, response: Response):
    with closing(connect()) as db, db:
        row = db.execute("SELECT * FROM users WHERE username = ?", (body.username,)).fetchone()
        candidate = password_hash(body.password, row["salt"] if row else "00" * 16)
        if row is None or not secrets.compare_digest(candidate, row["password_hash"]):
            raise HTTPException(401, "아이디 또는 비밀번호를 확인해 주세요.")
        token = secrets.token_urlsafe(32)
        now = int(time.time())
        lifetime = 86400
        db.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
        db.execute("INSERT INTO sessions VALUES (?, ?, ?)", (token_hash(token), row["id"], now + lifetime))
    response.set_cookie("session", token, max_age=lifetime, httponly=True,
                        secure=os.getenv("COOKIE_SECURE", "false").lower() == "true", samesite="strict")
    return {"ok": True}


@app.post("/api/logout")
def logout(request: Request, response: Response):
    with closing(connect()) as db, db:
        db.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash(request.cookies.get("session", "")),))
    response.delete_cookie("session")
    return {"ok": True}


def history(user_id, limit):
    with closing(connect()) as db:
        rows = db.execute(
            "SELECT id, created_at, channel, question, answer FROM chats WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return [dict(row) for row in reversed(rows)]


@app.get("/api/me/chats")
def chats(request: Request):
    return history(user_for(request)["id"], 50)


async def generate(client, body, previous):
    mode = os.getenv("AI_MODE", "demo")
    if mode == "demo":
        first = previous[0]["question"] if previous else body.question
        return f"[데모 · 생성 형식 미리보기]\n{CHANNELS[body.channel]}\n\n이전 입력: {first[:180]}\n현재 요청: {body.question[:180]}"
    key = os.getenv("AI_API_KEY")
    if mode != "openai" or not key:
        raise ValueError("AI configuration")
    messages = [{"role": "system", "content": SYSTEM}]
    for turn in previous:
        messages.extend([
            {"role": "user", "content": f'{turn["channel"]}\n{turn["question"]}'},
            {"role": "assistant", "content": turn["answer"]},
        ])
    messages.append({"role": "user", "content": f"형식: {CHANNELS[body.channel]}\n요청: {body.question}"})
    result = await client.post(
        os.getenv("AI_CHAT_URL", "https://api.openai.com/v1/chat/completions").strip(),
        headers={"Authorization": f"Bearer {key}"},
        json={"model": os.getenv("AI_MODEL", "gpt-5.4-mini"), "messages": messages},
    )
    result.raise_for_status()
    answer = result.json()["choices"][0]["message"]["content"]
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Empty AI response")
    return answer


@app.post("/api/chat")
async def chat(body: ChatInput, request: Request):
    user_id = user_for(request)["id"]
    rid = secrets.token_hex(8)
    LOG.info("request_received request_id=%s user_id=%s", rid, user_id)
    try:
        previous = history(user_id, 3)
    except sqlite3.Error:
        LOG.error("db_read_error request_id=%s", rid)
        raise HTTPException(503, "대화 기록을 불러오지 못했습니다.")
    LOG.info("ai_call_start request_id=%s mode=%s", rid, os.getenv("AI_MODE", "demo"))
    started = time.monotonic()
    try:
        answer = await generate(request.app.state.ai, body, previous)
    except httpx.TimeoutException:
        LOG.warning("ai_call_failure request_id=%s code=AI_TIMEOUT", rid)
        raise HTTPException(504, "응답이 지연되고 있습니다. 다시 시도해 주세요. (AI_TIMEOUT)")
    except httpx.HTTPStatusError as exc:
        LOG.warning("ai_call_failure request_id=%s cause=HTTPStatusError upstream_status=%s",
                    rid, exc.response.status_code)
        raise HTTPException(502, "초안을 생성하지 못했습니다. 다시 시도해 주세요. (AI_ERROR)") from exc
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
        LOG.warning("ai_call_failure request_id=%s cause=%s", rid, type(exc).__name__)
        raise HTTPException(502, "초안을 생성하지 못했습니다. 다시 시도해 주세요. (AI_ERROR)")
    LOG.info("ai_call_success request_id=%s latency_ms=%d", rid, (time.monotonic() - started) * 1000)
    created = datetime.now(timezone.utc).isoformat()
    try:
        with closing(connect()) as db, db:
            row = db.execute(
                "INSERT INTO chats(user_id, created_at, channel, question, answer) VALUES (?, ?, ?, ?, ?)",
                (user_id, created, body.channel, body.question, answer),
            )
            chat_id = row.lastrowid
    except sqlite3.Error:
        LOG.error("db_save_failure request_id=%s", rid)
        raise HTTPException(503, "대화를 저장하지 못했습니다. 다시 시도해 주세요. (DB_ERROR)")
    LOG.info("db_save_success request_id=%s chat_id=%s", rid, chat_id)
    return {"id": chat_id, "created_at": created, "channel": body.channel, "question": body.question, "answer": answer}
