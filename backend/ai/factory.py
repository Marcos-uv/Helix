from backend.core.settings import get_settings


def get_default_provider_name() -> str:
    """Resolve the shared backend choice without creating an API client."""
    return get_settings().provider


def get_provider(provider_name: str | None = None):
    """
    Provider enabled.

    - openai / gpt
    - ollama / local
    - auto / None

    A seleção automática respeita as preferências centralizadas.
    """

    selected = (provider_name or "auto").strip().lower()

    if selected in {"openai", "gpt"}:
        from backend.ai.gpt_provider import GPTProvider
        return GPTProvider()

    if selected in {"ollama", "local"}:
        from backend.ai.ollama_provider import OllamaProvider
        return OllamaProvider()

    if get_default_provider_name() == "openai":
        from backend.ai.gpt_provider import GPTProvider
        return GPTProvider()

    from backend.ai.ollama_provider import OllamaProvider
    return OllamaProvider()