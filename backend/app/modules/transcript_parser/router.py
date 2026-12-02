from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import get_db
from app.core.errors import ApiError
from app.modules.admin_auth.dependencies import get_request_settings
from app.modules.transcript_parser.schemas import (
    EligibilityEvaluateRequest,
    EligibilityEvaluateResponse,
    TranscriptAnalyzeResponse,
)
from app.modules.transcript_parser.service import TranscriptEligibilityService

transcript_router = APIRouter(prefix="/api/v1/transcript", tags=["transcript"])
eligibility_router = APIRouter(prefix="/api/v1/eligibility", tags=["eligibility"])

router = APIRouter()

_CHUNK_SIZE = 64 * 1024


@transcript_router.post("/analyze", response_model=TranscriptAnalyzeResponse)
async def analyze_transcript(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
) -> TranscriptAnalyzeResponse:
    max_bytes = settings.max_upload_bytes
    buffer = bytearray()
    try:
        while True:
            chunk = await file.read(_CHUNK_SIZE)
            if not chunk:
                break
            buffer.extend(chunk)
            if len(buffer) > max_bytes:
                raise ApiError(
                    status_code=413,
                    code="FILE_TOO_LARGE",
                    message="PDF dosyası en fazla 5 MB olabilir.",
                    details={"max_bytes": max_bytes},
                )
    finally:
        await file.close()

    service = TranscriptEligibilityService(db, settings)
    return await service.analyze_transcript_pdf(bytes(buffer))


@eligibility_router.post("/evaluate", response_model=EligibilityEvaluateResponse)
async def evaluate_eligibility_endpoint(
    payload: EligibilityEvaluateRequest,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
) -> EligibilityEvaluateResponse:
    service = TranscriptEligibilityService(db, settings)
    return await service.evaluate_student_eligibility(payload)


router.include_router(transcript_router)
router.include_router(eligibility_router)
