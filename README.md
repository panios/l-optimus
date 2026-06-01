# Local Voiceover

A minimal, fully-offline text-to-speech tool for making video voiceovers. Type
your narration as snippets, click **Generate**, and get one numbered MP3 per
snippet — ready to drop into your video editor.

Runs entirely locally with [Kokoro](https://github.com/hexgrad/kokoro) TTS in
Docker. No cloud, no API keys. (The TTS model downloads once on first use, then
works offline.)

![L-Optimus — local text-to-speech UI](docs/screenshot.png)

## Run

```bash
docker compose up --build
```

Then open **http://localhost:8000**.

The first generation downloads the voice model (a few hundred MB) — give it a
minute. After that it's instant and offline.

## How it works

- Each snippet you enter becomes one clip: `01-first-words.mp3`, `02-…`, in order.
- Clips are written to `./output/` on your machine.
- **Generating replaces the previous set of clips** (one voiceover at a time).
- Pick a voice (US/UK, male/female) and speaking speed at the top.

## Stop

```bash
docker compose down
```

## Security / scope

This is a **local, single-user tool with no authentication**. The default
`docker compose` setup maps it to `localhost:8000`, so it's only reachable from
your own machine — which is the intended use.

**Do not expose port 8000 to a public or shared network.** The API writes and
deletes files in `./output/` and runs the TTS model with no access control;
anyone who can reach the port can do the same. Don't change the port mapping to
`0.0.0.0` or put it behind a public reverse proxy without adding your own auth.

## Notes

- **CPU only.** macOS Docker has no GPU access, so synthesis runs on CPU — fine
  for voiceovers, which you generate once rather than in real time.
- **Where files go:** `./output/`. Safe to delete; the next run regenerates.
- **Voices** are a curated subset in `app/voices.py`; Kokoro ships many more if
  you want to add them.
