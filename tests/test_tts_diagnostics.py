import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from backend.core.tts_diagnostics import preserve_tts_sample


class TTSDiagnosticsTests(unittest.TestCase):
    def test_retains_exact_original_bytes_and_bounds_samples(self):
        with TemporaryDirectory() as directory, patch("backend.core.tts_diagnostics.DEBUG_DIR", Path(directory)), patch.dict(os.environ, {"HELIX_TTS_DEBUG_AUDIO": "true"}):
            for index in range(24):
                audio = f"original audio {index}".encode()
                destination = preserve_tts_sample(audio)
                self.assertEqual(destination.read_bytes(), audio)
            self.assertEqual(len(list(Path(directory).glob("tts_*.mp3"))), 20)

    def test_can_disable_audio_capture(self):
        with TemporaryDirectory() as directory, patch("backend.core.tts_diagnostics.DEBUG_DIR", Path(directory)), patch.dict(os.environ, {"HELIX_TTS_DEBUG_AUDIO": "false"}):
            self.assertIsNone(preserve_tts_sample(b"audio"))
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
