import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, Mock, patch

from fastapi import FastAPI
import httpx

from backend.api import settings_routes
from backend.core import settings, voice_control, session_monitor, integrations
from backend.core.runtime_state import get_runtime_state, set_access_profile, set_muted


class PanelTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        (self.root / '.env').write_text('USE_GPT=false\nOPENAI_API_KEY=test-private-key\n', encoding='utf-8')
        self.patches = [patch.object(settings, 'ROOT', self.root),
            patch.object(settings, 'SETTINGS_PATH', self.root / 'settings.json'),
            patch.object(voice_control, 'CONTROL_PATH', self.root / 'voice.json'),
            patch.object(voice_control, 'STATE_DIR', self.root / 'queue'),
            patch.object(session_monitor, 'ENV_PATH', self.root / '.env'),
            patch.object(integrations, 'TWITCH_CONTROL', self.root / 'twitch-control.json'),
            patch.object(integrations, 'TWITCH_STATE', self.root / 'twitch-state.json'),
            patch.dict('os.environ', {'USERPROFILE': str(self.root)}, clear=True)]
        for item in self.patches:
            item.start()
        self.app = FastAPI()
        self.app.include_router(settings_routes.router)
        set_muted(False)
        set_access_profile('private')

    def tearDown(self):
        set_muted(False)
        set_access_profile('private')
        for item in reversed(self.patches):
            item.stop()
        self.directory.cleanup()

    def client(self):
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url='http://127.0.0.1:8001')

    async def test_audio_mute_is_independent_from_response_pause_and_stops_pending_audio(self):
        epoch = voice_control.stop_epoch()
        draft = settings.get_settings().model_copy(update={'voice_muted': True, 'access_profile': 'public', 'voice_volume': .3})
        with patch.object(settings_routes, 'validate_connection', new=AsyncMock()) as validate:
            async with self.client() as client:
                saved = await client.post('/admin/settings', json=draft.model_dump())
                state = (await client.get('/admin/settings/voice-state')).json()
        self.assertEqual(saved.status_code, 200)
        self.assertTrue(state['voice_muted'])
        self.assertFalse(get_runtime_state().muted)
        self.assertEqual(get_runtime_state().access_profile, 'public')
        self.assertEqual(state['voice_volume'], .3)
        self.assertTrue(voice_control.interrupted(epoch))
        self.assertIsInstance(state['stop_epoch'], str)
        validate.assert_not_called()

    async def test_stop_cancels_old_queue_but_allows_new_speech(self):
        epoch = voice_control.stop_epoch()
        async with self.client() as client:
            response = await client.post('/admin/settings/voice/stop')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(voice_control.interrupted(epoch))
        self.assertFalse(voice_control.interrupted(voice_control.stop_epoch()))

    async def test_invalid_volume_and_profile_do_not_save(self):
        async with self.client() as client:
            for values in ({'voice_volume': 2}, {'access_profile': 'invalid'}):
                draft = settings.get_settings().model_dump() | values
                self.assertEqual((await client.post('/admin/settings', json=draft)).status_code, 422)
        self.assertFalse(settings.SETTINGS_PATH.exists())

    async def test_restore_defaults_preserves_env_and_resets_runtime(self):
        original = (self.root / '.env').read_bytes()
        settings.save_settings(settings.HelixSettings(provider='ollama', muted=True, access_profile='public', voice_volume=.2))
        set_access_profile('public')
        set_muted(True)
        async with self.client() as client:
            result = await client.post('/admin/settings/restore-defaults')
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()['provider'], 'ollama')
        self.assertFalse(result.json()['muted'])
        self.assertEqual(result.json()['access_profile'], 'private')
        self.assertEqual((self.root / '.env').read_bytes(), original)

    async def test_logs_are_session_scoped_filtered_and_redacted_on_export(self):
        monitor = session_monitor.SessionMonitor()
        monitor.add('INFO', 'voice', 'teste normal')
        monitor.add('ERROR', 'twitch', 'test-private-key oauth:abcdefghi postgresql://user:pw@host/db')
        with patch.object(session_monitor, 'session', monitor):
            async with self.client() as client:
                result = (await client.get('/admin/settings/logs?level=ERROR&query=twitch')).json()
                exported = await client.get('/admin/settings/logs/export?level=ERROR')
        self.assertEqual(len(result['entries']), 1)
        self.assertEqual(result['session_id'], monitor.id)
        self.assertNotIn('test-private-key', exported.text)
        self.assertNotIn('abcdefghi', exported.text)
        self.assertNotIn('user:pw', exported.text)
        self.assertNotIn('teste normal', exported.text)
        self.assertIn('attachment', exported.headers['content-disposition'])
        self.assertEqual(session_monitor.SessionMonitor().logs(), [])

    async def test_voice_test_respects_mute_without_starting_audio(self):
        settings.save_settings(settings.HelixSettings(provider='ollama', voice_muted=True))
        with patch('backend.core.voice_handler.speak_text') as speak:
            async with self.client() as client:
                response = await client.post('/admin/settings/voice/test')
        self.assertEqual(response.status_code, 409)
        speak.assert_not_called()

    async def test_twitch_actions_are_explicit(self):
        with patch.object(integrations, 'connect_twitch') as connect, patch.object(integrations, 'disconnect_twitch') as disconnect:
            async with self.client() as client:
                await client.get('/admin/settings')
                connect.assert_not_called()
                await client.post('/admin/settings/integrations/twitch/connect')
                await client.post('/admin/settings/integrations/twitch/disconnect')
            connect.assert_called_once()
            disconnect.assert_called_once()

    async def test_overview_reports_real_component_results_without_secret_urls(self):
        from backend.core import control_overview
        with patch.object(control_overview, 'database_status', return_value={'state': 'indisponível', 'detail': 'Banco indisponível'}), \
             patch.object(control_overview, 'loaded_models', new=AsyncMock(return_value=([{'name': 'test', 'memory_mb': 100, 'vram_mb': 50}], 'disponível'))), \
             patch.object(control_overview, 'twitch_status', return_value={'state': 'desconectada'}):
            async with self.client() as client:
                response = await client.get('/admin/settings/overview')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['integrations']['database']['state'], 'indisponível')
        self.assertEqual(response.json()['loaded_models'][0]['memory_mb'], 100)
        self.assertNotIn('test-private-key', response.text)

    async def test_disabled_obsidian_blocks_reads_writes_and_commands(self):
        from backend.modules.obsidian.note_search import search_obsidian_notes, read_obsidian_note_by_path
        from backend.modules.obsidian.log_writer import log_event_to_obsidian
        from backend.modules.commands.command_executor import execute_command
        from backend.modules.chat.obsidian_note_intent import build_create_obsidian_note_response
        settings.save_settings(settings.HelixSettings(provider='ollama', obsidian_enabled=False))
        self.assertEqual(search_obsidian_notes('anything'), [])
        self.assertFalse(read_obsidian_note_by_path('anything')['found'])
        self.assertIsNone(log_event_to_obsidian('test'))
        self.assertIn('pausada', execute_command('obsidian_note', 'anything'))
        self.assertIn('pausada', build_create_obsidian_note_response('crie uma nota'))


class MonitorTests(unittest.TestCase):
    def test_redact_protects_both_credential_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            env_path = Path(directory) / ".env"

            env_path.write_text(
                "OPENAI_API_KEY=file-private-key\n",
                encoding="utf-8"
            )

            with (
                patch.object(session_monitor, "ENV_PATH", env_path),
                patch.dict(
                    "os.environ",
                    {"OPENAI_API_KEY": "environment-private-key"},
                    clear=True
                )
            ):
                result = session_monitor.redact(
                    "file-private-key environment-private-key"
                )

            self.assertNotIn("file-private-key", result)
            self.assertNotIn("environment-private-key", result)

    def test_redact_protects_database_url_with_driver(self):
        result = session_monitor.redact(
            "postgresql+psycopg2://usuario:senha@localhost/banco"
        )

        self.assertNotIn("usuario:senha", result)
        self.assertIn("[conexão do banco oculta]", result)

    def test_database_status_always_closes_probe_connection(self):
        from backend.core.control_overview import database_status
        connection = Mock()
        connection.cursor.return_value.__enter__ = Mock(return_value=Mock())
        connection.cursor.return_value.__exit__ = Mock(return_value=False)
        with patch('psycopg2.connect', return_value=connection):
            self.assertEqual(database_status()['state'], 'disponível')
        connection.close.assert_called_once()

    def test_shutdown_only_stops_owned_listener(self):
        with patch.object(integrations, '_managed', None), patch.object(integrations, 'disconnect_twitch') as disconnect:
            integrations.shutdown_managed_twitch()
            disconnect.assert_not_called()
        managed = Mock()
        managed.poll.return_value = None
        with patch.object(integrations, '_managed', managed), patch.object(integrations, 'disconnect_twitch') as disconnect:
            integrations.shutdown_managed_twitch()
            disconnect.assert_called_once()
        managed.wait.assert_called_once_with(timeout=2)

    def test_usage_audio_states_and_log_bound(self):
        monitor = session_monitor.SessionMonitor()
        monitor.chat({'input_tokens': 20, 'output_tokens': 10, 'reasoning_tokens': 5, 'total_ms': 1000}, False)
        monitor.chat({'total_ms': 2000}, True)
        monitor.audio('one', 'first_audio')
        monitor.audio('one', 'audio_prepared')
        result = monitor.summary()
        self.assertEqual((result['messages'], result['errors'], result['input_tokens'], result['output_tokens']), (2, 1, 20, 10))
        self.assertEqual(result['average_response_ms'], 1500)
        self.assertEqual(result['web_audio'][0]['state'], 'falando')
        monitor.audio('one', 'cancelled')
        self.assertEqual(monitor.summary()['web_audio'], [])
        with patch.object(session_monitor, 'redact', side_effect=lambda value: value):
            for index in range(1600):
                monitor.add('INFO', 'test', str(index))
        self.assertEqual(len(monitor.logs(limit=2000)), 1500)

    def test_player_stop_terminates_only_its_own_process(self):
        from backend.core.local_speech import LocalAudioPlayer
        player = LocalAudioPlayer()
        player.process = Mock()
        with patch('backend.core.local_speech.get_settings', return_value=settings.HelixSettings()):
            self.assertFalse(player.play(Path('test.wav'), 0, Mock(), should_stop=lambda: True))
        player.process.terminate.assert_called_once()


if __name__ == '__main__':
    unittest.main()
