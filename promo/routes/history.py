from fastapi import APIRouter, Request

from .. import database
from ..authentication import user_for

router = APIRouter()


@router.get("/api/me/chats")
def chats(request: Request):
    return database.history(user_for(request)["id"], 50)


# 로그인한 사용자의 최근 대화만 조회한다.
