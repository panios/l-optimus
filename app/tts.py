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

from huggingface_hub import hf_hub_download

from kokoro import KPipeline

from .voices import lang_for

SAMPLE_RATE = 24000  # Kokoro's fixed output rate.

# Everything Kokoro pulls from HF to render a voice: the shared model (config +
# weights) plus the per-voice embedding. All three must be cached to work offline.
REPO_ID = "hexgrad/Kokoro-82M"
_MODEL_FILES = ("config.json", "kokoro-v1_0.pth")

_pipelines: dict[str, KPipeline] = {}


def voice_available(voice: str) -> bool:
    """True if this voice can be rendered without a network call (all files cached).

    Probes the HF cache with local_files_only so it never touches the network:
    a cached file resolves to a path, a missing one raises (LocalEntryNotFoundError,
    which subclasses FileNotFoundError/ValueError — we catch broadly so any failure
    to resolve a cached file is treated as "not available").
    """
    files = [*_MODEL_FILES, f"voices/{voice}.pt"]
    try:
        for filename in files:
            hf_hub_download(repo_id=REPO_ID, filename=filename, local_files_only=True)
    except (OSError, ValueError):
        return False
    return True


def hf_online() -> bool:
    """True if Hugging Face is reachable, so an uncached voice could still download."""
    import urllib.request

    try:
        urllib.request.urlopen("https://huggingface.co", timeout=5)
        return True
    except OSError:
        return False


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
