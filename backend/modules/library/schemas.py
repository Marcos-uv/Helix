from __future__ import annotations
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

CandidateStatus = Literal[
    "observed",
    "candidate",
    "reviewing",
    "approved",
    "rejected",
    "archived",
]

LibraryEntryStatus = Literal[
    "draft",
    "approved",
    "published",
    "outdated",
    "archived",
]

class KnowledgeCandidateCreate(BaseModel):
    """
    Dados necessários para registrar uma nova observação ou
    conhecimento ainda não validado.
    """

    subject: str = Field(
        min_length=1,
        max_length=255,
    )

    content: str = Field(
        min_length=1,
    )

    category: str = Field(
        default="general",
        min_length=1,
        max_length=100,
    )

    source_type: str = Field(
        min_length=1,
        max_length=100,
    )

    source_reference: str | None = None

    confidence: float = Field(
        default=0.5,
        ge=0,
        le=1,
    )

    status: CandidateStatus = "candidate"

    occurrence_count: int = Field(
        default=1,
        ge=1,
    )

    details: dict[str, Any] = Field(
        default_factory=dict,
    )

    @field_validator(
        "subject",
        "content",
        "category",
        "source_type",
    )
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("O campo não pode ficar vazio.")

        return cleaned

    @field_validator("source_reference")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()
        return cleaned or None


class KnowledgeCandidateUpdate(BaseModel):
    """
    Alterações permitidas durante a análise de um candidato.
    """

    subject: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )

    content: str | None = Field(
        default=None,
        min_length=1,
    )

    category: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )

    confidence: float | None = Field(
        default=None,
        ge=0,
        le=1,
    )

    status: CandidateStatus | None = None

    occurrence_count: int | None = Field(
        default=None,
        ge=1,
    )

    details: dict[str, Any] | None = None

    @field_validator(
        "subject",
        "content",
        "category",
    )
    @classmethod
    def strip_optional_required_text(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        if not cleaned:
            raise ValueError("O campo não pode ficar vazio.")

        return cleaned


class KnowledgeCandidateRead(BaseModel):
    """
    Representação de um candidato devolvida pela aplicação.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int

    subject: str
    content: str
    category: str

    source_type: str
    source_reference: str | None

    confidence: float
    status: CandidateStatus
    occurrence_count: int

    details: dict[str, Any]

    first_seen_at: datetime
    last_seen_at: datetime
    created_at: datetime
    updated_at: datetime


class CandidateApprovalRequest(BaseModel):
    """
    Dados opcionais usados ao transformar um candidato aprovado
    em uma entrada consolidada da biblioteca.

    Quando um campo não for informado, o service poderá aproveitar
    os valores existentes no candidato.
    """

    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )

    content: str | None = Field(
        default=None,
        min_length=1,
    )

    category: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )

    confidence: float | None = Field(
        default=None,
        ge=0,
        le=1,
    )

    details: dict[str, Any] = Field(
        default_factory=dict,
    )

    @field_validator(
        "title",
        "content",
        "category",
    )
    @classmethod
    def strip_optional_text(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        if not cleaned:
            raise ValueError("O campo não pode ficar vazio.")

        return cleaned


class LibraryEntryCreate(BaseModel):
    """
    Criação direta de conhecimento consolidado.

    Será útil principalmente para conteúdo manual criado por você.
    """

    title: str = Field(
        min_length=1,
        max_length=255,
    )

    content: str = Field(
        min_length=1,
    )

    category: str = Field(
        default="general",
        min_length=1,
        max_length=100,
    )

    status: LibraryEntryStatus = "draft"

    confidence: float = Field(
        default=1.0,
        ge=0,
        le=1,
    )

    details: dict[str, Any] = Field(
        default_factory=dict,
    )

    @field_validator(
        "title",
        "content",
        "category",
    )
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("O campo não pode ficar vazio.")

        return cleaned


class LibraryEntryUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )

    content: str | None = Field(
        default=None,
        min_length=1,
    )

    category: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )

    status: LibraryEntryStatus | None = None

    confidence: float | None = Field(
        default=None,
        ge=0,
        le=1,
    )

    details: dict[str, Any] | None = None

    @field_validator(
        "title",
        "content",
        "category",
    )
    @classmethod
    def strip_optional_text(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        if not cleaned:
            raise ValueError("O campo não pode ficar vazio.")

        return cleaned


class LibrarySourceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    library_entry_id: int
    candidate_id: int | None

    source_type: str
    source_reference: str | None

    details: dict[str, Any]
    created_at: datetime


class LibraryEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int

    title: str
    content: str
    category: str
    status: LibraryEntryStatus

    confidence: float
    version: int

    obsidian_path: str | None

    details: dict[str, Any]

    published_at: datetime | None
    created_at: datetime
    updated_at: datetime

    sources: list[LibrarySourceRead] = Field(
        default_factory=list,
    )

class CandidateRejectionRequest(BaseModel):
    reason: str | None = Field(
        default=None,
        max_length=1000,
    )

    @field_validator("reason")
    @classmethod
    def strip_reason(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()
        return cleaned or None

class InboxImportItem(BaseModel):
    filename: str
    source_reference: str
    status: Literal[
        "imported",
        "duplicate",
        "error",
    ]
    candidate_id: int | None = None
    message: str | None = None


class InboxScanResult(BaseModel):
    scanned: int
    imported: int
    duplicates: int
    errors: int
    items: list[InboxImportItem]

class TwitchObservationRequest(BaseModel):
    username: str = Field(
        min_length=1,
        max_length=100,
    )
    channel: str = Field(
        min_length=1,
        max_length=100,
    )
    message: str = Field(
        min_length=1,
        max_length=2000,
    )

    @field_validator(
        "username",
        "channel",
        "message",
    )
    @classmethod
    def strip_twitch_text(
        cls,
        value: str,
    ) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError(
                "O valor não pode ficar vazio.",
            )

        return cleaned


class TwitchObservationResult(BaseModel):
    accepted: bool
    candidate_id: int | None = None
    message: str