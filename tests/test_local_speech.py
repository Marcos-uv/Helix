import asyncio
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

import numpy as np
import soundfile as sf

from backend.core.local_speech import prepare_audio, speak_chunks, split_speech


class LocalSpeechTests(unittest.TestCase):
    def test_short_answer_is_not_lost_and_long_text_is_preserved(self):
        self.assertEqual(split_speech("**Erro.**"), ["Erro."])
        text = " ".join(f"palavra{i}" for i in range(90))
        chunks = split_speech(text)
        self.assertEqual(" ".join(chunks), text)
        self.assertLessEqual(len(chunks[0]), 90)
        self.assertTrue(all(len(chunk) <= 180 for chunk in chunks))
        self.assertTrue(any(len(chunk) > 90 for chunk in chunks[1:]))

    def test_opening_padding_preserves_first_and_last_sample(self):
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory) / "original.wav"
            samples = np.array([[0.5, -0.5], [0.25, -0.25]], dtype="float32")
            sf.write(str(original), samples, 1000, subtype="FLOAT")
            padded, details = prepare_audio(original, 1200)
            try:
                output, rate = sf.read(str(padded), always_2d=True)
                self.assertEqual(rate, 1000)
                self.assertEqual(output.shape, (1202, 2))
                self.assertTrue(np.all(output[:1200] == 0))
                np.testing.assert_allclose(output[1200:], samples, atol=1 / 32768)
                self.assertEqual(details["audio_duration_ms"], 2)
            finally:
                padded.unlink(missing_ok=True)

    def test_removes_excess_edge_silence_but_preserves_internal_pause(self):
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory) / "original.wav"
            # 200ms lead, speech, a natural interior pause, speech, 800ms tail.
            samples = np.concatenate((np.zeros(200), np.full(100, 0.1),
                                      np.zeros(150), np.full(100, -0.1), np.zeros(800)))
            sf.write(str(original), samples, 1000, subtype="FLOAT")
            output, _ = prepare_audio(original, 0)
            try:
                trimmed, _ = sf.read(str(output))
                self.assertEqual(len(trimmed), 80 + 100 + 150 + 100 + 100)
                np.testing.assert_allclose(trimmed[80:180], 0.1, atol=1 / 32768)
                self.assertTrue(np.all(trimmed[180:330] == 0))
                np.testing.assert_allclose(trimmed[330:430], -0.1, atol=1 / 32768)
            finally:
                output.unlink(missing_ok=True)

    def test_keeps_original_opening_and_quiet_short_word(self):
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory) / "quiet.wav"
            samples = np.concatenate((np.zeros(150), np.full(50, 0.0001), np.zeros(800)))
            sf.write(str(original), samples, 1000, subtype="FLOAT")
            output, _ = prepare_audio(original, 1200)
            try:
                trimmed, _ = sf.read(str(output))
                self.assertEqual(len(trimmed), 1200 + 150 + 50 + 100)
                self.assertTrue(np.all(trimmed[:1350] == 0))
                self.assertTrue(np.all(trimmed[1350:1400] > 0))
            finally:
                output.unlink(missing_ok=True)

    def test_prefetch_is_parallel_playback_ordered_and_continues_after_failure(self):
        paths, played = [], []
        second_started = threading.Event()
        lock = threading.Lock()
        active = maximum = 0

        async def generate(text):
            nonlocal active, maximum
            with lock:
                active += 1
                maximum = max(maximum, active)
            if text == "Primeira.":
                self.assertTrue(second_started.wait(timeout=2))
            elif text == "Segunda.":
                second_started.set()
            await asyncio.sleep(0.01)
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as file:
                path = Path(file.name)
            sf.write(str(path), np.array([0.5, -0.5]), 1000)
            with lock:
                paths.append(path)
                active -= 1
            return path

        class Player:
            entered = 0

            def __enter__(self):
                Player.entered += 1
                return self

            def play(self, path, leading_ms, on_started, should_stop=lambda: False):
                played.append((path, leading_ms))
                on_started()
                return len(played) != 2

            def __exit__(self, *_):
                pass

        with patch("backend.core.local_speech.generate_tts_audio", generate), \
             patch("backend.core.local_speech.LocalAudioPlayer", Player), \
             patch("backend.core.local_speech.preserve_tts_sample"), \
             self.assertLogs("backend.core.local_speech", level="WARNING") as logs:

            speak_chunks("Primeira. Segunda. Terceira.")

        self.assertEqual(maximum, 2)
        self.assertEqual(Player.entered, 1)
        self.assertEqual([lead for _, lead in played], [1200, 0, 0])
        self.assertEqual(len(logs.output), 1)
        self.assertIn("Falha no trecho de áudio 1", logs.output[0])
        self.assertTrue(all(not path.exists() for path in paths))
        self.assertTrue(all(not path.exists() for path, _ in played))

    def test_synthesis_failure_is_logged_without_playback(self):
        async def fail(_):
            raise RuntimeError("offline")

        with patch("backend.core.local_speech.generate_tts_audio", fail), \
             patch("backend.core.local_speech.LocalAudioPlayer") as player, \
             self.assertLogs("backend.core.local_speech", level="WARNING") as logs:

            speak_chunks("Erro. Nove.")

        self.assertEqual(len(logs.output), 2)
        self.assertIn("Falha no trecho de áudio 0", logs.output[0])
        self.assertIn("Falha no trecho de áudio 1", logs.output[1])
        player.return_value.play.assert_not_called()


if __name__ == "__main__":
    unittest.main()
