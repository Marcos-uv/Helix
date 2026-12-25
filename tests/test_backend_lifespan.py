import unittest
from unittest.mock import patch

from backend import main


class BackendLifespanTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.init_db = self.mock("backend.main.init_db")
        self.dispose_engine = self.mock("backend.main.dispose_engine")

        self.ensure_obsidian = self.mock(
            "backend.main.ensure_obsidian_structure"
        )

        self.log_event = self.mock(
            "backend.main.log_event_to_obsidian"
        )

        self.shutdown_twitch = self.mock(
            "backend.core.integrations.shutdown_managed_twitch"
        )

        self.init_db.return_value = True

    def mock(self, target):
        patcher = patch(target)
        mocked = patcher.start()

        self.addCleanup(patcher.stop)

        return mocked

    async def test_normal_startup_and_shutdown(self):
        async with main.lifespan(main.app):
            self.init_db.assert_called_once()
            self.ensure_obsidian.assert_called_once()
            self.log_event.assert_called_once()

            self.dispose_engine.assert_not_called()
            self.shutdown_twitch.assert_not_called()

        self.shutdown_twitch.assert_called_once()
        self.dispose_engine.assert_called_once()

    async def test_database_failure_prevents_startup(self):
        self.init_db.return_value = False

        with self.assertRaises(RuntimeError):
            async with main.lifespan(main.app):
                self.fail("O backend não deveria iniciar.")

        self.ensure_obsidian.assert_not_called()
        self.dispose_engine.assert_called_once()

    async def test_database_exception_still_releases_resources(self):
        self.init_db.side_effect = RuntimeError(
            "Falha simulada no banco"
        )

        with self.assertRaises(RuntimeError):
            async with main.lifespan(main.app):
                self.fail("O backend não deveria iniciar.")

        self.dispose_engine.assert_called_once()

    async def test_obsidian_failure_does_not_prevent_startup(self):
        self.ensure_obsidian.side_effect = RuntimeError(
            "Obsidian indisponível"
        )

        async with main.lifespan(main.app):
            self.init_db.assert_called_once()
            self.dispose_engine.assert_not_called()

        self.dispose_engine.assert_called_once()

    async def test_twitch_shutdown_failure_still_disposes_engine(self):
        self.shutdown_twitch.side_effect = RuntimeError(
            "Falha simulada na Twitch"
        )

        with self.assertRaises(RuntimeError):
            async with main.lifespan(main.app):
                pass

        self.dispose_engine.assert_called_once()


if __name__ == "__main__":
    unittest.main()