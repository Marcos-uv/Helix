from datetime import datetime
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Index,
)
from backend.core.config import InfrastructureSettings
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import (
    declarative_base,
    sessionmaker,
    relationship,
    Session,
)

from threading import Lock
from sqlalchemy.engine import Engine


_engine: Engine | None = None
_engine_lock = Lock()

_session_factory = sessionmaker(
    autocommit=False,
    autoflush=False,
)


def get_engine() -> Engine:
    global _engine

    with _engine_lock:
        if _engine is None:
            config = InfrastructureSettings()

            if config.database_url is None:
                raise RuntimeError(
                    "Configure DATABASE_URL no .env antes de iniciar a Helix."
                )

            _engine = create_engine(
                config.database_url.get_secret_value(),
                pool_pre_ping=True,
            )

        return _engine


def create_session() -> Session:
    return _session_factory(bind=get_engine())


def dispose_engine() -> None:
    global _engine

    with _engine_lock:
        if _engine is not None:
            _engine.dispose()
            _engine = None


Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), unique=True, index=True, nullable=False)
    role = Column(String(50), default="user")

    created_at = Column(DateTime, default=datetime.utcnow)

    chats = relationship(
        "ChatHistory",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    conversations = relationship(
        "Conversation",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    memories = relationship(
        "Memory",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    title = Column(String(180), default="Nova conversa", nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        index=True,
    )

    archived_at = Column(DateTime, nullable=True, index=True)

    context_mode = Column(String(50), default="private_chat", nullable=False, index=True)
    source = Column(String(50), default="chat", nullable=False, index=True)

    user = relationship(
        "User",
        back_populates="conversations",
    )

    messages = relationship(
        "ChatHistory",
        back_populates="conversation",
        cascade="all, delete-orphan",
    )


Index(
    "idx_conversations_user_updated",
    Conversation.user_id,
    Conversation.updated_at,
)


class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    conversation_id = Column(
        Integer,
        ForeignKey("conversations.id"),
        nullable=True,
        index=True,
    )

    user_message = Column(Text, nullable=False)
    ai_response = Column(Text, nullable=False)

    context_mode = Column(String(50), default="private_chat", nullable=False, index=True)
    source = Column(String(50), default="chat", nullable=False, index=True)

    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship(
        "User",
        back_populates="chats",
    )

    conversation = relationship(
        "Conversation",
        back_populates="messages",
    )


Index(
    "idx_chat_history_user_timestamp",
    ChatHistory.user_id,
    ChatHistory.timestamp,
)

Index(
    "idx_chat_history_conversation_timestamp",
    ChatHistory.conversation_id,
    ChatHistory.timestamp,
)


class Memory(Base):
    __tablename__ = "memories"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    owner_type = Column(String(50), default="user", index=True)
    # user, project, system

    category = Column(String(100), default="general", index=True)
    # general, technical_decision, preference, system_rule, project_goal

    content = Column(Text, nullable=False)

    importance = Column(Integer, default=3, index=True)
    # 1 = baixa
    # 3 = normal
    # 5 = muito importante

    source = Column(String(100), default="chat")
    # chat, manual, obsidian, system_scan, diagnostic

    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
    )

    last_used_at = Column(DateTime, nullable=True)

    user = relationship(
        "User",
        back_populates="memories",
    )


Index(
    "idx_memories_user_category",
    Memory.user_id,
    Memory.category,
)

Index(
    "idx_memories_owner_importance",
    Memory.owner_type,
    Memory.importance,
)


def get_or_create_user(db, name: str):
    clean_name = name.strip().lower()

    user = db.query(User).filter(User.name == clean_name).first()

    if user:
        return user

    try:
        user = User(name=clean_name)

        db.add(user)
        db.commit()
        db.refresh(user)

        return user

    except SQLAlchemyError as exc:
        db.rollback()
        print(f"Erro ao criar usuário: {exc}")
        raise

def generate_conversation_title(first_message: str | None) -> str:
    if not first_message:
        return "Nova conversa"

    text = first_message.strip().replace("\n", " ")

    while "  " in text:
        text = text.replace("  ", " ")

    text_lower = text.lower()

    prefixes_to_remove = [
        "me ajuda a ",
        "me ajude a ",
        "pode me ajudar a ",
        "pode me ajudar com ",
        "quero ",
        "eu quero ",
        "preciso ",
        "preciso de ajuda com ",
        "como eu faço para ",
        "como faço para ",
        "como fazer ",
        "me explica ",
        "explique ",
        "fala sobre ",
        "vamos ",
        "bora ",
    ]

    for prefix in prefixes_to_remove:
        if text_lower.startswith(prefix):
            text = text[len(prefix):].strip()
            break

    text = text.strip(" .,!?:;")

    if not text:
        return "Nova conversa"

    words = text.split()

    title_words = words[:7]
    title = " ".join(title_words)

    if len(title) > 70:
        title = title[:70].rstrip()

    if len(title) <= 2:
        return "Nova conversa"

    return title[0].upper() + title[1:]

def get_or_create_conversation(
    db,
    user_id: int,
    conversation_id: int | None = None,
    first_message: str | None = None,
    context_mode: str = "private_chat",
    source: str = "chat"
):
    if conversation_id:
        conversation = (
            db.query(Conversation)
            .filter(Conversation.id == conversation_id)
            .filter(Conversation.user_id == user_id)
            .first()
        )

        if conversation:
            return conversation

    title = generate_conversation_title(first_message)

    try:
        conversation = Conversation(
            user_id=user_id,
            title=title,
            context_mode=context_mode,
            source=source,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        db.add(conversation)
        db.commit()
        db.refresh(conversation)

        return conversation

    except SQLAlchemyError as exc:
        db.rollback()
        print(f"Erro ao criar conversa: {exc}")
        raise


def update_conversation_timestamp(db, conversation_id: int) -> None:
    try:
        conversation = (
            db.query(Conversation)
            .filter(Conversation.id == conversation_id)
            .first()
        )

        if not conversation:
            return

        conversation.updated_at = datetime.utcnow()

        db.commit()

    except SQLAlchemyError as exc:
        db.rollback()
        print(f"Erro ao atualizar conversa: {exc}")


def get_db():
    db = create_session()

    try:
        yield db

    finally:
        db.close()


def init_db() -> bool:
    try:
        Base.metadata.create_all(bind=get_engine())
        return True

    except SQLAlchemyError as exc:
        print(f"Banco indisponível: {exc}")
        return False
