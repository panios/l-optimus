"""Local text-to-speech voiceover tool.

A single FastAPI process serves a minimal web UI and renders text snippets to
MP3 clips with Kokoro. One snippet -> one numbered clip, written to /output
(mounted to ./output on the host) so they can be dropped into a video editor.
"""

import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from .tts import hf_online, synthesize, voice_available
from .voices import DEFAULT_VOICE, VOICE_IDS, VOICES

OUTPUT_DIR = Path("/output")
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Local TTS Voiceover")


class GenerateRequest(BaseModel):
    snippets: list[str]
    voice: str = DEFAULT_VOICE
    speed: float = 1.0


def _slug(text: str, max_len: int = 32) -> str:
    """Short filesystem-friendly hint of the snippet, for human-readable names."""
    words = re.sub(r"[^a-z0-9\s-]", "", text.lower()).split()
    slug = "-".join(words)[:max_len].strip("-")
    return slug or "clip"


def _clips() -> list[dict]:
    """Current MP3s in the output dir, sorted by name (numbering keeps order)."""
    files = sorted(OUTPUT_DIR.glob("*.mp3"), key=lambda p: p.name)
    return [{"name": p.name, "size": p.stat().st_size} for p in files]


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (STATIC_DIR / "index.html").read_text()


@app.get("/api/voices")
def list_voices() -> dict:
    # Tag each voice with whether it's cached locally; the UI greys out the rest,
    # since an uncached voice can't be rendered offline (and we don't fetch on select).
    voices = [{**v, "available": voice_available(v["id"])} for v in VOICES]
    return {"voices": voices, "default": DEFAULT_VOICE}


@app.get("/api/files")
def list_files() -> dict:
    return {"files": _clips()}


@app.post("/api/generate")
def generate(req: GenerateRequest) -> dict:
    snippets = [s.strip() for s in req.snippets if s.strip()]
    if not snippets:
        raise HTTPException(400, "Add at least one non-empty snippet.")
    if req.voice not in VOICE_IDS:
        raise HTTPException(400, f"Unknown voice: {req.voice}")
    # Don't start a run we can't finish: an uncached voice needs a download, which
    # only works online. If it's not cached AND we're offline, bail early with a clear
    # message instead of wiping existing clips and crashing mid-synthesis. When online,
    # fall through — Kokoro fetches the voice on first use (this is how new voices
    # get downloaded, since the UI greys them out only while offline).
    if not voice_available(req.voice) and not hf_online():
        raise HTTPException(
            503,
            f"Voice '{req.voice}' isn't downloaded yet and you appear to be offline. "
            "Connect to the internet once to fetch it, then it works offline.",
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    # Fresh run: clear previous clips so numbering doesn't collide or pile up.
    for old in OUTPUT_DIR.glob("*.mp3"):
        old.unlink()

    for i, text in enumerate(snippets, start=1):
        name = f"{i:02d}-{_slug(text)}.mp3"
        synthesize(text, req.voice, OUTPUT_DIR / name, speed=req.speed)

    return {"files": _clips()}


@app.get("/audio/{name}")
def audio(name: str) -> FileResponse:
    # Guard against path traversal; only serve plain mp3 names from OUTPUT_DIR.
    if "/" in name or ".." in name or not name.endswith(".mp3"):
        raise HTTPException(400, "Bad file name.")
    path = OUTPUT_DIR / name
    if not path.is_file():
        raise HTTPException(404, "Not found.")
    return FileResponse(path, media_type="audio/mpeg", filename=name)
