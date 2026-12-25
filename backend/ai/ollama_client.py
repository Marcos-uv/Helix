import json
import httpx

from backend.modules.chat.latency import record
from backend.core.config import ProviderSettings


OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

OLLAMA_TIMEOUT = httpx.Timeout(
    connect=10.0,
    read=180.0,
    write=30.0,
    pool=10.0,
)


def record_usage(data, model):
    record(
        provider="ollama",
        model=model,
        input_tokens=data.get("prompt_eval_count", 0),
        output_tokens=data.get("eval_count", 0),
        load_ms=round(
            data.get("load_duration", 0) / 1e6,
            1,
        ),
    )


async def generate_response(
    messages,
    model=str,
    options=None,
):
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "think": False,
        "keep_alive": ProviderSettings().ollama_keep_alive,
    }

    if options:
        payload["options"] = options

    try:
        async with httpx.AsyncClient(
            timeout=OLLAMA_TIMEOUT,
            trust_env=False,
        ) as client:

            response = await client.post(
                OLLAMA_URL,
                json=payload,
            )

            response.raise_for_status()

    except httpx.ConnectError as exc:
        raise RuntimeError(
            "Ollama não está rodando em http://127.0.0.1:11434. "
            "Inicie o Ollama ou configure OPENAI_API_KEY para usar GPT."
        ) from exc

    data = response.json()

    record_usage(data, model)

    return data.get("message", {}).get(
        "content",
        "Erro na resposta do Ollama",
    )


async def stream_response(
    messages,
    model=str,
    options=None,
):
    payload = {
        "model": model,
        "messages": messages,
        "stream": True,
        "think": False,
        "keep_alive": ProviderSettings().ollama_keep_alive,
    }

    if options:
        payload["options"] = options

    try:
        async with httpx.AsyncClient(
            timeout=OLLAMA_TIMEOUT,
            trust_env=False,
        ) as client:

            async with client.stream(
                "POST",
                OLLAMA_URL,
                json=payload,
            ) as response:

                response.raise_for_status()

                async for line in response.aiter_lines():
                    if not line:
                        continue

                    data = json.loads(line)

                    if data.get("done"):
                        record_usage(data, model)

                    content = data.get("message", {}).get("content")

                    if content:
                        yield content

    except httpx.ConnectError as exc:
        raise RuntimeError(
            "Ollama não está rodando em http://127.0.0.1:11434. "
            "Inicie o Ollama ou configure OPENAI_API_KEY para usar GPT."
        ) from exc