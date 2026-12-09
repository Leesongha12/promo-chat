from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from ..authentication import user_for
from ..documents import MAX_UPLOAD_BYTES, MAX_UPLOAD_MB, DocumentError, extract_text

router = APIRouter(tags=["문서 추출"])


@router.post("/api/synopsis/extract", dependencies=[Depends(user_for)])
async def synopsis_text(request: Request, format: Literal["hwp", "hwpx", "docx"]):
    document = bytearray()
    async for chunk in request.stream():
        if len(document) + len(chunk) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, f"문서는 {MAX_UPLOAD_MB}MB 이하만 불러올 수 있습니다.")
        document.extend(chunk)
    try:
        return await run_in_threadpool(extract_text, document, format)
    except DocumentError as error:
        raise HTTPException(422, str(error)) from error


# 인증된 사용자의 파일에서 텍스트를 읽고 분석 전 편집용으로만 반환한다.
