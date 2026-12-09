from fastapi import APIRouter

from .. import database
from ..authentication import CurrentUser
from ..schemas import WorkInput

router = APIRouter(tags=["작품"])


@router.get("/api/me/works")
def works(user: CurrentUser):
    return database.list_works(user["id"])


@router.post("/api/me/works", status_code=201)
def register_work(work: WorkInput, user: CurrentUser):
    return database.create_work(user["id"], work.title, work.synopsis)
