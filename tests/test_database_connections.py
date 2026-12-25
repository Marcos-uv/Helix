import unittest

from types import SimpleNamespace
from unittest.mock import Mock, patch

from pydantic import SecretStr

from backend.core import database


class DatabaseConnectionTests(unittest.TestCase):

    def setUp(self):
        engine_patch = patch.object(database, "_engine", None)
        engine_patch.start()
        self.addCleanup(engine_patch.stop)

        self.addCleanup(database.dispose_engine)

        self.config = SimpleNamespace(
            database_url=SecretStr(
                "postgresql://test:test@localhost/test"
            )
        )

    def test_engine_is_created_only_once(self):
        with patch.object(
            database,
            "InfrastructureSettings",
            return_value=self.config,
        ), patch.object(database, "create_engine") as factory:

            first = database.get_engine()
            second = database.get_engine()

            self.assertIs(first, second)
            factory.assert_called_once()

    def test_engine_is_disposed_and_reset(self):
        engine = Mock()
        database._engine = engine

        database.dispose_engine()

        engine.dispose.assert_called_once()
        self.assertIsNone(database._engine)

    def test_dispose_is_idempotent(self):
        engine = Mock()
        database._engine = engine

        database.dispose_engine()
        database.dispose_engine()

        engine.dispose.assert_called_once()

    def test_engine_can_be_recreated(self):
        first_engine = Mock()
        second_engine = Mock()

        with patch.object(
            database,
            "InfrastructureSettings",
            return_value=self.config,
        ), patch.object(
            database,
            "create_engine",
            side_effect=[first_engine, second_engine],
        ):
            first = database.get_engine()

            database.dispose_engine()

            second = database.get_engine()

            self.assertIsNot(first, second)

    def test_session_uses_central_engine(self):
        engine = Mock()

        with patch.object(
            database,
            "get_engine",
            return_value=engine,
        ), patch.object(database, "_session_factory") as factory:

            session = database.create_session()

            factory.assert_called_once_with(bind=engine)
            self.assertIs(session, factory.return_value)

    def test_get_db_closes_session(self):
        session = Mock()

        with patch.object(
            database,
            "create_session",
            return_value=session,
        ):
            dependency = database.get_db()

            self.assertIs(next(dependency), session)

            with self.assertRaises(StopIteration):
                next(dependency)

            session.close.assert_called_once()

    def test_get_db_closes_session_after_error(self):
        session = Mock()

        with patch.object(
            database,
            "create_session",
            return_value=session,
        ):
            dependency = database.get_db()

            next(dependency)

            with self.assertRaises(RuntimeError):
                dependency.throw(RuntimeError("Erro simulado"))

            session.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()