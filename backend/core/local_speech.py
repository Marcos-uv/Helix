"""Ordered, prefetched audio for the PC's own output (no browser required)."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
import logging
from pathlib import Path
import re
import subprocess
import tempfile
import queue
import threading

import numpy as np
import soundfile as sf

from backend.core.tts_cleaner import clean_text_for_tts
from backend.core.tts_diagnostics import preserve_tts_sample
from backend.core.tts_edge import generate_tts_audio
from backend.core.voice_control import interrupted, stop_epoch, report_local
from backend.core.settings import get_settings

logger = logging.getLogger(__name__)


def split_speech(text: str) -> list[str]:
    rest = " ".join(clean_text_for_tts(text).split())
    chunks = []
    while rest:
        limit, minimum = (90, 35) if not chunks else (180, 70)
        prefix = rest[:limit + 1]
        sentence = re.search(r'[.!?…]+["”\')]*\s+', prefix)
        pauses = list(re.finditer(r"[,;:]\s+", prefix))
        pause = next((match for match in pauses if match.start() >= minimum), None)
        if sentence:
            end = sentence.end()
        elif pause and (not chunks or len(rest) > limit):
            end = pause.start() + 1
        elif len(rest) > limit:
            end = prefix.rfind(" ")
            if end <= 0:
                # Preserve unusually long words/URLs without splitting them.
                end = rest.find(" ")
                if end < 0:
                    end = len(rest)
        else:
            end = len(rest)
        chunk = rest[:end].strip()
        if chunk:
            chunks.append(chunk)
        rest = rest[end:].lstrip()
    return chunks


def prepare_audio(path: Path, leading_ms: int) -> tuple[Path, dict]:
    """Remove excess edge silence, preserving a guard around speech and the opening pad."""
    samples, rate = sf.read(str(path), dtype="float32", always_2d=True)
    if not len(samples):
        raise ValueError("TTS gerou áudio vazio")
    details = {"audio_duration_ms": round(len(samples) / rate * 1000),
               "audio_peak": float(np.max(np.abs(samples))), "leading_ms": leading_ms}
    # Each independent TTS utterance includes ~800ms of trailing silence.
    # Keep 100ms after speech; later chunks retain 80ms before speech too.
    # Do not touch interior pauses or remove any original opening on chunk 0.
    amplitude = np.max(np.abs(samples), axis=1)
    threshold = max(0.00001, details["audio_peak"] * 0.001)
    active = np.flatnonzero(amplitude > threshold)
    if len(active):
        start = max(0, int(active[0]) - round(rate * 0.080)) if not leading_ms else 0
        end = min(len(samples), int(active[-1]) + 1 + round(rate * 0.100))
        samples = samples[start:end]
    if leading_ms:
        silence = np.zeros((round(rate * leading_ms / 1000), samples.shape[1]), dtype="float32")
        samples = np.concatenate((silence, samples))
    with tempfile.NamedTemporaryFile(prefix="helix_local_", suffix=".wav", delete=False) as file:
        output = Path(file.name)
    try:
        sf.write(str(output), samples, rate, subtype="PCM_16")
        return output, details
    except BaseException:
        output.unlink(missing_ok=True)
        raise


# One STA player per response. Commands and acknowledgements are JSON/ASCII;
# filenames and text are never interpolated into PowerShell source.
PLAYER_SCRIPT = r'''
Add-Type -AssemblyName PresentationCore
$player = New-Object System.Windows.Media.MediaPlayer
try {
    while ($null -ne ($line = [Console]::ReadLine())) {
        $command = $line | ConvertFrom-Json
        $player.Volume = $command.volume
        $player.Open([Uri]::new([string]$command.path))
        $deadline = [DateTime]::UtcNow.AddSeconds(10)
        while (-not $player.NaturalDuration.HasTimeSpan) {
            if ([DateTime]::UtcNow -gt $deadline) { throw 'Audio load timeout' }
            Start-Sleep -Milliseconds 10
        }
        $duration = $player.NaturalDuration.TimeSpan.TotalMilliseconds
        $player.Play()
        $clock = [Diagnostics.Stopwatch]::StartNew()
        $announced = $false
        while ($player.Position.TotalMilliseconds -lt ($duration - 5)) {
            if (-not $announced -and $player.Position.TotalMilliseconds -ge $command.leading_ms) {
                [Console]::Out.WriteLine('started')
                $announced = $true
            }
            if ($clock.Elapsed.TotalMilliseconds -gt ($duration + 10000)) { throw 'Audio playback timeout' }
            Start-Sleep -Milliseconds 10
        }
        $player.Stop()
        $player.Close()
        [Console]::Out.WriteLine('done')
    }
} catch {
    [Console]::Out.WriteLine('error')
    exit 1
} finally {
    $player.Close()
}
'''


class LocalAudioPlayer:
    def __init__(self):
        self.process = None
        self.script_path = None
        self.events = queue.Queue()

    def __enter__(self):
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8-sig", suffix=".ps1", delete=False) as script:
            script.write(PLAYER_SCRIPT)
            self.script_path = Path(script.name)
        try:
            self.process = subprocess.Popen(
                ["powershell", "-STA", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.script_path)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, encoding="ascii", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            def read_events():
                for line in self.process.stdout:
                    self.events.put(line.strip())
                self.events.put("error")
            threading.Thread(target=read_events, daemon=True).start()
            return self
        except BaseException:
            self.script_path.unlink(missing_ok=True)
            raise

    def play(self, path, leading_ms, on_started, should_stop=lambda: False):
        self.process.stdin.write(json.dumps({"path": str(path), "leading_ms": leading_ms,
                                            "volume": get_settings().voice_volume}) + "\n")
        self.process.stdin.flush()
        while True:
            if should_stop():
                self.process.terminate()
                return False
            try:
                event = self.events.get(timeout=.15)
            except queue.Empty:
                continue
            if event == "started":
                on_started()
            elif event == "done":
                return True
            elif event in {"", "error"}:
                return False

    def __exit__(self, *_):
        try:
            try:
                self.process.stdin.close()
            except (OSError, BrokenPipeError):
                pass
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
            self.process.stdout.close()
        finally:
            self.script_path.unlink(missing_ok=True)


def speak_chunks(text, fallback, epoch=None):
    """Block until all chunks finish. Failures fall back per chunk, never replaying prior text."""
    chunks = split_speech(text)
    if not chunks:
        return
    epoch = stop_epoch() if epoch is None else epoch
    def cancelled():
        return interrupted(epoch)
    if cancelled():
        return

    def prepare(index):
        chunk = chunks[index]
        audio = None
        try:
            audio = Path(asyncio.run(generate_tts_audio(chunk)))
            raw = audio.read_bytes()
            preserve_tts_sample(raw)
            padded, details = prepare_audio(audio, 1200 if index == 0 else 0)
            return padded, details
        finally:
            if audio is not None:
                audio.unlink(missing_ok=True)

    futures = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        try:
            # Bound the lookahead to three chunks, not the entire response.
            for index in range(min(3, len(chunks))):
                futures[index] = pool.submit(prepare, index)
            player = None
            try:
                player = LocalAudioPlayer()
                player.__enter__()
            except Exception:
                logger.warning("Reprodutor interno indisponível; usando fallback por trecho")
                player = None
            try:
                for index, chunk in enumerate(chunks):
                    if cancelled():
                        break
                    path = None
                    try:
                        report_local("preparando", len(chunks) - index - 1)
                        path, details = futures.pop(index).result()

                        if cancelled():
                            break
                        if player is None or not player.play(path, details["leading_ms"],
                                lambda: report_local("falando", len(chunks) - index - 1), should_stop=cancelled):
                            raise RuntimeError("Reprodução Edge TTS falhou")
                    except Exception as exc:
                        if cancelled():
                            break
                        logger.debug("Fallback da voz interna no trecho %s: %s", index, type(exc).__name__)
                        fallback(chunk)
                    finally:
                        if path is not None:
                            path.unlink(missing_ok=True)
                    next_index = index + 3
                    if next_index < len(chunks):
                        futures[next_index] = pool.submit(prepare, next_index)
            finally:
                if player is not None:
                    player.__exit__(None, None, None)
        finally:
            for future in futures.values():
                if future.cancel():
                    continue
                try:
                    leftover, _ = future.result()
                    leftover.unlink(missing_ok=True)
                except Exception:
                    pass
    report_local("ocioso")
