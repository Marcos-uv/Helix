from __future__ import annotations

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
import hashlib

from backend.models.library import (
    KnowledgeCandidate,
    LibraryEntry,
)
from backend.modules.library.repository import (
    create_candidate,
    create_library_entry,
    create_library_source,
    get_candidate_by_id,
    get_library_entry_by_candidate_id,
    get_library_entry_by_id,
    update_candidate,
)
from backend.modules.library.schemas import (
    CandidateApprovalRequest,
    KnowledgeCandidateCreate,
    KnowledgeCandidateUpdate,
    LibraryEntryCreate,
    LibraryEntryUpdate,
    InboxImportItem,
    InboxScanResult,
    TwitchObservationRequest,
    TwitchObservationResult,
)

from backend.modules.library.repository import (
    create_candidate,
    create_library_entry,
    create_library_source,
    get_candidate_by_id,
    get_library_entry_by_candidate_id,
    get_library_entry_by_id,
    list_candidates,
    list_library_entries,
    update_candidate,
    mark_library_entry_published,
    update_library_entry,
    get_candidate_by_source,
)
from backend.modules.library.obsidian_publisher import (
    ObsidianPublishError,
    publish_entry_markdown,
)

from backend.modules.library.obsidian_inbox import (
    InboxNoteError,
    discover_inbox_notes,
    move_note_to_processed,
    parse_inbox_note,
)


class LibraryServiceError(RuntimeError):
    """Erro geral da camada de serviço da biblioteca."""


class CandidateNotFoundError(LibraryServiceError):
    """O candidato solicitado não foi encontrado."""


class InvalidCandidateStateError(LibraryServiceError):
    """O estado atual do candidato não permite a operação."""


class LibraryPersistenceError(LibraryServiceError):
    """Falha ao persistir uma operação da biblioteca."""

class LibraryEntryNotFoundError(LibraryServiceError):
    """A entrada consolidada solicitada não foi encontrada."""

class InvalidLibraryEntryStateError(LibraryServiceError):
    """O estado atual da entrada não permite a operação."""


def register_candidate(
    db: Session,
    data: KnowledgeCandidateCreate,
) -> KnowledgeCandidate:
    """
    Registra um novo candidato e confirma a transação.
    """
    try:
        candidate = create_candidate(
            db=db,
            data=data,
        )

        db.commit()
        db.refresh(candidate)

        return candidate

    except SQLAlchemyError as exc:
        db.rollback()

        raise LibraryPersistenceError(
            "Não foi possível registrar o candidato.",
        ) from exc


def revise_candidate(
    db: Session,
    candidate_id: int,
    data: KnowledgeCandidateUpdate,
) -> KnowledgeCandidate:
    """
    Edita um candidato existente.

    Candidatos já aprovados, rejeitados ou arquivados não devem ser
    alterados silenciosamente.
    """
    candidate = get_candidate_by_id(
        db=db,
        candidate_id=candidate_id,
    )

    if candidate is None:
        raise CandidateNotFoundError(
            f"Candidato {candidate_id} não encontrado.",
        )

    if candidate.status in {
        "approved",
        "rejected",
        "archived",
    }:
        raise InvalidCandidateStateError(
            f"O candidato está no estado '{candidate.status}' "
            "e não pode ser revisado.",
        )

    try:
        candidate = update_candidate(
            db=db,
            candidate=candidate,
            data=data,
        )

        db.commit()
        db.refresh(candidate)

        return candidate

    except SQLAlchemyError as exc:
        db.rollback()

        raise LibraryPersistenceError(
            "Não foi possível atualizar o candidato.",
        ) from exc


def reject_candidate(
    db: Session,
    candidate_id: int,
    *,
    reason: str | None = None,
) -> KnowledgeCandidate:
    """
    Rejeita um candidato sem apagá-lo.

    Manter o registro permite auditoria e evita que a mesma informação
    rejeitada volte a ser proposta sem contexto.
    """
    candidate = get_candidate_by_id(
        db=db,
        candidate_id=candidate_id,
    )

    if candidate is None:
        raise CandidateNotFoundError(
            f"Candidato {candidate_id} não encontrado.",
        )

    if candidate.status == "approved":
        raise InvalidCandidateStateError(
            "Um candidato aprovado não pode ser rejeitado diretamente.",
        )

    if candidate.status == "archived":
        raise InvalidCandidateStateError(
            "Um candidato arquivado não pode ser rejeitado.",
        )

    details = dict(candidate.details or {})

    if reason:
        details["rejection_reason"] = reason.strip()

    update_data = KnowledgeCandidateUpdate(
        status="rejected",
        details=details,
    )

    try:
        candidate = update_candidate(
            db=db,
            candidate=candidate,
            data=update_data,
        )

        db.commit()
        db.refresh(candidate)

        return candidate

    except SQLAlchemyError as exc:
        db.rollback()

        raise LibraryPersistenceError(
            "Não foi possível rejeitar o candidato.",
        ) from exc


def approve_candidate(
    db: Session,
    candidate_id: int,
    data: CandidateApprovalRequest,
) -> LibraryEntry:
    """
    Aprova um candidato e o transforma em uma entrada consolidada.

    A operação inteira ocorre em uma única transação:

    candidato
    → entrada da biblioteca
    → vínculo da fonte
    → candidato marcado como aprovado
    """
    candidate = get_candidate_by_id(
        db=db,
        candidate_id=candidate_id,
    )

    if candidate is None:
        raise CandidateNotFoundError(
            f"Candidato {candidate_id} não encontrado.",
        )

    # Aprovação idempotente: se uma entrada já foi criada a partir
    # deste candidato, devolve a existente em vez de duplicar.
    existing_entry = get_library_entry_by_candidate_id(
        db=db,
        candidate_id=candidate_id,
    )

    if existing_entry is not None:
        return existing_entry

    if candidate.status in {
        "rejected",
        "archived",
    }:
        raise InvalidCandidateStateError(
            f"O candidato está no estado '{candidate.status}' "
            "e não pode ser aprovado.",
        )

    entry_details = dict(candidate.details or {})
    entry_details.update(data.details)

    entry_details["origin_candidate_id"] = candidate.id
    entry_details["origin_source_type"] = candidate.source_type

    entry_data = LibraryEntryCreate(
        title=data.title or candidate.subject,
        content=data.content or candidate.content,
        category=data.category or candidate.category,
        status="approved",
        confidence=(
            data.confidence
            if data.confidence is not None
            else candidate.confidence
        ),
        details=entry_details,
    )

    try:
        entry = create_library_entry(
            db=db,
            data=entry_data,
        )

        create_library_source(
            db=db,
            library_entry_id=entry.id,
            candidate_id=candidate.id,
            source_type=candidate.source_type,
            source_reference=candidate.source_reference,
            details={
                "candidate_subject": candidate.subject,
                "candidate_status_at_approval": candidate.status,
            },
        )

        update_candidate(
            db=db,
            candidate=candidate,
            data=KnowledgeCandidateUpdate(
                status="approved",
            ),
        )

        db.commit()

        persisted_entry = get_library_entry_by_id(
            db=db,
            entry_id=entry.id,
        )

        if persisted_entry is None:
            raise LibraryPersistenceError(
                "A entrada foi criada, mas não pôde ser recuperada.",
            )

        return persisted_entry

    except LibraryServiceError:
        db.rollback()
        raise

    except SQLAlchemyError as exc:
        db.rollback()

        raise LibraryPersistenceError(
            "Não foi possível aprovar o candidato.",
        ) from exc

    except Exception as exc:
        db.rollback()

        raise LibraryServiceError(
            "Ocorreu um erro inesperado durante a aprovação.",
        ) from exc

def fetch_candidate(
    db: Session,
    candidate_id: int,
) -> KnowledgeCandidate:
    candidate = get_candidate_by_id(
        db=db,
        candidate_id=candidate_id,
    )

    if candidate is None:
        raise CandidateNotFoundError(
            f"Candidato {candidate_id} não encontrado.",
        )

    return candidate


def search_candidates(
    db: Session,
    *,
    status: str | None = None,
    category: str | None = None,
    source_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[KnowledgeCandidate]:
    return list_candidates(
        db=db,
        status=status,
        category=category,
        source_type=source_type,
        limit=limit,
        offset=offset,
    )


def fetch_library_entry(
    db: Session,
    entry_id: int,
) -> LibraryEntry:
    entry = get_library_entry_by_id(
        db=db,
        entry_id=entry_id,
    )

    if entry is None:
        raise LibraryEntryNotFoundError(
            f"Entrada da biblioteca {entry_id} não encontrada.",
        )

    return entry


def search_library_entries(
    db: Session,
    *,
    status: str | None = None,
    category: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[LibraryEntry]:
    return list_library_entries(
        db=db,
        status=status,
        category=category,
        limit=limit,
        offset=offset,
    )

def publish_library_entry(
    db: Session,
    entry_id: int,
) -> LibraryEntry:
    """
    Publica uma entrada aprovada no Obsidian.

    Uma entrada já publicada pode ser publicada novamente. Nesse caso,
    o mesmo obsidian_path é reutilizado e o arquivo é atualizado.
    """
    entry = get_library_entry_by_id(
        db=db,
        entry_id=entry_id,
    )

    if entry is None:
        raise LibraryEntryNotFoundError(
            f"Entrada da biblioteca {entry_id} não encontrada.",
        )

    if entry.status not in {
        "approved",
        "published",
    }:
        raise InvalidLibraryEntryStateError(
            f"A entrada está no estado '{entry.status}' "
            "e não pode ser publicada.",
        )

    try:
        relative_path = publish_entry_markdown(entry)

        mark_library_entry_published(
            db=db,
            entry=entry,
            obsidian_path=relative_path,
        )

        db.commit()

        persisted_entry = get_library_entry_by_id(
            db=db,
            entry_id=entry.id,
        )

        if persisted_entry is None:
            raise LibraryPersistenceError(
                "A entrada foi publicada, mas não pôde ser recuperada.",
            )

        return persisted_entry

    except ObsidianPublishError as exc:
        db.rollback()

        raise LibraryServiceError(
            str(exc),
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()

        raise LibraryPersistenceError(
            "O arquivo foi processado, mas não foi possível "
            "registrar a publicação no banco.",
        ) from exc

    except LibraryServiceError:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()

        raise LibraryServiceError(
            "Ocorreu um erro inesperado durante a publicação.",
        ) from exc

def revise_library_entry(
    db: Session,
    entry_id: int,
    data: LibraryEntryUpdate,
) -> LibraryEntry:
    entry = get_library_entry_by_id(
        db=db,
        entry_id=entry_id,
    )

    if entry is None:
        raise LibraryEntryNotFoundError(
            f"Entrada da biblioteca {entry_id} não encontrada.",
        )

    if entry.status in {
        "archived",
    }:
        raise InvalidLibraryEntryStateError(
            f"A entrada está no estado '{entry.status}' "
            "e não pode ser editada.",
        )

    changes = data.model_dump(
        exclude_unset=True,
    )

    content_fields = {
        "title",
        "content",
        "category",
    }

    publication_changed = any(
        field in changes
        and changes[field] != getattr(entry, field)
        for field in content_fields
    )

    try:
        updated_entry = update_library_entry(
            db=db,
            entry=entry,
            data=data,
        )

        if publication_changed:
            updated_entry.status = "approved"
            updated_entry.published_at = None

            db.add(updated_entry)
            db.flush()

        db.commit()

        persisted_entry = get_library_entry_by_id(
            db=db,
            entry_id=entry_id,
        )

        if persisted_entry is None:
            raise LibraryPersistenceError(
                "A entrada foi editada, mas não pôde ser recuperada.",
            )

        return persisted_entry

    except SQLAlchemyError as exc:
        db.rollback()

        raise LibraryPersistenceError(
            "Não foi possível atualizar a entrada da biblioteca.",
        ) from exc

    except LibraryServiceError:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()

        raise LibraryServiceError(
            "Ocorreu um erro inesperado durante a edição da entrada.",
        ) from exc

def scan_obsidian_inbox(
    db: Session,
) -> InboxScanResult:
    notes = discover_inbox_notes()

    items: list[InboxImportItem] = []
    imported = 0
    duplicates = 0
    errors = 0

    for note_path in notes:
        try:
            parsed = parse_inbox_note(
                note_path,
            )

            existing_candidate = get_candidate_by_source(
                db=db,
                source_type="obsidian_inbox",
                source_reference=parsed.source_reference,
            )

            if existing_candidate is not None:
                move_note_to_processed(
                    note_path,
                )

                duplicates += 1

                items.append(
                    InboxImportItem(
                        filename=note_path.name,
                        source_reference=parsed.source_reference,
                        status="duplicate",
                        candidate_id=existing_candidate.id,
                        message=(
                            "A nota já havia sido importada."
                        ),
                    )
                )

                continue

            candidate_data = KnowledgeCandidateCreate(
                subject=parsed.title,
                content=parsed.content,
                category=parsed.category,
                source_type="obsidian_inbox",
                source_reference=parsed.source_reference,
                confidence=parsed.confidence,
                details={
                    "origin": "obsidian_inbox",
                    "original_filename": note_path.name,
                },
            )

            candidate = create_candidate(
                db=db,
                data=candidate_data,
            )

            db.commit()
            db.refresh(candidate)

            try:
                move_note_to_processed(
                    note_path,
                )

            except InboxNoteError as exc:
                items.append(
                    InboxImportItem(
                        filename=note_path.name,
                        source_reference=parsed.source_reference,
                        status="imported",
                        candidate_id=candidate.id,
                        message=(
                            "O candidato foi criado, mas a nota "
                            f"não pôde ser movida: {exc}"
                        ),
                    )
                )

                imported += 1
                continue

            imported += 1

            items.append(
                InboxImportItem(
                    filename=note_path.name,
                    source_reference=parsed.source_reference,
                    status="imported",
                    candidate_id=candidate.id,
                    message="Nota importada com sucesso.",
                )
            )

        except (
            InboxNoteError,
            ValueError,
        ) as exc:
            db.rollback()
            errors += 1

            items.append(
                InboxImportItem(
                    filename=note_path.name,
                    source_reference=note_path.name,
                    status="error",
                    message=str(exc),
                )
            )

        except SQLAlchemyError as exc:
            db.rollback()
            errors += 1

            items.append(
                InboxImportItem(
                    filename=note_path.name,
                    source_reference=note_path.name,
                    status="error",
                    message=(
                        "Não foi possível registrar o candidato "
                        "no banco de dados."
                    ),
                )
            )

        except Exception as exc:
            db.rollback()
            errors += 1

            items.append(
                InboxImportItem(
                    filename=note_path.name,
                    source_reference=note_path.name,
                    status="error",
                    message=f"Erro inesperado: {exc}",
                )
            )

    return InboxScanResult(
        scanned=len(notes),
        imported=imported,
        duplicates=duplicates,
        errors=errors,
        items=items,
    )

TWITCH_LEARNING_PREFIXES = (
    "!aprender ",
    "!registrar ",
    "!learn ",
)


def observe_twitch_message(
    db: Session,
    data: TwitchObservationRequest,
) -> TwitchObservationResult:
    raw_message = data.message.strip()
    normalized_message = raw_message.lower()

    matched_prefix = next(
        (
            prefix
            for prefix in TWITCH_LEARNING_PREFIXES
            if normalized_message.startswith(prefix)
        ),
        None,
    )

    if matched_prefix is None:
        return TwitchObservationResult(
            accepted=False,
            message=(
                "A mensagem não possui um gatilho "
                "de aprendizado reconhecido."
            ),
        )

    candidate_content = raw_message[
        len(matched_prefix):
    ].strip()

    if len(candidate_content) < 10:
        return TwitchObservationResult(
            accepted=False,
            message=(
                "O conteúdo informado é curto demais "
                "para virar candidato."
            ),
        )

    fingerprint_source = (
        f"{data.channel.lower()}|"
        f"{data.username.lower()}|"
        f"{candidate_content.lower()}"
    )

    fingerprint = hashlib.sha256(
        fingerprint_source.encode("utf-8"),
    ).hexdigest()[:24]

    source_reference = (
        f"twitch:{data.channel.lower()}:{fingerprint}"
    )

    existing_candidate = get_candidate_by_source(
        db=db,
        source_type="twitch_chat",
        source_reference=source_reference,
    )

    if existing_candidate is not None:
        return TwitchObservationResult(
            accepted=False,
            candidate_id=existing_candidate.id,
            message="Essa observação já foi registrada.",
        )

    try:
        candidate = create_candidate(
            db=db,
            data=KnowledgeCandidateCreate(
                subject=candidate_content[:255],
                content=candidate_content,
                category="language",
                source_type="twitch_chat",
                source_reference=source_reference,
                confidence=0.35,
                details={
                    "origin": "twitch_chat",
                    "channel": data.channel,
                    "username": data.username,
                    "raw_message": raw_message,
                    "trigger": matched_prefix.strip(),
                },
            ),
        )

        db.commit()
        db.refresh(candidate)

        return TwitchObservationResult(
            accepted=True,
            candidate_id=candidate.id,
            message="A observação foi registrada como candidata.",
        )

    except SQLAlchemyError as exc:
        db.rollback()

        raise LibraryPersistenceError(
            "Não foi possível registrar a observação da Twitch.",
        ) from exc