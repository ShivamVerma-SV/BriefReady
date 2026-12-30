from datetime import datetime

from pydantic import BaseModel, Field


class DisclosureLink(BaseModel):
    label: str
    url: str


class ConsentStatusResponse(BaseModel):
    disclosure_version: str
    acknowledged: bool
    acknowledged_at: datetime | None = None
    gemini_model: str
    links: list[DisclosureLink] = Field(default_factory=list)


class ConsentAcknowledgeRequest(BaseModel):
    acknowledged: bool
    disclosure_version: str | None = None
