import httpx
from openai import AsyncOpenAI
from backend.ai.provider import AIProvider


class GPTProvider(AIProvider):
    def __init__(self):
        self.client = AsyncOpenAI(
            http_client=httpx.AsyncClient(trust_env=False)
        )

    async def generate(self, messages, **kwargs):
        model = self._resolve_model(kwargs.get("model"))

        print(f"🤖 Modelo enviado para OpenAI: {model}")

        response = await self.client.chat.completions.create(
            model=model,
            messages=messages,
        )

        print(f"Modelo retornado pela OpenAI: {response.model}")

        return response.choices[0].message.content

    async def generate_stream(self, messages, **kwargs):
        model = self._resolve_model(kwargs.get("model"))

        print(f"Streaming enviado para OpenAI: {model}")

        stream = await self.client.chat.completions.create(
            model=model,
            messages=messages,
            stream=True,
        )

        async for event in stream:
            if not event.choices:
                continue

            content = event.choices[0].delta.content
            if content:
                yield content

    @staticmethod
    def _resolve_model(model) -> str:
        value = str(model or "").strip()

        if not value or value.lower() in {"auto", "default"}:
            return "gpt-5-mini"

        if value.lower().startswith(("llama", "qwen", "mistral", "gemma")):
            return "gpt-5-mini"

        return value
