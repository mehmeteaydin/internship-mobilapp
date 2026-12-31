from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Header, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import get_db
from app.core.errors import ApiError
from app.modules.admin_auth.dependencies import get_current_admin, get_request_settings
from app.modules.admin_auth.models import AdminUser
from app.modules.doc_generator.renderer import DEFAULT_TEMPLATE_KEY
from app.modules.doc_generator.schemas import DocumentGenerateRequest, DocumentTemplateResponse
from app.modules.doc_generator.service import DocumentGeneratorService

admin_templates_router = APIRouter(
    prefix="/api/v1/admin/templates",
    tags=["admin-templates"],
)
public_documents_router = APIRouter(
    prefix="/api/v1/documents",
    tags=["documents"],
)

router = APIRouter()

_CHUNK_SIZE = 64 * 1024


@admin_templates_router.get("", response_model=list[DocumentTemplateResponse])
async def list_templates(
    template_key: str | None = None,
    include_archived: bool = False,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
    _: AdminUser = Depends(get_current_admin),
) -> list[DocumentTemplateResponse]:
    service = DocumentGeneratorService(db, settings)
    items = await service.list_templates(
        template_key=template_key,
        include_archived=include_archived,
    )
    return [DocumentTemplateResponse.model_validate(item) for item in items]


@admin_templates_router.post(
    "",
    response_model=DocumentTemplateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_template(
    name: str = Form(...),
    version: str = Form(...),
    file: UploadFile = File(...),
    template_key: str = Form(default=DEFAULT_TEMPLATE_KEY),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
    admin: AdminUser = Depends(get_current_admin),
) -> DocumentTemplateResponse:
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
                    message="Şablon dosyası boyut sınırını aşıyor.",
                    details={"max_bytes": max_bytes},
                )
    finally:
        await file.close()

    service = DocumentGeneratorService(db, settings)
    created = await service.upload_template(
        template_key=template_key,
        name=name,
        version=version,
        filename=file.filename,
        content=bytes(buffer),
        admin_id=admin.email,
    )
    return DocumentTemplateResponse.model_validate(created)


@admin_templates_router.get("/{template_id}", response_model=DocumentTemplateResponse)
async def get_template_detail(
    template_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
    _: AdminUser = Depends(get_current_admin),
) -> DocumentTemplateResponse:
    service = DocumentGeneratorService(db, settings)
    item = await service.get_template_or_404(template_id)
    return DocumentTemplateResponse.model_validate(item)


@admin_templates_router.get("/{template_id}/download")
async def download_template(
    template_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
    _: AdminUser = Depends(get_current_admin),
) -> Response:
    service = DocumentGeneratorService(db, settings)
    _template, data, filename, media_type = await service.download_template(template_id)
    return Response(
        content=data,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@admin_templates_router.patch("/{template_id}/activate", response_model=DocumentTemplateResponse)
async def activate_template(
    template_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
    admin: AdminUser = Depends(get_current_admin),
) -> DocumentTemplateResponse:
    service = DocumentGeneratorService(db, settings)
    activated = await service.activate_template(template_id, admin_id=admin.email)
    return DocumentTemplateResponse.model_validate(activated)


@admin_templates_router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def archive_template(
    template_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
    admin: AdminUser = Depends(get_current_admin),
) -> Response:
    service = DocumentGeneratorService(db, settings)
    await service.archive_template(template_id, admin_id=admin.email)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@public_documents_router.get("/templates", response_model=list[DocumentTemplateResponse])
async def list_public_active_templates(
    template_key: str | None = None,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
) -> list[DocumentTemplateResponse]:
    """Return active non-archived document templates for student/mobile clients."""
    service = DocumentGeneratorService(db, settings)
    items = await service.list_templates(
        template_key=template_key,
        include_archived=False,
    )
    return [DocumentTemplateResponse.model_validate(item) for item in items if item.is_active]


@public_documents_router.get("/templates/{template_id}/download")
async def download_public_active_template(
    template_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
) -> Response:
    """Allow anonymous download of verified active non-archived official templates."""
    service = DocumentGeneratorService(db, settings)
    _, data, filename, media_type = await service.download_public_active_template(template_id)
    return Response(
        content=data,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@public_documents_router.post("/generate")
async def generate_document(
    payload: DocumentGenerateRequest,
    x_document_authorization: str | None = Header(default=None, alias="X-Document-Authorization"),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
) -> Response:
    service = DocumentGeneratorService(db, settings)
    doc_bytes, media_type, filename = await service.generate_document(
        payload,
        header_token=x_document_authorization,
    )
    return Response(
        content=doc_bytes,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
            "Pragma": "no-cache",
        },
    )


router.include_router(admin_templates_router)
router.include_router(public_documents_router)
