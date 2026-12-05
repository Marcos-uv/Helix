import tempfile
from pathlib import Path

import edge_tts


DEFAULT_VOICE = "pt-BR-FranciscaNeural"


async def generate_tts_audio(text: str) -> Path:
    if not text or not text.strip():
        raise ValueError("Texto vazio para TTS.")

    with tempfile.NamedTemporaryFile(prefix="helix_tts_", suffix=".mp3", delete=False) as audio:
        output_path = Path(audio.name)

    communicate = edge_tts.Communicate(
        text=text.strip(),
        voice=DEFAULT_VOICE,
        rate="+0%",
        volume="+0%",
        pitch="+0Hz",
    )

    try:
        await communicate.save(str(output_path))
    except BaseException:
        output_path.unlink(missing_ok=True)
        raise

    return output_path
