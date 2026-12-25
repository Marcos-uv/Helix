from backend.core.settings import get_settings


def get_default_provider_name() -> str:
    return get_settings().provider


def get_provider(provider_name: str | None = None):
    selected = (provider_name or "auto").strip().lower()

    if selected in {"openai", "gpt"}:
        selected = "openai"

    elif selected in {"ollama", "local"}:
        selected = "ollama"

    else:
        selected = get_default_provider_name()

    if selected == "openai":
        from backend.ai.gpt_provider import GPTProvider

        return GPTProvider()

    from backend.ai.ollama_provider import OllamaProvider

    return OllamaProvider()