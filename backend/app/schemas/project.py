from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.analysis import AnalysisResult


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    original_request: str = Field(..., min_length=1, max_length=12000)
    analysis: AnalysisResult
    is_demo: bool = False

    @field_validator("title")
    @classmethod
    def _clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Project title cannot be empty.")
        return cleaned


class ProjectUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    original_request: str | None = Field(default=None, min_length=1, max_length=12000)
    analysis: AnalysisResult

    @field_validator("title")
    @classmethod
    def _clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Project title cannot be empty.")
        return cleaned


class ProjectRename(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)

    @field_validator("title")
    @classmethod
    def _clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Project title cannot be empty.")
        return cleaned


class ProjectSummary(BaseModel):
    id: str
    title: str
    description: str
    is_demo: bool
    confirmed_count: int
    unclear_count: int
    missing_count: int
    created_at: datetime
    updated_at: datetime


class ProjectResponse(BaseModel):
    id: str
    title: str
    description: str
    original_request: str
    analysis: AnalysisResult
    is_demo: bool
    created_at: datetime
    updated_at: datetime


class ProjectListResponse(BaseModel):
    items: list[ProjectSummary]
    total: int


class DeleteAllResponse(BaseModel):
    deleted_count: int
