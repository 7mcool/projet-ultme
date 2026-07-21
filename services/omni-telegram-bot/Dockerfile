FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    # Cache des modeles Whisper DANS le volume persistant ./data:/app/data :
    # telecharge UNE fois (base = 148 Mo), jamais re-telecharge au redemarrage.
    HF_HOME=/app/data/models \
    OMP_NUM_THREADS=1

# NOTE ffmpeg : AUCUN paquet systeme n'est requis pour transcrire. faster-whisper decode
# l'audio via `av` (PyAV), et la roue PyAV embarque son propre FFmpeg (avcodec/avformat/
# avutil/swresample + libopus). Verifie : encodage puis decodage d'un OGG/Opus — le format
# des vocaux Telegram — sans binaire ffmpeg sur la machine.

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot ./bot
RUN mkdir -p /app/data/models

CMD ["python", "-m", "bot.main"]
