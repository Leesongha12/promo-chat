import hashlib
import time
from sqlite3 import Row
from typing import Annotated

from fastapi import Depends, HTTPException, Request

from . import database


def password_hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
# 비밀번호는 계정마다 다른 salt를 사용해 해시한다.


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()
# DB에는 원본 세션 토큰 대신 해시를 보관한다.


def user_for(request: Request) -> Row:
    token = request.cookies.get("session", "")
    user = database.find_session_user(token_hash(token), int(time.time()))
    if user is None:
        raise HTTPException(401, "로그인해 주세요.")
    return user


# 보호된 API에서 로그인한 사용자만 확인하는 공통 검사다.

CurrentUser = Annotated[Row, Depends(user_for)]
