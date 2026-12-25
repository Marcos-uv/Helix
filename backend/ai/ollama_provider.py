from backend.ai.ollama_client import (
    generate_response,
    stream_response,
)
from backend.ai.provider import AIProvider
from backend.core.settings import get_settings


def resolve_ollama_model(model) -> str:
    value = str(model or "").strip()

    if not value or value.lower() in {"auto", "default"}:
        return get_settings().ollama_model

    if value.lower().startswith("gpt-"):
        return get_settings().ollama_model

    return value


class OllamaProvider(AIProvider):

    @staticmethod
    def _build_options(kwargs) -> dict:
        return {
            "temperature": kwargs.get("temperature", 0.7),
            "top_p": kwargs.get("top_p", 0.9),
            "num_predict": kwargs.get("num_predict", 2048),
        }

    async def generate(self, messages, **kwargs):
        model = resolve_ollama_model(kwargs.get("model"))
        options = self._build_options(kwargs)

        return await generate_response(
            messages,
            model=model,
            options=options,
        )

    async def generate_stream(self, messages, **kwargs):
        model = resolve_ollama_model(kwargs.get("model"))
        options = self._build_options(kwargs)

        async for chunk in stream_response(
            messages,
            model=model,
            options=options,
        ):
            yield chunk