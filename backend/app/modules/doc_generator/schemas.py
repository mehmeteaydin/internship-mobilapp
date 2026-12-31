from __future__ import annotations

from datetime import date as DateType
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.modules.doc_generator.renderer import describe_template_metadata

DocumentOutputFormat = Literal["docx", "pdf"]

_DEFAULT_REQUIRED_FIELDS = (
    "student_name",
    "student_no",
    "department",
    "class_year",
    "phone",
    "email",
    "address",
    "period_name",
    "workday_mode",
    "company_name",
    "company_tax_no",
    "company_phone",
    "company_address",
    "supervisor_name",
)

_ERCIYES_MANDATORY_REQUIRED_FIELDS = (
    "student_name",
    "student_no",
    "academic_year",
    "email",
    "phone",
    "address",
    "company_name",
    "company_address",
    "company_activity_area",
    "company_phone",
    "company_email",
    "supervisor_name",
    "supervisor_title",
    "supervisor_email",
    "supervisor_phone",
)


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
    file_format: str = "docx"
    is_fillable: bool = True
    supports_pdf_overlay: bool = False
    category: str = "application_form"

    @model_validator(mode="after")
    def _populate_template_metadata(self) -> DocumentTemplateResponse:
        meta = describe_template_metadata(self.template_key, self.file_path)
        self.file_format = str(meta["file_format"])
        self.is_fillable = bool(meta["is_fillable"])
        self.supports_pdf_overlay = bool(meta["supports_pdf_overlay"])
        self.category = str(meta["category"])
        return self


class DocumentGenerateRequest(BaseModel):
    """Anonymous student payload for authorized zero-retention DOCX/PDF generation."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    document_authorization_token: str | None = None
    period_id: str = Field(min_length=1, max_length=64)
    template_key: str = Field(default="internship_application_form", min_length=1, max_length=128)
    output_format: DocumentOutputFormat = "docx"

    student_name: str = Field(min_length=2, max_length=160)
    student_no: str = Field(min_length=3, max_length=64)
    department: str | None = Field(default=None, min_length=2, max_length=160)
    class_year: int | str | None = None
    academic_year: str | None = Field(default=None, min_length=4, max_length=32)
    phone: str | None = Field(default=None, min_length=5, max_length=64)
    email: str | None = Field(default=None, min_length=3, max_length=255)
    address: str | None = Field(default=None, min_length=3, max_length=500)

    period_name: str | None = Field(default=None, min_length=2, max_length=160)
    start_date: DateType | None = None
    end_date: DateType | None = None
    work_days: int | None = Field(default=None, ge=1, le=120)
    workday_mode: str | None = Field(default=None, min_length=1, max_length=64)
    weekly_work_days: int | str | None = None

    company_name: str | None = Field(default=None, min_length=2, max_length=200)
    company_tax_no: str | None = Field(default=None, min_length=5, max_length=64)
    company_activity_area: str | None = Field(default=None, min_length=2, max_length=200)
    company_phone: str | None = Field(default=None, min_length=5, max_length=64)
    company_address: str | None = Field(default=None, min_length=3, max_length=500)
    company_email: str | None = Field(default=None, max_length=255)

    supervisor_name: str | None = Field(default=None, min_length=2, max_length=160)
    supervisor_title: str | None = Field(default=None, min_length=2, max_length=160)
    supervisor_email: str | None = Field(default=None, max_length=255)
    supervisor_phone: str | None = Field(default=None, min_length=5, max_length=64)

    application_date: DateType | None = None
    tc_kimlik_masked: str | None = Field(default=None, max_length=32)
    notes: str | None = Field(default=None, max_length=1000)

    has_previous_internship: bool = False
    prev_internship_1_company: str | None = Field(default=None, max_length=200)
    prev_internship_1_days: int | str | None = None
    prev_internship_2_company: str | None = Field(default=None, max_length=200)
    prev_internship_2_days: int | str | None = None
    checklist_docs_completed: bool | None = None
    checklist_company_agreement: bool | None = None
    checklist_engineer_present: bool | None = None
    checklist_rejected_resubmission: bool = False
    checklist_same_company_approval: bool = False

    @field_validator("class_year", mode="before")
    @classmethod
    def _validate_class_year(cls, value: object) -> str | None:
        if value is None:
            return None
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

    @field_validator("weekly_work_days", "prev_internship_1_days", "prev_internship_2_days", mode="before")
    @classmethod
    def _validate_optional_small_int_or_text(cls, value: object) -> str | None:
        if value is None:
            return None
        if isinstance(value, bool):
            raise ValueError("Sayısal alan boolean olamaz")
        if isinstance(value, int):
            if value < 0 or value > 120:
                raise ValueError("Gün sayısı 0 ile 120 arasında olmalıdır")
            return str(value)
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        raise ValueError("Geçersiz değer biçimi")

    @model_validator(mode="after")
    def _validate_template_requirements(self) -> DocumentGenerateRequest:
        if self.start_date is not None and self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("end_date, start_date değerinden önce olamaz")

        if self.template_key == "internship_application_form":
            missing = [f for f in _DEFAULT_REQUIRED_FIELDS if getattr(self, f) in (None, "")]
            if missing:
                raise ValueError(f"Şablon için zorunlu alanlar eksik: {', '.join(missing)}")
        elif self.template_key == "erciyes_mandatory_internship_form":
            missing = [f for f in _ERCIYES_MANDATORY_REQUIRED_FIELDS if getattr(self, f) in (None, "")]
            if self.weekly_work_days is None and not self.workday_mode:
                missing.append("weekly_work_days")
            if missing:
                raise ValueError(
                    f"Erciyes zorunlu staj formu için alanlar eksik: {', '.join(missing)}"
                )
        elif self.template_key == "erciyes_control_form":
            missing_checks = [
                field
                for field in (
                    "checklist_docs_completed",
                    "checklist_company_agreement",
                    "checklist_engineer_present",
                )
                if getattr(self, field) is None
            ]
            if missing_checks:
                raise ValueError(
                    "Kontrol formu için 3 öğrenci taahhüdü açıkça gönderilmelidir: "
                    + ", ".join(missing_checks)
                )
        return self
