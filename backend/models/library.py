from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.core.database import Base


class KnowledgeCandidate(Base):
    """
    Informação observada ou pesquisada que ainda não foi consolidada
    como conhecimento confiável da Helix.
    """

    __tablename__ = "knowledge_candidates"

    __table_args__ = (
        CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name="ck_knowledge_candidates_confidence",
        ),
        CheckConstraint(
            "occurrence_count >= 1",
            name="ck_knowledge_candidates_occurrence_count",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    subject: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    category: Mapped[str] = mapped_column(
        String(100),
        default="general",
        nullable=False,
        index=True,
    )

    # twitch, curiosity_engine, private_chat, manual, research...
    source_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    # ID da mensagem, URL, caminho de arquivo, pesquisa etc.
    source_reference: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    confidence: Mapped[float] = mapped_column(
        Float,
        default=0.5,
        nullable=False,
        index=True,
    )

    # observed, candidate, reviewing, approved, rejected, archived
    status: Mapped[str] = mapped_column(
        String(50),
        default="candidate",
        nullable=False,
        index=True,
    )

    occurrence_count: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    # Contexto adicional sem precisar criar uma coluna para cada fonte.
    details: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    library_sources: Mapped[list["LibrarySource"]] = relationship(
        "LibrarySource",
        back_populates="candidate",
    )


Index(
    "idx_knowledge_candidates_status_category",
    KnowledgeCandidate.status,
    KnowledgeCandidate.category,
)

Index(
    "idx_knowledge_candidates_source_status",
    KnowledgeCandidate.source_type,
    KnowledgeCandidate.status,
)


class LibraryEntry(Base):
    """
    Conhecimento consolidado da Helix.

    O PostgreSQL é a fonte estrutural. O Obsidian pode receber uma
    representação Markdown dessa entrada.
    """

    __tablename__ = "library_entries"

    __table_args__ = (
        CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name="ck_library_entries_confidence",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_library_entries_version",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    category: Mapped[str] = mapped_column(
        String(100),
        default="general",
        nullable=False,
        index=True,
    )

    # draft, approved, published, outdated, archived
    status: Mapped[str] = mapped_column(
        String(50),
        default="draft",
        nullable=False,
        index=True,
    )

    confidence: Mapped[float] = mapped_column(
        Float,
        default=1.0,
        nullable=False,
    )

    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    # Caminho relativo da nota publicada, não o caminho absoluto do PC.
    obsidian_path: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        unique=True,
    )

    details: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    sources: Mapped[list["LibrarySource"]] = relationship(
        "LibrarySource",
        back_populates="library_entry",
        cascade="all, delete-orphan",
    )


Index(
    "idx_library_entries_status_category",
    LibraryEntry.status,
    LibraryEntry.category,
)


class LibrarySource(Base):
    """
    Registra quais observações, pesquisas ou fontes deram origem
    a uma entrada consolidada.
    """

    __tablename__ = "library_sources"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    library_entry_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "library_entries.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    candidate_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "knowledge_candidates.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    source_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    source_reference: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    details: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    library_entry: Mapped["LibraryEntry"] = relationship(
        "LibraryEntry",
        back_populates="sources",
    )

    candidate: Mapped["KnowledgeCandidate | None"] = relationship(
        "KnowledgeCandidate",
        back_populates="library_sources",
    )


Index(
    "idx_library_sources_entry_candidate",
    LibrarySource.library_entry_id,
    LibrarySource.candidate_id,
)