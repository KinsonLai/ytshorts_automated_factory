FROM python:3.12-slim AS base

# ffmpeg and ffprobe are required for video processing
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg imagemagick && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install dependencies first for better layer caching
COPY pyproject.toml ./
RUN pip install --no-cache-dir -e ".[dev]"

# Copy source
COPY src/ ./src/
COPY prompts/ ./prompts/
COPY .env.example ./.env.example

EXPOSE 8000

# Default: start the API server
CMD ["python", "-m", "avc.api.serve"]
