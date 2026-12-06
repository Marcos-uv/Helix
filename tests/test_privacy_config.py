import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from backend.core import local_config
from backend.modules.runtime import public_safety


class PrivacyConfigTests(unittest.TestCase):
    def test_identity_is_local_and_has_generic_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / '.env'
            with patch.object(local_config, 'ENV_PATH', path), patch.dict(os.environ, {}, clear=True):
                self.assertEqual(local_config.local_value('HELIX_USER_NAME', 'usuario'), 'usuario')
                path.write_text('HELIX_USER_NAME=nome_local_de_teste\n', encoding='utf-8')
                self.assertEqual(local_config.local_value('HELIX_USER_NAME', 'usuario'), 'nome_local_de_teste')
                os.environ['HELIX_USER_NAME'] = 'nome_do_ambiente'
                self.assertEqual(local_config.local_value('HELIX_USER_NAME', 'usuario'), 'nome_do_ambiente')

    def test_public_filters_protect_configured_identity(self):
        with patch.object(public_safety, 'DEFAULT_USER_NAME', 'nomeprivadoteste'):
            self.assertTrue(public_safety.is_private_data_request('o que o nomeprivadoteste fez hoje'))
            self.assertTrue(public_safety.public_response_has_private_leak('O nomeprivadoteste está aqui.'))
            self.assertFalse(public_safety.public_response_has_private_leak('Vamos conversar sobre o jogo.'))

    def test_database_without_env_fails_without_embedded_credentials(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            environment = os.environ.copy()
            environment.pop('DATABASE_URL', None)
            program = f'import sys; sys.path.insert(0, {str(root)!r}); import backend.core.database'
            result = subprocess.run([sys.executable, '-c', program], cwd=directory,
                                    env=environment, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Configure DATABASE_URL', result.stderr)
        self.assertNotIn('postgresql://', result.stderr)


if __name__ == '__main__':
    unittest.main()
