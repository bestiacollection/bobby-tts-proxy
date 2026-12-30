"""Backend de voz de OpenJarvis que usa el proxy de Bobby (proxy_tts.py)."""

from __future__ import annotations

import base64
import io
import os
import re
from typing import List

import httpx

from openjarvis.core.registry import TTSRegistry
from openjarvis.speech.tts import TTSBackend, TTSResult

# El proxy recorta cada petición a 900 caracteres.
_MAX_CHARS = 900
_DEFAULT_VOICE = "onyx"
# Margen para el arranque en frío del plan gratuito de Render.
_TIMEOUT = 120.0


def _split_text(text: str) -> List[str]:
    """Divide el texto en trozos que el proxy no recorte, por frases si puede."""
    chunks: List[str] = []
    rest = text.strip()
    while len(rest) > _MAX_CHARS:
        window = rest[:_MAX_CHARS]
        ends = [m.end() for m in re.finditer(r"[.!?…]\s|\n", window)]
        cut = ends[-1] if ends else window.rfind(" ")
        if cut <= 0:
            cut = _MAX_CHARS
        chunks.append(rest[:cut].strip())
        rest = rest[cut:].strip()
    if rest:
        chunks.append(rest)
    return chunks


@TTSRegistry.register("bobby")
class BobbyTTSBackend(TTSBackend):
    """Voz española a través del proxy de Bobby (Edge TTS)."""

    backend_id = "bobby"

    def __init__(self, *, base_url: str = "") -> None:
        url = base_url or os.environ.get("BOBBY_TTS_URL", "")
        self._base_url = url.strip().rstrip("/")

    def synthesize(
        self,
        text: str,
        *,
        voice_id: str = _DEFAULT_VOICE,
        speed: float = 1.0,
        output_format: str = "mp3",
    ) -> TTSResult:
        if not self._base_url:
            raise RuntimeError("BOBBY_TTS_URL not set")
        if output_format not in ("mp3", "wav"):
            raise ValueError(f"Unsupported output format: {output_format!r}")
        chunks = _split_text(text)
        if not chunks:
            raise ValueError("No text to synthesize")

        voice_id = voice_id or _DEFAULT_VOICE
        parts: List[bytes] = []
        with httpx.Client(timeout=_TIMEOUT) as client:
            for chunk in chunks:
                resp = client.post(
                    f"{self._base_url}/tts",
                    json={"text": chunk, "voice": voice_id, "speed": speed},
                )
                resp.raise_for_status()
                parts.append(base64.b64decode(resp.json()["audio_base64"]))

        audio, sample_rate = b"".join(parts), 24000
        if output_format == "wav":
            audio, sample_rate = self._to_wav(parts)
        return TTSResult(
            audio=audio,
            format=output_format,
            voice_id=voice_id,
            sample_rate=sample_rate,
            metadata={"backend": self.backend_id},
        )

    @staticmethod
    def _to_wav(parts: List[bytes]) -> tuple[bytes, int]:
        """Convierte los MP3 del proxy en un único WAV."""
        try:
            import numpy as np
            import soundfile as sf
        except ImportError as exc:
            raise RuntimeError(
                "WAV output requires: pip install numpy soundfile"
            ) from exc

        decoded = [sf.read(io.BytesIO(part), dtype="int16") for part in parts]
        sample_rate = decoded[0][1]
        buf = io.BytesIO()
        samples = np.concatenate([data for data, _ in decoded])
        sf.write(buf, samples, sample_rate, format="WAV", subtype="PCM_16")
        return buf.getvalue(), sample_rate

    def available_voices(self) -> List[str]:
        return ["onyx", "grave", "bobbyspen"]

    def health(self) -> bool:
        return bool(self._base_url)
