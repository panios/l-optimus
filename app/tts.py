"""Thin wrapper around Kokoro TTS: text in, MP3 file out.

Kokoro yields audio in chunks (one per sentence-ish span). We concatenate
the chunks for a snippet into a single waveform and encode it to MP3 with
ffmpeg via pydub. Pipelines are cached per language code because building
one loads the model and is slow.
"""

from pathlib import Path

import numpy as np
import soundfile as sf
from pydub import AudioSegment

from kokoro import KPipeline

from .voices import lang_for

SAMPLE_RATE = 24000  # Kokoro's fixed output rate.

_pipelines: dict[str, KPipeline] = {}


def _pipeline(lang_code: str) -> KPipeline:
    if lang_code not in _pipelines:
        _pipelines[lang_code] = KPipeline(lang_code=lang_code)
    return _pipelines[lang_code]


def synthesize(text: str, voice: str, out_path: Path, speed: float = 1.0) -> None:
    """Render `text` to an MP3 at `out_path` using the given Kokoro voice."""
    pipeline = _pipeline(lang_for(voice))

    chunks = [audio for _, _, audio in pipeline(text, voice=voice, speed=speed)]
    if not chunks:
        raise ValueError("No audio was produced for this text.")

    audio = np.concatenate(chunks) if len(chunks) > 1 else chunks[0]

    # Write a temp WAV next to the target, then transcode to MP3 and drop the WAV.
    wav_path = out_path.with_suffix(".wav")
    sf.write(wav_path, audio, SAMPLE_RATE)
    try:
        AudioSegment.from_wav(wav_path).export(out_path, format="mp3", bitrate="192k")
    finally:
        wav_path.unlink(missing_ok=True)
