from fastapi import APIRouter, Request

from .. import database
from ..authentication import user_for
from ..schemas import WorkInput

router = APIRouter(tags=["작품"])


@router.get("/api/me/works")
def works(request: Request):
    return database.list_works(user_for(request)["id"])


@router.post("/api/me/works", status_code=201)
def register_work(work: WorkInput, request: Request):
    return database.create_work(user_for(request)["id"], work.title, work.synopsis)
