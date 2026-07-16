# Auto Video Creator

Autonomous AI-driven pipeline for researching, scripting, rendering, and
publishing short-form video content. The agent researches trending topics via
web search, writes a script, generates a voiceover, sources royalty-free
images, composites a 9:16 video with subtitles and engagement overlays, and
uploads it to YouTube -- all from a single API call or CLI command.

Built with a clean-architecture package structure, FastAPI REST interface,
SQLite persistence, background job queue, and Docker support.

---

## Desktop GUI

The optional CustomTkinter desktop app lets you research, generate, and publish
Shorts from a single window -- no CLI required. It shares the same orchestrator,
storage, and queue as the API, so jobs, specs, and provider status stay in sync.

![AVC Desktop GUI](docs/app_screenshot.png)

```bash
pip install avc[gui]
avc-gui
```

---

## Architecture

![System Architecture](docs/architecture.png)

### Package Layout

```
src/avc/
  config.py          # Pydantic-settings (env-based config)
  logging.py         # structlog structured logging
  models/            # Pydantic data models (VideoSpec, Job, Enrichment)
  agent/             # LLM orchestration with tool-calling
    orchestrator.py  # The AgentOrchestrator: generate -> render -> upload
    tools.py         # JSON schemas for LLM function-calling
    prompts.py       # System prompt management (prompts/skills.md)
  pipeline/          # Video generation pipeline stages
    research.py      # DuckDuckGo trend search
    tts.py           # Microsoft Edge TTS with word-level SRT
    images.py        # 3-tier image fallback (Pixabay -> Pexels -> DDG)
    music.py         # Royalty-free music from Pixabay
    subtitles.py     # Responsive subtitle rendering
    enrich.py        # Countdown, quiz, progress bar, watermark
    compose.py       # Full video compositing (MoviePy + ffmpeg)
  upload/            # YouTube Data API v3 with multi-account OAuth
  editor/            # FFmpeg-based video editing (trim, effects)
  storage/           # SQLAlchemy ORM + repository pattern
  api/               # FastAPI REST API
    routes/          # Jobs, Specs, Accounts, Health endpoints
  queue/             # Background worker (ThreadPoolExecutor)
  cli/               # Typer CLI (avc generate, avc serve, avc worker)
  gui/               # Optional CustomTkinter desktop GUI
```

### Pipeline Flow

![Generation Pipeline](docs/pipeline.png)

1. **Research** -- `search_trends` queries DuckDuckGo for recent viral content
2. **Script** -- the LLM calls `submit_video_specification` with title, script,
   hook text, description, and image queries
3. **TTS** -- Microsoft Edge TTS generates audio + word-level SRT subtitles
4. **Images** -- unique images sourced with content-hash deduplication
5. **Music** -- optional royalty-free background music from Pixabay
6. **Compose** -- MoviePy assembles random background chunks, 9:16 crop,
   hook overlay, synced subtitles, images at segment boundaries, enrichment
7. **Upload** -- YouTube Data API v3 with OAuth token auto-refresh

---

## Quick Start

### Prerequisites

- Python 3.11+
- ffmpeg / ffprobe on your PATH
- ImageMagick (Windows only)

### Installation

```bash
git clone https://github.com/KinsonLai/ytshorts_automated_factory.git
cd ytshorts_automated_factory

python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### Configuration

```bash
cp .env.example .env
# Edit .env with your API keys
```

Required API keys:
- **OpenRouter** -- https://openrouter.ai/keys
- **Pixabay** (optional) -- https://pixabay.com/api/docs/
- **Pexels** (optional) -- https://www.pexels.com/api/
- **Google OAuth** -- Create a project in Google Cloud Console, enable
  YouTube Data API v3, download the client secret JSON as `client_secret.json`

### Usage

**CLI:**
```bash
avc generate                              # full generation cycle
avc generate -i "focus on AI news"        # with custom instructions
avc generate --no-upload                  # skip YouTube upload
avc list-jobs                             # view recent jobs
```

**REST API:**
```bash
avc serve                                 # start API on :8000
# Create a job:
curl -X POST http://localhost:8000/api/v1/jobs \
  -H "Content-Type: application/json" \
  -d '{"custom_instructions": "", "auto_upload": true}'
# Check status:
curl http://localhost:8000/api/v1/jobs/{job_id}
```

**Background Worker:**
```bash
avc worker                                # start the worker process
```

**Docker:**
```bash
cd docker
docker-compose up -d                      # starts API + worker
```

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/api/v1/jobs` | Create a generation job |
| GET | `/api/v1/jobs` | List recent jobs |
| GET | `/api/v1/jobs/{id}` | Get job status |
| POST | `/api/v1/jobs/{id}/cancel` | Cancel a pending job |
| GET | `/api/v1/specs` | List video specs |
| GET | `/api/v1/specs/{id}` | Get a specific spec |
| GET | `/api/v1/accounts` | List YouTube accounts |
| POST | `/api/v1/accounts` | Add a YouTube account |
| DELETE | `/api/v1/accounts/{name}` | Remove an account |

Interactive docs available at `/docs` (Swagger) and `/redoc` (ReDoc).

---

## Configuration

All settings are managed via environment variables with the `AVC_` prefix.
See `.env.example` for the full list. Key settings:

| Variable | Default | Description |
|----------|---------|-------------|
| `AVC_OPENROUTER_API_KEY` | | OpenRouter API key |
| `AVC_AI_MODEL` | `deepseek/deepseek-v4-flash` | LLM model |
| `AVC_AUTO_UPLOAD` | `true` | Auto-upload to YouTube |
| `AVC_DATABASE_URL` | `sqlite:///avc.db` | Database connection string |
| `AVC_API_PORT` | `8000` | API server port |
| `AVC_WORKER_CONCURRENCY` | `2` | Background worker threads |
| `AVC_LOG_LEVEL` | `INFO` | Logging level |
| `AVC_LOG_FORMAT` | `console` | `console` or `json` |

---

## Testing

```bash
pytest tests/ -v --cov=avc --cov-report=term-missing
ruff check src/ tests/
mypy src/avc/
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.11+ |
| AI / LLM | OpenRouter API (OpenAI SDK) |
| TTS | Microsoft Edge TTS |
| Video | MoviePy, ffmpeg |
| Images | Pixabay, Pexels, DuckDuckGo |
| Upload | YouTube Data API v3 |
| Config | pydantic-settings |
| Logging | structlog |
| API | FastAPI, Uvicorn |
| Database | SQLAlchemy, SQLite |
| CLI | Typer, Rich |
| Container | Docker |

---

## License

MIT -- see [LICENSE](LICENSE).
