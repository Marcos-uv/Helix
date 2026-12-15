import logging
from backend.core.config import ProviderSettings
import httpx
from openai import AsyncOpenAI
from backend.ai.provider import AIProvider
from backend.modules.chat.latency import mark, record


logger = logging.getLogger(__name__)


class GPTProvider(AIProvider):
    def __init__(self):
        self.config = ProviderSettings()

        if self.config.openai_api_key is None:
            raise ValueError("Chave da OpenAI não configurada.")

        self.client = AsyncOpenAI(
            api_key=self.config.openai_api_key.get_secret_value(),
            http_client=httpx.AsyncClient(trust_env=False)
        )
    def _parameters(self, messages, model):
        parameters = {"model": model, "messages": messages}
        effort = None
        if model == "gpt-5-mini" or model.startswith("gpt-5-mini-"):
            effort = self.config.helix_gpt5_mini_reasoning_effort.strip().lower()
            if effort not in {"minimal", "low", "medium", "high"}:
                raise ValueError("HELIX_GPT5_MINI_REASONING_EFFORT deve ser minimal, low, medium ou high")
            parameters["reasoning_effort"] = effort
        record(
            provider="openai", model=model, reasoning_effort=effort,
            context_messages=len(messages),
            context_chars=sum(len(str(item.get("content", ""))) for item in messages),
            system_chars=sum(len(str(item.get("content", ""))) for item in messages if item.get("role") == "system"),
            history_messages=max(0, len(messages) - 2),
        )
        return parameters

    @staticmethod
    def _record_usage(usage):
        if usage is None:
            return
        details = getattr(usage, "completion_tokens_details", None)
        prompt_details = getattr(usage, "prompt_tokens_details", None)
        record(input_tokens=usage.prompt_tokens, output_tokens=usage.completion_tokens,
               reasoning_tokens=getattr(details, "reasoning_tokens", None),
               cached_input_tokens=getattr(prompt_details, "cached_tokens", None))

    async def generate(self, messages, **kwargs):
        model = self._resolve_model(kwargs.get("model"))

        logger.debug("Modelo enviado para OpenAI: %s", model)

        try:
            response = await self.client.chat.completions.create(**self._parameters(messages, model))
            self._record_usage(response.usage)
        finally:
            await self.client.close()

        logger.debug("Modelo retornado pela OpenAI: %s", response.model)

        return response.choices[0].message.content

    async def generate_stream(self, messages, **kwargs):
        model = self._resolve_model(kwargs.get("model"))

        logger.debug("Streaming enviado para OpenAI: %s", model)

        stream = None
        try:
            stream = await self.client.chat.completions.create(
                **self._parameters(messages, model),
                stream=True, stream_options={"include_usage": True},
            )
            mark("provider_headers_ms")
            async for event in stream:
                self._record_usage(event.usage)
                if not event.choices:
                    continue
                content = event.choices[0].delta.content
                if content:
                    mark("provider_first_token_ms")
                    yield content
        finally:
            try:
                if stream is not None:
                    await stream.close()
            finally:
                await self.client.close()

    @staticmethod
    def _resolve_model(model) -> str:
        value = str(model or "").strip()

        if not value or value.lower() in {"auto", "default"}:
            from backend.core.settings import get_settings
            return get_settings().openai_model

        if value.lower().startswith(("llama", "qwen", "mistral", "gemma")):
            from backend.core.settings import get_settings
            return get_settings().openai_model

        return value
