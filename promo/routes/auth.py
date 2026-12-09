import os
import secrets
import sqlite3
import time

from fastapi import APIRouter, HTTPException, Request, Response

from .. import database
from ..authentication import password_hash, token_hash, user_for
from ..schemas import Credentials

router = APIRouter(tags=["인증"])
SESSION_LIFETIME = 86400


@router.get("/api/me")
def me(request: Request):
    return {"username": user_for(request)["username"], "mode": os.getenv("AI_MODE", "demo")}
# 화면에 로그인 계정과 현재 AI 모드를 알려준다.


@router.post("/api/register", status_code=201)
def register(body: Credentials):
    salt = secrets.token_hex(16)
    try:
        database.create_user(body.username, salt, password_hash(body.password, salt))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "이미 사용 중인 아이디입니다.")
    return {"ok": True}
# 회원가입을 처리하고 이미 있는 아이디에는 409를 반환한다.


@router.post("/api/login")
def login(body: Credentials, response: Response):
    user = database.find_user(body.username)
    candidate = password_hash(body.password, user["salt"] if user else "00" * 16)
    if user is None or not secrets.compare_digest(candidate, user["password_hash"]):
        raise HTTPException(401, "아이디 또는 비밀번호를 확인해 주세요.")

    token = secrets.token_urlsafe(32)
    database.create_session(token_hash(token), user["id"], int(time.time()), SESSION_LIFETIME)
    response.set_cookie(
        "session",
        token,
        max_age=SESSION_LIFETIME,
        httponly=True,
        secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        samesite="strict",
    )
    return {"ok": True}
# 비밀번호 검증 후 세션을 만들고 로그인 쿠키를 발급한다.


@router.post("/api/logout")
def logout(request: Request, response: Response):
    database.delete_session(token_hash(request.cookies.get("session", "")))
    response.delete_cookie("session")
    return {"ok": True}


# 서버 세션과 브라우저 쿠키를 함께 제거한다.
