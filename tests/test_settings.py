from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI, HTTPException
import httpx

from backend.api import settings_routes
from backend.core import settings
from backend.core.runtime_state import set_muted
from backend.schemas.chat_schema import ChatRequest


class SettingsTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        (self.root / ".env").write_text("USE_GPT=false\nOPENAI_API_KEY=keep-this-secret\n", encoding="utf-8")
        self.patches = [patch.object(settings, "ROOT", self.root),
                        patch.object(settings, "SETTINGS_PATH", self.root / "data" / "settings.json"),
                        patch.dict("os.environ", {}, clear=True)]
        for item in self.patches:
            item.start()
        self.app = FastAPI()
        self.app.include_router(settings_routes.router)
        set_muted(False)

    def tearDown(self):
        set_muted(False)
        for item in reversed(self.patches):
            item.stop()
        self.directory.cleanup()

    def client(self, host="127.0.0.1"):
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app, client=(host, 123)), base_url="http://127.0.0.1:8001")

    async def test_initial_values_follow_env_and_never_return_keys(self):
        async with self.client() as client:
            response = await client.get("/admin/settings")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["provider"], "ollama")
        self.assertEqual(response.json()["active_model"], "qwen3.5:9b")
        self.assertNotIn("keep-this-secret", response.text)

    async def test_saved_choice_is_shared_persistent_and_does_not_modify_env(self):
        original_env = (self.root / ".env").read_bytes()
        draft = settings.HelixSettings(provider="openai", openai_model="gpt-5-mini", muted=True)
        with patch.object(settings_routes, "validate_connection", new=AsyncMock()) as validate:
            async with self.client() as client:
                result = await client.post("/admin/settings", json=draft.model_dump())
                fetched = await client.get("/admin/settings")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(fetched.json()["provider"], "openai")
        self.assertTrue(fetched.json()["muted"])
        validate.assert_awaited_once()
        self.assertEqual((self.root / ".env").read_bytes(), original_env)
        self.assertEqual(settings.get_settings().provider, "openai")

    async def test_failed_preparation_does_not_commit_new_choice(self):
        with patch.object(settings_routes, "validate_connection", new=AsyncMock(side_effect=HTTPException(503, "Modelo indisponível"))):
            async with self.client() as client:
                response = await client.post("/admin/settings", json=settings.HelixSettings(provider="openai").model_dump())
        self.assertEqual(response.status_code, 503)
        self.assertEqual(settings.get_settings().provider, "ollama")
        self.assertFalse(settings.SETTINGS_PATH.exists())

    async def test_connection_test_does_not_change_configuration(self):
        with patch.object(settings_routes, "validate_connection", new=AsyncMock(return_value="Conectado")):
            async with self.client() as client:
                response = await client.post("/admin/settings/test", json=settings.HelixSettings(provider="openai").model_dump())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(settings.get_settings().provider, "ollama")

    async def test_pause_only_does_not_contact_model_provider(self):
        draft = settings.get_settings().model_copy(update={"muted": True})
        with patch.object(settings_routes, "validate_connection", new=AsyncMock()) as validate:
            async with self.client() as client:
                response = await client.post("/admin/settings", json=draft.model_dump())
        self.assertEqual(response.status_code, 200)
        validate.assert_not_called()

    async def test_requests_take_central_choice_and_keep_snapshot(self):
        request = ChatRequest(message="Oi", provider="openai", model="outro-modelo", source="twitch", context_mode="public_chat")
        settings.apply_chat_settings(request)
        self.assertEqual((request.provider, request.model), ("ollama", "qwen3.5:9b"))
        settings.save_settings(settings.HelixSettings(provider="openai"))
        self.assertEqual((request.provider, request.model), ("ollama", "qwen3.5:9b"))
        next_request = ChatRequest(message="Oi")
        settings.apply_chat_settings(next_request)
        self.assertEqual((next_request.provider, next_request.model), ("openai", "gpt-5-mini"))

    async def test_failed_file_replace_keeps_previous_settings(self):
        initial = settings.HelixSettings(provider="ollama")
        settings.save_settings(initial)
        with patch.object(settings.os, "replace", side_effect=OSError("disk unavailable")):
            with self.assertRaises(OSError):
                settings.save_settings(settings.HelixSettings(provider="openai"))
        self.assertEqual(settings.get_settings(), initial)
        self.assertEqual(len(list(settings.SETTINGS_PATH.parent.iterdir())), 1)

    async def test_settings_reject_remote_requests_and_external_origins(self):
        async with self.client("192.168.0.4") as client:
            self.assertEqual((await client.get("/admin/settings")).status_code, 403)
        async with self.client() as client:
            response = await client.post("/admin/settings", headers={"Origin": "https://example.com"}, json=settings.HelixSettings().model_dump())
            self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
