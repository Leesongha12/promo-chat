from fastapi import APIRouter
from fastapi.responses import FileResponse

from ..config import ROOT

router = APIRouter(include_in_schema=False)


@router.get("/")
@router.get("/works")
@router.get("/chat")
@router.get("/history")
def workspace_page():
    return FileResponse(ROOT / "static" / "index.html")
