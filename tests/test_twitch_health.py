import unittest
from unittest.mock import Mock, patch
from scripts.twitch_health import validate_twitch, wait_for_backend


class TwitchHealthTests(unittest.TestCase):
    def response(self, status, data):
        return Mock(status_code=status, json=Mock(return_value=data))

    @patch("scripts.twitch_health.requests.get")
    def test_accepts_matching_user_and_read_scope(self, get):
        get.side_effect = [self.response(200, {"login": "bot", "client_id": "client", "scopes": ["chat:read"], "expires_in": 100}), self.response(200, {"data": [{"login": "channel"}]})]
        result = validate_twitch("oauth:private-token", "bot", "#channel")
        self.assertEqual(result["channel"], "channel")
        self.assertNotIn("private-token", str(result))
        self.assertEqual(get.call_args_list[0].kwargs["headers"]["Authorization"], "OAuth private-token")

    @patch("scripts.twitch_health.requests.get")
    def test_rejects_invalid_token_without_exposing_it(self, get):
        get.return_value = self.response(401, {})
        with self.assertRaisesRegex(RuntimeError, "inválido ou expirado") as error:
            validate_twitch("secret-value", "bot", "channel")
        self.assertNotIn("secret-value", str(error.exception))

    @patch("scripts.twitch_health.requests.get")
    def test_rejects_account_mismatch(self, get):
        get.return_value = self.response(200, {"login": "other", "scopes": ["chat:read"]})
        with self.assertRaisesRegex(RuntimeError, "não corresponde"):
            validate_twitch("token", "bot", "channel")

    @patch("scripts.twitch_health.requests.get")
    def test_requires_read_permission(self, get):
        get.return_value = self.response(200, {"login": "bot", "scopes": []})
        with self.assertRaisesRegex(RuntimeError, "chat:read"):
            validate_twitch("token", "bot", "channel")

    @patch("scripts.twitch_health.requests.get")
    def test_backend_probe_uses_status_endpoint(self, get):
        get.return_value = self.response(200, {"status": "ok"})
        self.assertTrue(wait_for_backend("http://127.0.0.1:8001/chat", timeout=0))
        self.assertEqual(get.call_args.args[0], "http://127.0.0.1:8001/status")
