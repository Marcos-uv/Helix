import asyncio
import unittest
from unittest.mock import patch, AsyncMock
from types import SimpleNamespace
from backend.ai.gpt_provider import GPTProvider
from backend.schemas.chat_schema import ChatRequest, TTSRequest
from backend.modules.chat.latency import mark, measured_chat
from backend.core.tts_edge import generate_tts_audio
from backend.core.config import ProviderSettings


class LatencyTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        config = ProviderSettings(
            _env_file=None,
            openai_api_key="test-key",
            helix_gpt5_mini_reasoning_effort="low"
        )

        config_patch = patch(
            "backend.ai.gpt_provider.ProviderSettings",
            return_value=config
        )

        config_patch.start()
        self.addCleanup(config_patch.stop)
    async def test_request_id_is_preserved_for_audio_correlation(self):
        @measured_chat
        async def chat(request):
            return {}

        request = ChatRequest(message="Teste", request_id="1234567890abcdef")
        result = await chat(request)
        self.assertEqual(result["timings"]["request_id"], request.request_id)
        self.assertEqual(TTSRequest(text="Teste").chunk_index, None)

    async def test_gpt_stream_records_usage_and_closes_connection(self):
        usage = SimpleNamespace(prompt_tokens=100, completion_tokens=20,
                                completion_tokens_details=SimpleNamespace(reasoning_tokens=10),
                                prompt_tokens_details=SimpleNamespace(cached_tokens=50))

        class Stream:
            close = AsyncMock()

            def __aiter__(self):
                async def events():
                    yield SimpleNamespace(usage=None, choices=[SimpleNamespace(delta=SimpleNamespace(content="Olá"))])
                    yield SimpleNamespace(usage=usage, choices=[])
                return events()

        client = SimpleNamespace(close=AsyncMock(), chat=SimpleNamespace(completions=SimpleNamespace(create=AsyncMock(return_value=Stream()))))
        with patch("backend.ai.gpt_provider.AsyncOpenAI", return_value=client):
            provider = GPTProvider()
            @measured_chat
            async def chat():
                text = "".join([chunk async for chunk in provider.generate_stream([
                    {"role": "system", "content": "Persona"},
                    {"role": "user", "content": "Teste"},
                ])])
                return {"response": text}
            result = await chat()
        self.assertEqual(result["response"], "Olá")
        self.assertEqual(result["timings"]["reasoning_tokens"], 10)
        self.assertEqual(result["timings"]["context_chars"], 12)
        self.assertIn("provider_first_token_ms", result["timings"])
        self.assertEqual(client.chat.completions.create.call_args.kwargs["reasoning_effort"], "low")
        client.close.assert_awaited_once()
        Stream.close.assert_awaited_once()

    async def test_other_models_do_not_receive_gpt5_mini_setting(self):
        with patch("backend.ai.gpt_provider.AsyncOpenAI"):
            provider = GPTProvider()
        self.assertNotIn("reasoning_effort", provider._parameters([], "gpt-4.1-mini"))

    async def test_failed_provider_call_closes_connection(self):
        client = SimpleNamespace(close=AsyncMock(), chat=SimpleNamespace(completions=SimpleNamespace(create=AsyncMock(side_effect=RuntimeError("offline")))))
        with patch("backend.ai.gpt_provider.AsyncOpenAI", return_value=client):
            provider = GPTProvider()
            with self.assertRaises(RuntimeError):
                await provider.generate([])
        client.close.assert_awaited_once()

    async def test_concurrent_requests_are_isolated(self):
        @measured_chat
        async def chat():
            mark("first_token_ms")
            await asyncio.sleep(0)
            return {}

        a, b = await asyncio.gather(chat(), chat())
        self.assertNotEqual(a["timings"]["request_id"], b["timings"]["request_id"])
        self.assertGreaterEqual(a["timings"]["total_ms"], a["timings"]["first_token_ms"])

    async def test_audio_requests_use_distinct_files(self):
        async def save(_, path):
            await asyncio.sleep(0)

        with patch("edge_tts.Communicate.save", save):
            paths = await asyncio.gather(generate_tts_audio("Primeira"), generate_tts_audio("Segunda"))
        try:
            self.assertNotEqual(paths[0], paths[1])
        finally:
            for path in paths:
                path.unlink(missing_ok=True)

    async def test_failed_synthesis_removes_file(self):
        seen = []

        async def save(_, path):
            seen.append(path)
            raise RuntimeError("offline")

        with patch("edge_tts.Communicate.save", save):
            with self.assertRaises(RuntimeError):
                await generate_tts_audio("Teste")
        from pathlib import Path
        self.assertFalse(Path(seen[0]).exists())


if __name__ == "__main__":
    unittest.main()
