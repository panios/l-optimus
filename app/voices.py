# A small curated set of clear English voices, grouped for the UI.
# Full list lives in the Kokoro model; these are good defaults for narration.
# Each voice's first letter encodes language: 'a' = US English, 'b' = UK English.

VOICES = [
    {"id": "af_heart", "label": "Heart — US female (warm)", "lang": "a"},
    {"id": "af_bella", "label": "Bella — US female", "lang": "a"},
    {"id": "af_nicole", "label": "Nicole — US female (soft)", "lang": "a"},
    {"id": "am_michael", "label": "Michael — US male", "lang": "a"},
    {"id": "am_puck", "label": "Puck — US male (bright)", "lang": "a"},
    {"id": "bf_emma", "label": "Emma — UK female", "lang": "b"},
    {"id": "bm_george", "label": "George — UK male (butler)", "lang": "b"},
    {"id": "bm_daniel", "label": "Daniel — UK male", "lang": "b"},
    {"id": "bm_fable", "label": "Fable — UK male", "lang": "b"},
    {"id": "bm_lewis", "label": "Lewis — UK male", "lang": "b"},
]

VOICE_IDS = {v["id"] for v in VOICES}
DEFAULT_VOICE = "af_heart"


def lang_for(voice_id: str) -> str:
    """Kokoro needs the language code that matches the voice's accent."""
    for v in VOICES:
        if v["id"] == voice_id:
            return v["lang"]
    return "a"
