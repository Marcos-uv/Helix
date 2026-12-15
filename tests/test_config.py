import os
import unittest
import logging
from unittest.mock import patch

from pydantic import ValidationError

from backend.core.config import InfrastructureSettings, ProviderSettings, PROJECT_ROOT, VoiceSettings, TwitchSettings, ENV_PATH, IdentitySettings
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.schemas.chat_schema import ChatRequest, get_identity_settings

from backend.modules.obsidian import log_writer
from backend.api.memory_routes import MemoryCreateRequest

from fastapi import FastAPI, Query
from fastapi.testclient import TestClient
from backend.api.routes import conversation_routes

from types import SimpleNamespace
from backend.modules.chat.chat_request_utils import get_request_user_name
from backend.services.personality_engine import build_personality_debug

from functools import lru_cache

from backend.core import logging_config

class BaseConfigTest(unittest.TestCase):

    def setUp(self):
        environment = patch.dict(os.environ, {}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)


class TestInfrastructureSettings(BaseConfigTest):

    def test_database_url_missing(self):
        settings = InfrastructureSettings(_env_file=None)

        self.assertIsNone(settings.database_url)

    def test_database_url_valid(self):
        settings = InfrastructureSettings(
            _env_file=None,
            database_url="postgresql://test:test@localhost/test"
        )

        self.assertIsNotNone(settings.database_url)

    def test_database_url_invalid(self):
        with self.assertRaises(ValidationError):
            InfrastructureSettings(
                _env_file=None,
                database_url="banana"
            )

    def test_database_url_empty(self):
        with self.assertRaises(ValidationError):
            InfrastructureSettings(
                _env_file=None,
                database_url=""
            )

    def test_database_url_whitespace(self):
        with self.assertRaises(ValidationError):
            InfrastructureSettings(
                _env_file=None,
                database_url="   "
            )

    def test_database_url_secret_masking(self):
        url = "postgresql://test:secret123@localhost/test"

        settings = InfrastructureSettings(
            _env_file=None,
            database_url=url
        )

        self.assertNotIn("secret123", repr(settings))
        self.assertEqual(settings.database_url.get_secret_value(), url)

    def test_default_port(self):
        settings = InfrastructureSettings(_env_file=None)

        self.assertEqual(settings.api_port, 8001)

    def test_env_file_overrides_default(self):
        with TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.write_text("API_PORT=9000", encoding="utf-8")

            settings = InfrastructureSettings(_env_file=env_file)

            self.assertEqual(settings.api_port, 9000)

    def test_environment_overrides_env_file(self):
        with TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.write_text("API_PORT=9000", encoding="utf-8")

            with patch.dict(os.environ, {"API_PORT": "9001"}):
                settings = InfrastructureSettings(_env_file=env_file)

                self.assertEqual(settings.api_port, 9001)

    def test_relative_project_path(self):
        settings = InfrastructureSettings(
            _env_file=None,
            helix_project_root="."
        )

        self.assertEqual(
            settings.helix_project_root,
            PROJECT_ROOT
        )

    def test_relative_obsidian_path(self):
        settings = InfrastructureSettings(
            _env_file=None,
            obsidian_root_path="vault"
        )

        self.assertEqual(
            settings.obsidian_root_path,
            PROJECT_ROOT / "vault"
        )

    def test_invalid_port(self):
        for port in (0, -1, 65536):
            with self.subTest(port=port):
                with self.assertRaises(ValidationError):
                    InfrastructureSettings(
                        _env_file=None,
                        api_port=port
                    )

    def test_independent_working_directory(self):
        original_directory = Path.cwd()

        with TemporaryDirectory() as directory:
            try:
                os.chdir(directory)

                settings = InfrastructureSettings(
                    _env_file=None,
                    helix_project_root="."
                )

                self.assertEqual(
                    settings.helix_project_root,
                    PROJECT_ROOT
                )

            finally:
                os.chdir(original_directory)

    def test_log_level_normalization(self):
        settings = InfrastructureSettings(
            _env_file=None,
            helix_log_level=" debug "
        )

        self.assertEqual(settings.helix_log_level, "DEBUG")

    def test_invalid_log_level(self):
        with self.assertRaises(ValidationError):
            InfrastructureSettings(
                _env_file=None,
                helix_log_level="banana"
            )

    def test_shared_configuration_policy(self):
        for settings_class in (
            InfrastructureSettings,
            ProviderSettings,
            VoiceSettings,
            TwitchSettings,
        ):
            with self.subTest(settings_class=settings_class.__name__):
                config = settings_class.model_config

                self.assertEqual(config["env_file"], ENV_PATH)
                self.assertEqual(config["extra"], "ignore")
                self.assertEqual(config["env_file_encoding"], "utf-8-sig")
                self.assertTrue(config["hide_input_in_errors"])

class TestProviderSettings(BaseConfigTest):

    def test_default_models(self):
        settings = ProviderSettings(_env_file=None)

        self.assertEqual(settings.openai_model, "gpt-5-mini")
        self.assertEqual(settings.ollama_model, "qwen3.5:9b")

    def test_missing_api_key(self):
        settings = ProviderSettings(_env_file=None)

        self.assertIsNone(settings.openai_api_key)

    def test_empty_api_key(self):
        settings = ProviderSettings(
            _env_file=None,
            openai_api_key=""
        )

        self.assertIsNone(settings.openai_api_key)

    def test_api_key_secret_masking(self):
        settings = ProviderSettings(
            _env_file=None,
            openai_api_key="fake-secret-key"
        )

        self.assertNotIn("fake-secret-key", repr(settings))

        self.assertEqual(
            settings.openai_api_key.get_secret_value(),
            "fake-secret-key"
        )

    def test_boolean_normalization(self):
        cases = {
            "sim": True,
            "nao": False,
            "não": False,
            "true": True,
            "false": False,
        }

        for value, expected in cases.items():
            with self.subTest(value=value):
                settings = ProviderSettings(
                    _env_file=None,
                    USE_GPT=value
                )

                self.assertEqual(settings.use_gpt, expected)

    def test_legacy_user_gpt(self):
        with patch.dict(os.environ, {"USER_GPT": "true"}):
            settings = ProviderSettings(_env_file=None)

            self.assertTrue(settings.use_gpt)

    def test_alias_source_precedence(self):
        with TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.write_text(
                "USE_GPT=false",
                encoding="utf-8"
            )

            with patch.dict(os.environ, {"USER_GPT": "true"}):
                settings = ProviderSettings(_env_file=env_file)

                self.assertTrue(settings.use_gpt)

    def test_invalid_boolean(self):
        with self.assertRaises(ValidationError):
            ProviderSettings(
                _env_file=None,
                USE_GPT="banana"
            )

class TestVoiceSettings(BaseConfigTest):

    def test_default_voice_settings(self):
        settings = VoiceSettings(_env_file=None)

        self.assertTrue(settings.edge_tts_enabled)
        self.assertTrue(settings.helix_tts_debug_audio)

        self.assertEqual(
            settings.openai_transcribe_model,
            "gpt-4o-mini-transcribe"
        )

    def test_disable_edge_tts(self):
        settings = VoiceSettings(
            _env_file=None,
            edge_tts_enabled="nao"
        )

        self.assertFalse(settings.edge_tts_enabled)

    def test_invalid_boolean(self):
        with self.assertRaises(ValidationError):
            VoiceSettings(
                _env_file=None,
                edge_tts_enabled="banana"
            )

class TestTwitchSettings(BaseConfigTest):

    def test_missing_token(self):
        settings = TwitchSettings(_env_file=None)

        self.assertIsNone(settings.twitch_bot_token)

    def test_empty_token(self):
        settings = TwitchSettings(
            _env_file=None,
            twitch_bot_token="   "
        )

        self.assertIsNone(settings.twitch_bot_token)

    def test_token_secret_masking(self):
        settings = TwitchSettings(
            _env_file=None,
            twitch_bot_token="fake-twitch-token"
        )

        self.assertNotIn(
            "fake-twitch-token",
            repr(settings)
        )

        self.assertEqual(
            settings.twitch_bot_token.get_secret_value(),
            "fake-twitch-token"
        )

    def test_default_observe_url(self):
        settings = TwitchSettings(_env_file=None)

        self.assertEqual(
            settings.helix_twitch_observe_url,
            "http://127.0.0.1:8001/library/twitch/observe"
        )


class TestIdentitySettings(BaseConfigTest):

    def test_default_user_name(self):
        settings = IdentitySettings(_env_file=None)

        self.assertEqual(settings.helix_user_name, "usuario")

    def test_empty_user_name(self):
        settings = IdentitySettings(
            _env_file=None,
            helix_user_name="   "
        )

        self.assertEqual(settings.helix_user_name, "usuario")

    def test_user_name_normalization(self):
        settings = IdentitySettings(
            _env_file=None,
            helix_user_name="  teste  "
        )

        self.assertEqual(settings.helix_user_name, "teste")

class TestIdentityConsumers(BaseConfigTest):

    def test_chat_request_uses_configured_identity(self):
        identity = IdentitySettings(
            _env_file=None,
            helix_user_name="usuario_teste"
        )

        with patch(
            "backend.schemas.chat_schema.get_identity_settings",
            return_value=identity
        ):
            request = ChatRequest(message="Teste")

            self.assertEqual(
                request.user_name,
                "usuario_teste"
            )

    def test_chat_request_preserves_explicit_identity(self):
        request = ChatRequest(
            message="Teste",
            user_name="visitante"
        )

        self.assertEqual(request.user_name, "visitante")

    def test_request_missing_user_name(self):
        identity = IdentitySettings(
            _env_file=None,
            helix_user_name="usuario_teste"
        )

        with patch(
            "backend.modules.chat.chat_request_utils.get_identity_settings",
            return_value=identity
        ):
            request = SimpleNamespace()

            self.assertEqual(
                get_request_user_name(request),
                "usuario_teste"
            )

    def test_request_empty_user_name(self):
        identity = IdentitySettings(
            _env_file=None,
            helix_user_name="usuario_teste"
        )

        with patch(
            "backend.modules.chat.chat_request_utils.get_identity_settings",
            return_value=identity
        ):
            for value in (None, "", "   "):
                with self.subTest(value=value):
                    request = SimpleNamespace(user_name=value)

                    self.assertEqual(
                        get_request_user_name(request),
                        "usuario_teste"
                    )

    def test_request_preserves_explicit_user_name(self):
        request = SimpleNamespace(user_name="  visitante  ")

        self.assertEqual(
            get_request_user_name(request),
            "visitante"
        )

    def test_identity_cache_reuses_instance(self):
        get_identity_settings.cache_clear()
        self.addCleanup(get_identity_settings.cache_clear)

        with patch.dict(os.environ, {"HELIX_USER_NAME": "teste"}):
            first = get_identity_settings()
            second = get_identity_settings()

            self.assertIs(first, second)

    def test_identity_cache_clear(self):
        get_identity_settings.cache_clear()
        self.addCleanup(get_identity_settings.cache_clear)

        with patch.dict(os.environ, {"HELIX_USER_NAME": "primeiro"}):
            first = get_identity_settings()

        with patch.dict(os.environ, {"HELIX_USER_NAME": "segundo"}):
            cached = get_identity_settings()

            self.assertIs(first, cached)

            get_identity_settings.cache_clear()

            updated = get_identity_settings()

            self.assertEqual(updated.helix_user_name, "segundo")
            self.assertIsNot(first, updated)

    def test_personality_uses_configured_identity(self):
        identity = IdentitySettings(
            _env_file=None,
            helix_user_name="usuario_teste"
        )

        with patch(
            "backend.services.personality_engine.get_identity_settings",
            return_value=identity
        ):
            result = build_personality_debug(
                user_message="Olá"
            )

            self.assertEqual(
                result["user_name"],
                "usuario_teste"
            )

    def test_personality_preserves_visitor_identity(self):
        identity = IdentitySettings(
            _env_file=None,
            helix_user_name="usuario_teste"
        )

        with patch(
            "backend.services.personality_engine.get_identity_settings",
            return_value=identity
        ):
            result = build_personality_debug(
                user_message="Olá",
                user_name="visitante"
            )

            self.assertEqual(
                result["user_name"],
                "visitante"
            )

    def test_obsidian_log_uses_configured_identity(self):
        identity = IdentitySettings(
            _env_file=None,
            helix_user_name="usuario_teste"
        )

        with (
            patch(
                "backend.core.obsidian_control.get_settings",
                return_value=SimpleNamespace(obsidian_enabled=True)
            ),
            patch.object(
                log_writer,
                "get_identity_settings",
                return_value=identity
            ),
            patch.object(
                log_writer,
                "ensure_obsidian_structure"
            ),
            patch.object(log_writer, "write_file_if_missing"),
            patch.object(log_writer, "append_to_file") as append
        ):
            log_writer.log_event_to_obsidian(event="Teste")

            append.assert_called_once()

            markdown = append.call_args.args[1]

            self.assertIn("**Usuário:** usuario_teste", markdown)

    def test_obsidian_disabled_prevents_writing(self):
        with (
            patch(
                "backend.core.obsidian_control.get_settings",
                return_value=SimpleNamespace(obsidian_enabled=False)
            ),
            patch.object(log_writer, "get_identity_settings") as identity,
            patch.object(log_writer, "ensure_obsidian_structure") as structure,
            patch.object(log_writer, "append_to_file") as append
        ):
            result = log_writer.log_event_to_obsidian(event="Teste")

            self.assertIsNone(result)
            identity.assert_not_called()
            structure.assert_not_called()
            append.assert_not_called()

    def test_memory_request_uses_configured_identity(self):
        identity = IdentitySettings(
            _env_file=None,
            helix_user_name="usuario_teste"
        )

        with patch(
            "backend.api.memory_routes.get_identity_settings",
            return_value=identity
        ):
            request = MemoryCreateRequest(
                content="Memoria de teste"
            )

            self.assertEqual(
                request.user_name,
                "usuario_teste"
            )

    def test_memory_request_preserves_explicit_identity(self):
        request = MemoryCreateRequest(
            content="Memoria de teste",
            user_name="visitante"
        )

        self.assertEqual(request.user_name, "visitante")

    def test_query_uses_configured_identity(self):
        identity = IdentitySettings(
            _env_file=None,
            helix_user_name="usuario_teste"
        )

        app = FastAPI()

        @app.get("/test")
        def test_route(
            user_name: str = Query(
                default_factory=lambda: identity.helix_user_name
            )
        ):
            return {"user_name": user_name}

        with TestClient(app) as client:
            response = client.get("/test")

            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                response.json()["user_name"],
                "usuario_teste"
            )

    def test_query_preserves_explicit_identity(self):
        identity = IdentitySettings(
            _env_file=None,
            helix_user_name="usuario_teste"
        )

        app = FastAPI()

        @app.get("/test")
        def test_route(
            user_name: str = Query(
                default_factory=lambda: identity.helix_user_name
            )
        ):
            return {"user_name": user_name}

        with TestClient(app) as client:
            response = client.get(
                "/test",
                params={"user_name": "visitante"}
            )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                response.json()["user_name"],
                "visitante"
            )

    def test_conversation_routes_identity_contract(self):
        app = FastAPI()
        app.include_router(conversation_routes.router)

        schema = app.openapi()

        routes = (
            ("/conversations", "get"),
            ("/conversations/{conversation_id}/messages", "get"),
            ("/conversations/{conversation_id}", "delete"),
            ("/conversations/{conversation_id}", "patch"),
        )

        for path, method in routes:
            with self.subTest(path=path, method=method):
                parameters = schema["paths"][path][method]["parameters"]

                identity = next(
                    parameter
                    for parameter in parameters
                    if parameter["name"] == "user_name"
                )

                self.assertEqual(identity["in"], "query")
                self.assertFalse(identity["required"])
                self.assertEqual(identity["schema"]["type"], "string")

class TestLoggingConfig(BaseConfigTest):

    def test_logging_uses_central_configuration(self):
        settings = InfrastructureSettings(
            _env_file=None,
            helix_log_level="DEBUG"
        )

        with (
            patch.object(
                logging_config,
                "InfrastructureSettings",
                return_value=settings
            ),
            patch.object(
                logging_config.logging,
                "getLogger"
            ) as get_logger,
            patch.object(logging_config, "LOGS_DIR"),
            patch.object(logging_config, "RotatingFileHandler"),
            patch.object(logging_config.logging, "StreamHandler")
        ):
            logging_config.configure_logging()

            get_logger.return_value.setLevel.assert_any_call(
                logging.DEBUG
            )

if __name__ == "__main__":
    unittest.main()