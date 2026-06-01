FROM python:3.11-slim

# System deps:
#   espeak-ng -> Kokoro's phonemizer backend (required)
#   ffmpeg    -> MP3 encoding via pydub
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
        espeak-ng \
        ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Cache the downloaded Kokoro model under a path we mount as a volume,
# so it's fetched once and then works fully offline.
ENV HF_HOME=/cache/huggingface

WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
