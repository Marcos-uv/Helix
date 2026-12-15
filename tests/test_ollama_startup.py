import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import requests

from backend.ai.factory import get_default_provider_name
from scripts import ollama_startup as startup


class OllamaStartupTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = patch("backend.core.settings.ROOT", Path(self.directory.name))
        self.path = patch("backend.core.settings.SETTINGS_PATH", Path(self.directory.name) / "settings.json")
        self.root.start()
        self.path.start()

    def tearDown(self):
        self.path.stop()
        self.root.stop()
        self.directory.cleanup()

    def session(self, models=None, result=None):
        session = Mock()
        session.get.return_value.json.return_value = {"models": models or [{"name": "qwen3.5:9b"}]}
        session.post.return_value.json.return_value = result if result is not None else {"done": True, "load_duration": 1000000}
        context = Mock()
        context.__enter__ = Mock(return_value=session)
        context.__exit__ = Mock(return_value=False)
        return context, session

    def test_central_provider_respects_false_even_with_an_api_key(self):
            with patch.dict(os.environ, {"USE_GPT": "false", "OPENAI_API_KEY": "test-key"}, clear=True):
                self.assertEqual(get_default_provider_name(), "ollama")

    def test_central_provider_supports_legacy_and_default_selection(self):
        for values, expected in [
            ({"USE_GPT": "true"}, "openai"),
            ({"USER_GPT": "false"}, "ollama"),
            ({"OPENAI_API_KEY": "test-key"}, "openai"),
            ({}, "ollama")
        ]:
            with self.subTest(values=values), patch.dict(
                os.environ, values, clear=True
            ):
                self.assertEqual(
                    get_default_provider_name(),
                    expected
                )

    def test_gpt_does_not_start_server_or_load_model(self):
        with patch.object(startup, "get_default_provider_name", return_value="openai"), patch.object(startup.requests, "Session") as session, patch.object(startup, "start_server") as start:
            self.assertEqual(startup.prepare_selected_model(), {"provider": "openai"})
        session.assert_not_called()
        start.assert_not_called()

    def test_reuses_existing_server_and_preloads_without_generating_text(self):
        context, session = self.session()
        with patch.object(startup, "get_default_provider_name", return_value="ollama"), patch.object(startup.requests, "Session", return_value=context), patch.object(startup, "server_ready", return_value=True), patch.object(startup, "start_server") as start:
            result = startup.prepare_selected_model()
        start.assert_not_called()
        body = session.post.call_args.kwargs["json"]
        self.assertEqual(body["prompt"], "")
        self.assertFalse(body["stream"])
        self.assertEqual(body["model"], "qwen3.5:9b")
        self.assertFalse(result["server_started"])
        self.assertEqual(result["load_ms"], 1)
        self.assertFalse(session.trust_env)

    def test_starts_only_when_unavailable_and_waits_for_server(self):
        context, _ = self.session()
        process = Mock()
        process.poll.return_value = None
        with patch.object(startup, "get_default_provider_name", return_value="ollama"), patch.object(startup.requests, "Session", return_value=context), patch.object(startup, "server_ready", side_effect=[False, False, True]), patch.object(startup, "start_server", return_value=process) as start, patch.object(startup.time, "sleep"):
            result = startup.prepare_selected_model()
        start.assert_called_once()
        self.assertTrue(result["server_started"])

    def test_missing_model_does_not_download_or_warm_up(self):
        context, session = self.session(models=[{"name": "another-model:latest"}])
        with patch.object(startup, "get_default_provider_name", return_value="ollama"), patch.object(startup.requests, "Session", return_value=context), patch.object(startup, "server_ready", return_value=True):
            with self.assertRaisesRegex(RuntimeError, "não está instalado"):
                startup.prepare_selected_model()
        session.post.assert_not_called()

    def test_warmup_timeout_prevents_ready_state(self):
        context, session = self.session()
        session.post.side_effect = requests.Timeout()
        with patch.object(startup, "get_default_provider_name", return_value="ollama"), patch.object(startup.requests, "Session", return_value=context), patch.object(startup, "server_ready", return_value=True):
            with self.assertRaisesRegex(RuntimeError, "excedeu o prazo"):
                startup.prepare_selected_model()

    def test_preload_must_confirm_completion(self):
        context, _ = self.session(result={"done": False})
        with patch.object(startup, "get_default_provider_name", return_value="ollama"), patch.object(startup.requests, "Session", return_value=context), patch.object(startup, "server_ready", return_value=True):
            with self.assertRaisesRegex(RuntimeError, "não confirmou"):
                startup.prepare_selected_model()
