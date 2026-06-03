from fastapi import APIRouter, Depends, HTTPException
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
    user_name: str = "usuario",
    db: Session = Depends(get_db),
):
    user = get_or_create_user(db, user_name)

    try:
        conversations = (
            db.query(Conversation)
            .filter(Conversation.user_id == user.id)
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
    user_name: str = "usuario",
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

        messages = (
            db.query(ChatHistory)
            .filter(ChatHistory.conversation_id == conversation.id)
            .filter(ChatHistory.user_id == user.id)
            .order_by(ChatHistory.timestamp.asc())
            .all()
        )

        return {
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
def delete_conversation(
    conversation_id: int,
    user_name: str = "usuario",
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

        db.delete(conversation)
        db.commit()

        return {
            "status": "deleted",
            "conversation_id": conversation_id,
        }

    except HTTPException:
        raise

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao apagar conversa: {exc}",
        )
    
@router.patch("/conversations/{conversation_id}")
def rename_conversation(
    conversation_id: int,
    request: RenameConversationRequest,
    user_name: str = "usuario",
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
            .first()
        )

        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Conversa não encontrada.",
            )

        conversation.title = clean_title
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