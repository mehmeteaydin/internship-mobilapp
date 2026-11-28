from __future__ import annotations

from datetime import date as DateType, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DocumentOutputFormat = Literal["docx", "pdf"]


class DocumentTemplateResponse(BaseModel):
    """Serialized document_templates record for admin panel and API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    template_key: str
    name: str
    version: str
    file_path: str
    checksum: str
    placeholders_json: list[str]
    is_active: bool
    uploaded_by: str
    created_at: datetime
    updated_at: datetime
    archived_at: datetime | None = None


class DocumentGenerateRequest(BaseModel):
    """Anonymous student payload for authorized zero-retention DOCX/PDF generation."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    document_authorization_token: str | None = None
    period_id: str = Field(min_length=1, max_length=64)
    template_key: str = Field(default="internship_application_form", min_length=1, max_length=128)
    output_format: DocumentOutputFormat = "docx"

    student_name: str = Field(min_length=2, max_length=160)
    student_no: str = Field(min_length=3, max_length=64)
    department: str = Field(min_length=2, max_length=160)
    class_year: int | str
    phone: str = Field(min_length=5, max_length=64)
    email: str = Field(min_length=3, max_length=255)
    address: str = Field(min_length=3, max_length=500)

    period_name: str = Field(min_length=2, max_length=160)
    start_date: DateType
    end_date: DateType
    work_days: int = Field(ge=1, le=120)
    workday_mode: str = Field(min_length=1, max_length=64)

    company_name: str = Field(min_length=2, max_length=200)
    company_tax_no: str = Field(min_length=5, max_length=64)
    company_phone: str = Field(min_length=5, max_length=64)
    company_address: str = Field(min_length=3, max_length=500)
    supervisor_name: str = Field(min_length=2, max_length=160)

    application_date: DateType | None = None
    company_email: str | None = Field(default=None, max_length=255)
    tc_kimlik_masked: str | None = Field(default=None, max_length=32)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("class_year", mode="before")
    @classmethod
    def _validate_class_year(cls, value: object) -> str:
        if isinstance(value, bool):
            raise ValueError("class_year geçerli bir sınıf değeri olmalıdır")
        if isinstance(value, int):
            if not (1 <= value <= 6):
                raise ValueError("class_year 1 ile 6 arasında olmalıdır")
            return str(value)
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped or len(stripped) > 32:
                raise ValueError("class_year boş olamaz ve en fazla 32 karakter olabilir")
            return stripped
        raise ValueError("class_year tam sayı veya metin olmalıdır")

    @model_validator(mode="after")
    def _validate_date_range(self) -> DocumentGenerateRequest:
        if self.end_date < self.start_date:
            raise ValueError("end_date, start_date değerinden önce olamaz")
        return self
