from __future__ import annotations
from sqlalchemy.orm import Session, selectinload
from datetime import datetime

from backend.models.library import (
    KnowledgeCandidate,
    LibraryEntry,
    LibrarySource,
)

from backend.modules.library.schemas import (
    KnowledgeCandidateCreate,
    KnowledgeCandidateUpdate,
    LibraryEntryCreate,
    LibraryEntryUpdate,
)

def create_candidate(
        db: Session,
        data: KnowledgeCandidateCreate,
)-> KnowledgeCandidate:
    candidate = KnowledgeCandidate(
        **data.model_dump(),
    )
    db.add(candidate)
    db.flush()
    db.refresh(candidate)

    return candidate

def get_candidate_by_id(
        db: Session,
        candidate_id: int,
)-> KnowledgeCandidate | None:
    return (
        db.query(KnowledgeCandidate)
        .filter(KnowledgeCandidate.id == candidate_id)
        .first()
    )

def list_candidates(
        db: Session,
        *,
        status: str | None = None,
        category: str | None = None,
        source_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
)-> list[KnowledgeCandidate]:
    query = db.query(KnowledgeCandidate)

    if status is not None:
        query = query.filter(
            KnowledgeCandidate.status == status,
        )

    if category is not None:
        query = query.filter(
            KnowledgeCandidate.category == category,
        )
    
    if source_type is not None:
        query = query.filter(
            KnowledgeCandidate.source_type == source_type,
        )

    return (
        query
        .order_by(
            KnowledgeCandidate.updated_at.desc(),
            KnowledgeCandidate.id.desc(),
        )
        .offset(offset)
        .limit(limit)
        .all()
    )

def update_candidate(
    db: Session,
    candidate: KnowledgeCandidate,
    data: KnowledgeCandidateUpdate,
) -> KnowledgeCandidate:
    changes = data.model_dump(exclude_unset=True)

    for field, value in changes.items():
        setattr(candidate, field, value)

    db.add(candidate)
    db.flush()
    db.refresh(candidate)

    return candidate

def create_library_entry(
    db: Session,
    data: LibraryEntryCreate,
) -> LibraryEntry:
    entry = LibraryEntry(
        **data.model_dump(),
    )

    db.add(entry)
    db.flush()
    db.refresh(entry)

    return entry


def get_library_entry_by_id(
    db: Session,
    entry_id: int,
) -> LibraryEntry | None:
    return (
        db.query(LibraryEntry)
        .options(
            selectinload(LibraryEntry.sources),
        )
        .filter(LibraryEntry.id == entry_id)
        .first()
    )


def list_library_entries(
    db: Session,
    *,
    status: str | None = None,
    category: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[LibraryEntry]:
    query = (
        db.query(LibraryEntry)
        .options(
            selectinload(LibraryEntry.sources),
        )
    )

    if status is not None:
        query = query.filter(
            LibraryEntry.status == status,
        )

    if category is not None:
        query = query.filter(
            LibraryEntry.category == category,
        )

    return (
        query
        .order_by(
            LibraryEntry.updated_at.desc(),
            LibraryEntry.id.desc(),
        )
        .offset(offset)
        .limit(limit)
        .all()
    )


def update_library_entry(
    db: Session,
    entry: LibraryEntry,
    data: LibraryEntryUpdate,
) -> LibraryEntry:
    changes = data.model_dump(
        exclude_unset=True,
    )

    content_fields = {
        "title",
        "content",
        "category",
    }

    version_changed = any(
        field in changes
        and changes[field] != getattr(entry, field)
        for field in content_fields
    )

    for field, value in changes.items():
        setattr(
            entry,
            field,
            value,
        )

    if version_changed:
        entry.version += 1

    db.add(entry)
    db.flush()
    db.refresh(entry)

    return entry


def create_library_source(
    db: Session,
    *,
    library_entry_id: int,
    source_type: str,
    candidate_id: int | None = None,
    source_reference: str | None = None,
    details: dict | None = None,
) -> LibrarySource:
    source = LibrarySource(
        library_entry_id=library_entry_id,
        candidate_id=candidate_id,
        source_type=source_type,
        source_reference=source_reference,
        details=details or {},
    )

    db.add(source)
    db.flush()
    db.refresh(source)

    return source


def list_sources_for_entry(
    db: Session,
    entry_id: int,
) -> list[LibrarySource]:
    return (
        db.query(LibrarySource)
        .filter(
            LibrarySource.library_entry_id == entry_id,
        )
        .order_by(
            LibrarySource.created_at.asc(),
            LibrarySource.id.asc(),
        )
        .all()
    )

def get_library_entry_by_candidate_id(
    db: Session,
    candidate_id: int,
) -> LibraryEntry | None:
    """
    Procura uma entrada já criada a partir de determinado candidato.

    Isso torna a aprovação idempotente: repetir a mesma solicitação
    não cria duas entradas iguais.
    """
    return (
        db.query(LibraryEntry)
        .join(
            LibrarySource,
            LibrarySource.library_entry_id == LibraryEntry.id,
        )
        .options(
            selectinload(LibraryEntry.sources),
        )
        .filter(
            LibrarySource.candidate_id == candidate_id,
        )
        .first()
    )

def mark_library_entry_published(
    db: Session,
    entry: LibraryEntry,
    *,
    obsidian_path: str,
) -> LibraryEntry:
    entry.status = "published"
    entry.obsidian_path = obsidian_path
    entry.published_at = datetime.utcnow()

    db.add(entry)
    db.flush()
    db.refresh(entry)

    return entry

def get_candidate_by_source(
    db: Session,
    *,
    source_type: str,
    source_reference: str,
) -> KnowledgeCandidate | None:
    return (
        db.query(KnowledgeCandidate)
        .filter(
            KnowledgeCandidate.source_type == source_type,
            KnowledgeCandidate.source_reference == source_reference,
        )
        .first()
    )