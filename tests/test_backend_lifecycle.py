from pathlib import Path
import json
import os
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

import psycopg2

from scripts import backend_lifecycle as lifecycle


class BackendLifecycleTests(unittest.TestCase):
    def test_initialization_orders_database_model_then_backend(self):
        events = []

        async def serve(*_):
            events.append("backend")
            return True

        with patch.object(lifecycle.sys, "argv", ["backend_lifecycle.py"]), patch.object(lifecycle, "port_in_use", return_value=False), patch.object(lifecycle, "database_url", return_value="dsn"), patch.object(lifecycle, "ensure_database", side_effect=lambda _: events.append("database")), patch("scripts.ollama_startup.prepare_selected_model", side_effect=lambda: events.append("model")), patch.object(lifecycle, "serve", serve):
            self.assertEqual(lifecycle.main(), 0)
        self.assertEqual(events, ["database", "model", "backend"])

    @unittest.skipUnless(os.name == "nt", "Windows guardian")
    def test_guardian_ownership_and_shutdown_order(self):
        lifecycle.RUNS.mkdir(parents=True, exist_ok=True)
        for scenario, expected, status in [
            ("Stopped", ["start", "owner-exited", "stop"], "stopped"),
            ("Running", ["owner-exited"], "kept"),
            ("Replaced", ["start", "owner-exited"], "kept"),
            ("Failed", ["owner-exited"], "error"),
        ]:
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory(dir=lifecycle.RUNS) as directory:
                result = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    str(Path(__file__).with_name("database_guardian_harness.ps1")),
                    "-RunDirectory", directory, "-Scenario", scenario],
                    capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
                events = json.loads((Path(directory) / "events.json").read_text(encoding="utf-8-sig"))
                self.assertEqual(events, expected)
                self.assertEqual(lifecycle.read_state(Path(directory))["status"], status)

    def test_reuses_database_without_elevation_or_ownership(self):
        with patch.object(lifecycle, "database_ready", return_value=True), patch.object(lifecycle, "start_guardian") as start:
            self.assertIsNone(lifecycle.ensure_database("postgresql://localhost:5433/Helix"))
        start.assert_not_called()

    def test_does_not_manage_other_database_installations(self):
        self.assertTrue(lifecycle.manageable_database("postgresql://localhost:5433/Helix"))
        self.assertFalse(lifecycle.manageable_database("postgresql://localhost:5432/other"))
        self.assertFalse(lifecycle.manageable_database("postgresql://remote:5433/Helix"))
        with patch.object(lifecycle, "database_ready", return_value=False), patch.object(lifecycle, "start_guardian") as start:
            with self.assertRaises(RuntimeError):
                lifecycle.ensure_database("postgresql://remote:5433/Helix")
        start.assert_not_called()

    def test_database_probe_closes_connection(self):
        connection = Mock()
        cursor = connection.cursor.return_value.__enter__ = Mock()
        connection.cursor.return_value.__exit__ = Mock()
        cursor.return_value.fetchone.return_value = (1,)
        with patch.object(lifecycle.psycopg2, "connect", return_value=connection):
            self.assertTrue(lifecycle.database_ready("dsn"))
        connection.close.assert_called_once()

    def test_database_probe_suppresses_credentials_on_failure(self):
        with patch.object(lifecycle.psycopg2, "connect", side_effect=psycopg2.OperationalError("password=secret")):
            self.assertFalse(lifecycle.database_ready("dsn"))

    def test_waits_for_guardian_and_actual_database_readiness(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(lifecycle, "RUNS", Path(directory)), patch.object(lifecycle, "database_ready", side_effect=[False, True]), patch.object(lifecycle, "start_guardian") as start, patch.object(lifecycle, "read_state", return_value={"status": "ready", "owned": True}):
            run = lifecycle.ensure_database("postgresql://localhost:5433/Helix")
            self.assertTrue(run.is_dir())
            start.assert_called_once_with(run)

    def test_guardian_error_prevents_backend_start(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(lifecycle, "RUNS", Path(directory)), patch.object(lifecycle, "database_ready", return_value=False), patch.object(lifecycle, "start_guardian"), patch.object(lifecycle, "read_state", return_value={"status": "error", "message": "Service unavailable"}):
            with self.assertRaisesRegex(RuntimeError, "Service unavailable"):
                lifecycle.ensure_database("postgresql://localhost:5433/Helix")


if __name__ == "__main__":
    unittest.main()
