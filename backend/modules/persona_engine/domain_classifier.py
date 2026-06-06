from __future__ import annotations


TECHNICAL_KEYWORDS = [
    "python",
    "fastapi",
    "backend",
    "frontend",
    "javascript",
    "html",
    "css",
    "react",
    "django",
    "postgres",
    "postgresql",
    "sql",
    "banco de dados",
    "api",
    "endpoint",
    "rota",
    "import",
    "erro",
    "bug",
    "traceback",
    "arquitetura",
    "refactor",
    "refatorar",
    "git",
    "commit",
    "branch",
    "push",
    "pull",
    "merge",
    "hardware",
    "gpu",
    "cpu",
    "ram",
    "vram",
    "ssd",
    "hdd",
    "servidor",
    "ollama",
    "llm",
    "modelo local",
    "ia local",
    "fine-tuning",
    "finetuning",
    "lora",
    "rag",
    "treinar modelo",
    "treinar uma ia",
    "treinar um llm",
    "comando",
    "powershell",
    "terminal",
    "arquivo",
    "pasta",
    "apagar",
    "deletar",
    "executar",
    "instalar",
    "segurança",
]


STREAMING_KEYWORDS = [
    "live",
    "streaming",
    "streamer",
    "twitch",
    "youtube",
    "chat da live",
    "chat",
    "público",
    "publico",
    "co-host",
    "cohost",
    "reagir",
    "reagindo",
    "reaction",
    "vídeo",
    "video",
    "gameplay",
]


CASUAL_KEYWORDS = [
    "jogo",
    "anime",
    "filme",
    "série",
    "serie",
    "meme",
    "conversar",
    "ideia",
    "acho",
    "pensei",
    "curioso",
    "engraçado",
    "engracado",
]


def is_streaming_domain(user_message: str) -> bool:
    text = (user_message or "").lower()
    return any(keyword in text for keyword in STREAMING_KEYWORDS)


def is_technical_domain(user_message: str) -> bool:
    text = (user_message or "").lower()
    return any(keyword in text for keyword in TECHNICAL_KEYWORDS)


def is_casual_domain(user_message: str) -> bool:
    text = (user_message or "").lower()
    return any(keyword in text for keyword in CASUAL_KEYWORDS)


def classify_domain(user_message: str) -> str:
    if is_streaming_domain(user_message):
        return "streaming"

    if is_technical_domain(user_message):
        return "technical"

    if is_casual_domain(user_message):
        return "casual"

    return "general"