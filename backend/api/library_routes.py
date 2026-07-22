from __future__ import annotations

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status as http_status,
)
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.modules.library.schemas import (
    CandidateApprovalRequest,
    CandidateRejectionRequest,
    CandidateStatus,
    InboxScanResult,
    KnowledgeCandidateCreate,
    KnowledgeCandidateRead,
    KnowledgeCandidateUpdate,
    LibraryEntryRead,
    LibraryEntryStatus,
    LibraryEntryUpdate,
    TwitchObservationRequest,
    TwitchObservationResult,
)
from backend.modules.library.service import (
    CandidateNotFoundError,
    InvalidCandidateStateError,
    InvalidLibraryEntryStateError,
    LibraryEntryNotFoundError,
    LibraryPersistenceError,
    LibraryServiceError,
    approve_candidate,
    fetch_candidate,
    fetch_library_entry,
    publish_library_entry,
    register_candidate,
    reject_candidate,
    revise_candidate,
    revise_library_entry,
    scan_obsidian_inbox,
    search_candidates,
    search_library_entries,
    observe_twitch_message,
)


router = APIRouter(
    prefix="/library",
    tags=["Library"],
)


def service_error_to_http(
    exc: LibraryServiceError,
) -> HTTPException:
    if isinstance(
        exc,
        (
            CandidateNotFoundError,
            LibraryEntryNotFoundError,
        ),
    ):
        return HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    if isinstance(
        exc,
        (
            InvalidCandidateStateError,
            InvalidLibraryEntryStateError,
        ),
    ):
        return HTTPException(
            status_code=http_status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    if isinstance(
        exc,
        LibraryPersistenceError,
    ):
        return HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )

    return HTTPException(
        status_code=http_status.HTTP_400_BAD_REQUEST,
        detail=str(exc),
    )


# -------------------------------------------------------------------
# Candidates
# -------------------------------------------------------------------

@router.post(
    "/candidates",
    response_model=KnowledgeCandidateRead,
    status_code=http_status.HTTP_201_CREATED,
)
def create_candidate_route(
    request: KnowledgeCandidateCreate,
    db: Session = Depends(get_db),
):
    try:
        return register_candidate(
            db=db,
            data=request,
        )

    except LibraryServiceError as exc:
        raise service_error_to_http(exc) from exc


@router.get(
    "/candidates",
    response_model=list[KnowledgeCandidateRead],
)
def list_candidates_route(
    candidate_status: CandidateStatus | None = Query(
        default=None,
        alias="status",
    ),
    category: str | None = None,
    source_type: str | None = None,
    limit: int = Query(
        default=50,
        ge=1,
        le=200,
    ),
    offset: int = Query(
        default=0,
        ge=0,
    ),
    db: Session = Depends(get_db),
):
    return search_candidates(
        db=db,
        status=candidate_status,
        category=category,
        source_type=source_type,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/candidates/{candidate_id}",
    response_model=KnowledgeCandidateRead,
)
def get_candidate_route(
    candidate_id: int,
    db: Session = Depends(get_db),
):
    try:
        return fetch_candidate(
            db=db,
            candidate_id=candidate_id,
        )

    except LibraryServiceError as exc:
        raise service_error_to_http(exc) from exc


@router.patch(
    "/candidates/{candidate_id}",
    response_model=KnowledgeCandidateRead,
)
def update_candidate_route(
    candidate_id: int,
    request: KnowledgeCandidateUpdate,
    db: Session = Depends(get_db),
):
    if not request.model_fields_set:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail="Nenhuma alteração foi informada.",
        )

    try:
        return revise_candidate(
            db=db,
            candidate_id=candidate_id,
            data=request,
        )

    except LibraryServiceError as exc:
        raise service_error_to_http(exc) from exc


@router.post(
    "/candidates/{candidate_id}/approve",
    response_model=LibraryEntryRead,
)
def approve_candidate_route(
    candidate_id: int,
    request: CandidateApprovalRequest,
    db: Session = Depends(get_db),
):
    try:
        return approve_candidate(
            db=db,
            candidate_id=candidate_id,
            data=request,
        )

    except LibraryServiceError as exc:
        raise service_error_to_http(exc) from exc


@router.post(
    "/candidates/{candidate_id}/reject",
    response_model=KnowledgeCandidateRead,
)
def reject_candidate_route(
    candidate_id: int,
    request: CandidateRejectionRequest,
    db: Session = Depends(get_db),
):
    try:
        return reject_candidate(
            db=db,
            candidate_id=candidate_id,
            reason=request.reason,
        )

    except LibraryServiceError as exc:
        raise service_error_to_http(exc) from exc


# -------------------------------------------------------------------
# Library entries
# -------------------------------------------------------------------

@router.get(
    "/entries",
    response_model=list[LibraryEntryRead],
)
def list_entries_route(
    entry_status: LibraryEntryStatus | None = Query(
        default=None,
        alias="status",
    ),
    category: str | None = None,
    limit: int = Query(
        default=50,
        ge=1,
        le=200,
    ),
    offset: int = Query(
        default=0,
        ge=0,
    ),
    db: Session = Depends(get_db),
):
    return search_library_entries(
        db=db,
        status=entry_status,
        category=category,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/entries/{entry_id}",
    response_model=LibraryEntryRead,
)
def get_entry_route(
    entry_id: int,
    db: Session = Depends(get_db),
):
    try:
        return fetch_library_entry(
            db=db,
            entry_id=entry_id,
        )

    except LibraryServiceError as exc:
        raise service_error_to_http(exc) from exc


@router.patch(
    "/entries/{entry_id}",
    response_model=LibraryEntryRead,
)
def update_entry_route(
    entry_id: int,
    request: LibraryEntryUpdate,
    db: Session = Depends(get_db),
):
    if not request.model_fields_set:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail="Nenhuma alteração foi informada.",
        )

    try:
        return revise_library_entry(
            db=db,
            entry_id=entry_id,
            data=request,
        )

    except LibraryServiceError as exc:
        raise service_error_to_http(exc) from exc


@router.post(
    "/entries/{entry_id}/publish",
    response_model=LibraryEntryRead,
)
def publish_entry_route(
    entry_id: int,
    db: Session = Depends(get_db),
):
    try:
        return publish_library_entry(
            db=db,
            entry_id=entry_id,
        )

    except LibraryServiceError as exc:
        raise service_error_to_http(exc) from exc


# -------------------------------------------------------------------
# Obsidian Inbox
# -------------------------------------------------------------------

@router.post(
    "/inbox/scan",
    response_model=InboxScanResult,
)
def scan_inbox_route(
    db: Session = Depends(get_db),
):
    try:
        return scan_obsidian_inbox(
            db=db,
        )

    except LibraryServiceError as exc:
        raise service_error_to_http(exc) from exc

@router.post(
    "/twitch/observe",
    response_model=TwitchObservationResult,
)
def observe_twitch_route(
    request: TwitchObservationRequest,
    db: Session = Depends(get_db),
):
    try:
        return observe_twitch_message(
            db=db,
            data=request,
        )

    except LibraryServiceError as exc:
        raise service_error_to_http(exc) from exc