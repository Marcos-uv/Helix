from __future__ import annotations

from datetime import datetime, timedelta, time

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.core.database import ChatHistory
from backend.modules.chat.chat_request_utils import get_selected_provider


def is_temporal_history_question(message: str) -> bool:
    text = message.lower().strip()

    keywords = [
        "o que falamos ontem",
        "o que conversamos ontem",
        "o que fizemos ontem",
        "resume ontem",
        "resuma ontem",
        "resumo de ontem",
        "nossa conversa de ontem",
        "conversa de ontem",
        "ontem",

        "o que falamos hoje",
        "o que conversamos hoje",
        "o que fizemos hoje",
        "resume hoje",
        "resuma hoje",
        "resumo de hoje",
        "nossa conversa de hoje",
        "conversa de hoje",

        "onde paramos",
        "em que paramos",
        "qual foi o último passo",
        "qual foi o ultimo passo",
        "o que fizemos por último",
        "o que fizemos por ultimo",
    ]

    return any(keyword in text for keyword in keywords)


def get_temporal_period_from_message(message: str) -> tuple[datetime, datetime, str]:
    text = message.lower().strip()
    now = datetime.now()

    if "ontem" in text:
        yesterday = now.date() - timedelta(days=1)
        start = datetime.combine(yesterday, time.min)
        end = datetime.combine(yesterday, time.max)

        return start, end, "ontem"

    if "hoje" in text:
        today = now.date()
        start = datetime.combine(today, time.min)
        end = datetime.combine(today, time.max)

        return start, end, "hoje"

    start = now - timedelta(hours=24)
    end = now

    return start, end, "Últimas 24 horas"


def load_history_between_dates(
    db: Session,
    user_id: int,
    start: datetime,
    end: datetime,
    limit: int = 80,
) -> list[ChatHistory]:
    try:
        return (
            db.query(ChatHistory)
            .filter(ChatHistory.user_id == user_id)
            .filter(ChatHistory.timestamp >= start)
            .filter(ChatHistory.timestamp <= end)
            .order_by(ChatHistory.timestamp.asc())
            .limit(limit)
            .all()
        )

    except SQLAlchemyError as exc:
        print(f"Banco indisponível ao buscar histórico temporal: {exc}")
        db.rollback()
        return []


async def build_temporal_history_response(
    request,
    db: Session,
    user_id: int,
) -> str:
    start, end, label = get_temporal_period_from_message(request.message)

    history = load_history_between_dates(
        db=db,
        user_id=user_id,
        start=start,
        end=end,
    )

    if not history:
        return (
            f"Eu procurei no histórico de {label}, mas não encontrei registros salvos. "
            "Ou a conversa não foi registrada, ou esse período ficou vazio no Postgres."
        )

    conversation_text = ""

    for item in history:
        conversation_text += f"Usuário: {item.user_message}\n"
        conversation_text += f"Helix: {item.ai_response}\n\n"

    messages = [
        {
            "role": "system",
            "content": (
                "Você é Helix. Resuma o histórico de conversa abaixo em português do Brasil. "
                "Seja direto, útil e organize em tópicos. "
                "Inclua decisões, problemas resolvidos, pendências e próximos passos quando existirem. "
                "Não diga que não tem acesso ao histórico, porque o histórico foi fornecido abaixo."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Período solicitado: {label}\n\n"
                f"Histórico encontrado:\n\n{conversation_text}"
            ),
        },
    ]

    provider = get_selected_provider(request)

    summary = await provider.generate(
        messages,
        model=request.model,
        temperature=0.2,
        top_p=0.9,
        num_predict=min(request.num_predict, 900),
    )

    return summary.strip()