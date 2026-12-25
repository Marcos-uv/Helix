import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from textwrap import dedent
from backend.core.config import IdentitySettings
from backend.modules.runtime import public_safety


class PrivacyConfigTests(unittest.TestCase):
    def test_identity_is_local_and_has_generic_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"

            with patch.dict(os.environ, {}, clear=True):

                settings = IdentitySettings(_env_file=path)
                self.assertEqual(
                    settings.helix_user_name,
                    "usuario"
                )

                path.write_text(
                    "HELIX_USER_NAME=nome_local_de_teste\n",
                    encoding="utf-8"
                )

                settings = IdentitySettings(_env_file=path)
                self.assertEqual(
                    settings.helix_user_name,
                    "nome_local_de_teste"
                )

                os.environ["HELIX_USER_NAME"] = "nome_do_ambiente"

                settings = IdentitySettings(_env_file=path)
                self.assertEqual(
                    settings.helix_user_name,
                    "nome_do_ambiente"
                )

    def test_public_filters_protect_configured_identity(self):
        identity = IdentitySettings(
            _env_file=None,
            helix_user_name="nomeprivadoteste"
        )

        with patch.object(
            public_safety,
            "get_identity_settings",
            return_value=identity
        ):
            self.assertTrue(
                public_safety.is_private_data_request(
                    "o que o nomeprivadoteste fez hoje"
                )
            )

            self.assertTrue(
                public_safety.public_response_has_private_leak(
                    "O nomeprivadoteste está aqui."
                )
            )

            self.assertFalse(
                public_safety.public_response_has_private_leak(
                    "Vamos conversar sobre o jogo."
                )
            )

    def test_database_without_env_fails_without_embedded_credentials(self):
        root = Path(__file__).resolve().parents[1]

        with tempfile.TemporaryDirectory() as directory:
            environment = os.environ.copy()
            environment.pop("DATABASE_URL", None)

            program = "\n".join([
                "import sys",
                f"sys.path.insert(0, {str(root)!r})",
                "from unittest.mock import patch",
                "from backend.core.config import InfrastructureSettings",
                "settings = InfrastructureSettings(_env_file=None)",
                "with patch('backend.core.config.InfrastructureSettings', return_value=settings):",
                "    from backend.core import database",
                "    assert database._engine is None",
                "    print('IMPORT_OK', flush=True)",
                "    database.get_engine()",
            ])

            result = subprocess.run(
                [sys.executable, "-c", program],
                cwd=directory,
                env=environment,
                capture_output=True,
                text=True,
            )

        self.assertIn("IMPORT_OK", result.stdout)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Configure DATABASE_URL", result.stderr)
        self.assertNotIn("postgresql://", result.stderr)
        self.assertNotIn("postgresql+psycopg2://", result.stderr)

if __name__ == '__main__':
    unittest.main()
