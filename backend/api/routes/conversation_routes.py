from backend.core.config import get_identity_settings
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.core.database import (
    ChatHistory,
    Conversation,
    get_db,
    get_or_create_user,
)

router = APIRouter()


class RenameConversationRequest(BaseModel):
    title: str


@router.get("/conversations")
def list_conversations(
    user_name: str = Query(
        default_factory=lambda: get_identity_settings().helix_user_name
    ),
    space: Literal["private", "twitch"] | None = None,
    db: Session = Depends(get_db),
):
    user = get_or_create_user(db, user_name)

    try:
        query = db.query(Conversation).filter(
            Conversation.archived_at.is_(None)
        )

        if space == "twitch":
            # Compatibilidade: o listener antigo gravava as lives como
            # public_simulator. O espaço Twitch reúne ambos sem expor chats
            # privados de outros usuários.
            query = query.filter(
                Conversation.context_mode == "public_chat",
                Conversation.source.in_(["twitch", "public_simulator"]),
            )
        else:
            query = query.filter(Conversation.user_id == user.id)

            if space == "private":
                query = query.filter(
                    Conversation.context_mode != "public_chat"
                )

        conversations = (
            query
            .order_by(Conversation.updated_at.desc())
            .limit(50)
            .all()
        )

        return {
            "count": len(conversations),
            "conversations": [
                {
                    "id": item.id,
                    "title": item.title,
                    "context_mode": item.context_mode,
                    "source": item.source,
                    "legacy_public": (
                        item.context_mode == "public_chat"
                        and item.source == "public_simulator"
                    ),
                    "created_at": item.created_at.isoformat()
                    if item.created_at
                    else None,
                    "updated_at": item.updated_at.isoformat()
                    if item.updated_at
                    else None,
                }
                for item in conversations
            ],
        }

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao listar conversas: {exc}",
        )


@router.get("/conversations/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: int,
    user_name: str = Query(
        default_factory=lambda: get_identity_settings().helix_user_name
    ),
    space: Literal["private", "twitch"] | None = None,
    db: Session = Depends(get_db),
):
    user = get_or_create_user(db, user_name)

    try:
        query = (
            db.query(Conversation)
            .filter(Conversation.id == conversation_id)
            .filter(Conversation.archived_at.is_(None))
        )

        if space == "twitch":
            query = query.filter(
                Conversation.context_mode == "public_chat",
                Conversation.source.in_(["twitch", "public_simulator"]),
            )
        else:
            query = query.filter(Conversation.user_id == user.id)

            if space == "private":
                query = query.filter(
                    Conversation.context_mode != "public_chat"
                )

        conversation = query.first()

        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Conversa não encontrada.",
            )

        messages_query = (
            db.query(ChatHistory)
            .filter(ChatHistory.conversation_id == conversation.id)
        )

        if space != "twitch":
            messages_query = messages_query.filter(
                ChatHistory.user_id == user.id
            )

        messages = (
            messages_query
            .order_by(ChatHistory.timestamp.asc())
            .all()
        )

        return {
            "conversation": {
                "id": conversation.id,
                "title": conversation.title,
                "context_mode": conversation.context_mode,
                "source": conversation.source,
                "created_at": conversation.created_at.isoformat()
                if conversation.created_at
                else None,
                "updated_at": conversation.updated_at.isoformat()
                if conversation.updated_at
                else None,
            },
            "messages": [
                {
                    "id": item.id,
                    "user_message": item.user_message,
                    "ai_response": item.ai_response,
                    "timestamp": item.timestamp.isoformat()
                    if item.timestamp
                    else None,
                }
                for item in messages
            ],
        }

    except HTTPException:
        raise

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao carregar conversa: {exc}",
        )


@router.delete("/conversations/{conversation_id}")
def archive_conversation(
    conversation_id: int,
    user_name: str = Query(
        default_factory=lambda: get_identity_settings().helix_user_name
    ),
    db: Session = Depends(get_db),
):
    user = get_or_create_user(db, user_name)

    try:
        conversation = (
            db.query(Conversation)
            .filter(Conversation.id == conversation_id)
            .filter(Conversation.user_id == user.id)
            .first()
        )

        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Conversa não encontrada.",
            )

        conversation.archived_at = datetime.utcnow()
        conversation.updated_at = datetime.utcnow()

        db.commit()

        return {
            "status": "archived",
            "conversation_id": conversation_id,
        }

    except HTTPException:
        raise

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao arquivar conversa: {exc}",
        )


@router.patch("/conversations/{conversation_id}")
def rename_conversation(
    conversation_id: int,
    request: RenameConversationRequest,
    user_name: str = Query(
        default_factory=lambda: get_identity_settings().helix_user_name
    ),
    db: Session = Depends(get_db),
):
    user = get_or_create_user(db, user_name)

    clean_title = request.title.strip()

    if not clean_title:
        raise HTTPException(
            status_code=400,
            detail="O título não pode ficar vazio.",
        )

    if len(clean_title) > 180:
        clean_title = clean_title[:180]

    try:
        conversation = (
            db.query(Conversation)
            .filter(Conversation.id == conversation_id)
            .filter(Conversation.user_id == user.id)
            .filter(Conversation.archived_at.is_(None))
            .first()
        )

        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Conversa não encontrada.",
            )

        conversation.title = clean_title
        conversation.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(conversation)

        return {
            "status": "renamed",
            "conversation": {
                "id": conversation.id,
                "title": conversation.title,
                "created_at": conversation.created_at.isoformat()
                if conversation.created_at
                else None,
                "updated_at": conversation.updated_at.isoformat()
                if conversation.updated_at
                else None,
            },
        }

    except HTTPException:
        raise

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao renomear conversa: {exc}",
        )
