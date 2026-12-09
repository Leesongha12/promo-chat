import os
import sqlite3
import time
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from .. import database
from ..ai import generate
from ..authentication import CurrentUser
from ..operational_logging import LOG
from ..schemas import ChatInput

router = APIRouter(tags=["채팅"])


async def generate_with_logging(client, body, previous, rid):
    LOG.info("ai_call_start request_id=%s mode=%s", rid, os.getenv("AI_MODE", "demo"))
    started = time.monotonic()
    try:
        answer = await generate(client, body, previous)
    except httpx.TimeoutException:
        LOG.warning("ai_call_failure request_id=%s code=AI_TIMEOUT", rid)
        raise HTTPException(504, "응답이 지연되고 있습니다. 다시 시도해 주세요. (AI_TIMEOUT)")
    except httpx.HTTPStatusError as exc:
        LOG.warning("ai_call_failure request_id=%s cause=HTTPStatusError upstream_status=%s",
                    rid, exc.response.status_code)
        if exc.response.status_code == 401:
            raise HTTPException(502, "AI API 키 인증에 실패했습니다. 서버의 키 설정을 확인해 주세요. (AI_AUTH_ERROR)") from exc
        if exc.response.status_code == 429:
            raise HTTPException(429, "AI 서비스의 호출 한도에 도달했습니다. 잠시 후 다시 시도해 주세요. (AI_RATE_LIMIT)") from exc
        raise HTTPException(502, "초안을 생성하지 못했습니다. 다시 시도해 주세요. (AI_ERROR)") from exc
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
        LOG.warning("ai_call_failure request_id=%s cause=%s", rid, type(exc).__name__)
        raise HTTPException(502, "초안을 생성하지 못했습니다. 다시 시도해 주세요. (AI_ERROR)")
    LOG.info("ai_call_success request_id=%s latency_ms=%d", rid, (time.monotonic() - started) * 1000)
    return answer


# AI 실패와 타임아웃을 구분해 응답하고 요청 ID를 로그에 남긴다.

@router.post("/api/chat")
async def chat(body: ChatInput, request: Request, user: CurrentUser):
    user_id = user["id"]
    rid = request.state.request_id
    LOG.info("request_received request_id=%s user_id=%s", rid, user_id)
    try:
        previous = []
        if body.channel != "report":
            previous = await run_in_threadpool(database.history, user_id, 3, drafts_only=True)
    except sqlite3.Error:
        LOG.error("db_read_error request_id=%s", rid)
        raise HTTPException(503, "대화 기록을 불러오지 못했습니다.")
    answer = await generate_with_logging(request.app.state.ai, body, previous, rid)
    created = datetime.now(timezone.utc).isoformat()
    try:
        chat_id = await run_in_threadpool(
            database.save_chat, user_id, created, body.channel, body.question, answer
        )
    except sqlite3.Error:
        LOG.error("db_save_failure request_id=%s", rid)
        raise HTTPException(503, "대화를 저장하지 못했습니다. 다시 시도해 주세요. (DB_ERROR)")
    LOG.info("db_save_success request_id=%s chat_id=%s", rid, chat_id)
    return {"id": chat_id, "created_at": created, "channel": body.channel, "question": body.question, "answer": answer}


# 로그인 확인부터 기록 저장과 화면 응답까지 순서대로 연결한다.


@router.get("/api/me/chats")
def chats(user: CurrentUser):
    return database.history(user["id"], 50)
