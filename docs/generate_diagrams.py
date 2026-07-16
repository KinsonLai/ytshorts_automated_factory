"""Generate architecture and pipeline diagrams for the README.

Run:  python docs/generate_diagrams.py
Outputs:
  docs/architecture.png
  docs/pipeline.png
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

matplotlib.use("Agg")

OUTPUT_DIR = Path(__file__).resolve().parent

# -- palette --
BG = "#0d1117"
PANEL = "#161b22"
BORDER = "#30363d"
WHITE = "#e6edf3"
DIM = "#8b949e"
PURPLE = "#8b5cf6"
GREEN = "#3fb950"
BLUE = "#58a6ff"
ORANGE = "#d29922"
RED = "#f85149"
CYAN = "#39d0d8"


def _box(ax, x, y, w, h, text, color=BLUE, text_color=WHITE, fontsize=8, bold=False):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.08",
        facecolor=color, edgecolor=BORDER,
        linewidth=0.8, alpha=0.9,
    )
    ax.add_patch(box)
    weight = "bold" if bold else "normal"
    ax.text(x + w / 2, y + h / 2, text,
            ha="center", va="center", fontsize=fontsize,
            color=text_color, fontweight=weight, family="monospace")


def _arrow(ax, x1, y1, x2, y2, color=DIM):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.2))


def _darrow(ax, x1, y1, x2, y2, color=DIM):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="<->", color=color, lw=1.2))


# ============================================================
# Architecture Diagram
# ============================================================
def generate_architecture() -> Path:
    fig, ax = plt.subplots(1, 1, figsize=(14, 10))
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 140)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.text(70, 97, "Auto Video Creator -- System Architecture",
            ha="center", va="center", fontsize=15, color=WHITE, fontweight="bold")

    # -- Entry points --
    ax.text(70, 91, "Entry Points", ha="center", fontsize=9, color=DIM, fontweight="bold")
    _box(ax, 15, 84, 22, 5, "CLI (Typer)\navc generate", PURPLE, fontsize=7, bold=True)
    _box(ax, 42, 84, 22, 5, "REST API\n(FastAPI)", PURPLE, fontsize=7, bold=True)
    _box(ax, 69, 84, 22, 5, "Worker\n(ThreadPool)", PURPLE, fontsize=7, bold=True)
    _box(ax, 96, 84, 22, 5, "GUI\n(CustomTkinter)", PURPLE, fontsize=7, bold=True)

    # arrows down to orchestrator
    for cx in (26, 53, 80, 107):
        _arrow(ax, cx, 84, cx, 78)

    # -- Agent Orchestrator --
    _box(ax, 40, 71, 60, 6, "AgentOrchestrator", GREEN, fontsize=10, bold=True)
    ax.text(70, 68.5, "LLM tool-calling loop:  research -> submit_video_specification",
            ha="center", fontsize=7, color=DIM)

    # -- Pipeline layer --
    ax.text(70, 65, "Pipeline Stages", ha="center", fontsize=9, color=DIM, fontweight="bold")
    stages = [
        (3, 57, "research.py\nDuckDuckGo", BLUE),
        (18, 57, "tts.py\nEdge TTS", BLUE),
        (33, 57, "images.py\n3-tier fallback", BLUE),
        (48, 57, "music.py\nPixabay", BLUE),
        (63, 57, "subtitles.py\nResponsive", BLUE),
        (78, 57, "enrich.py\nOverlays", BLUE),
        (93, 57, "compose.py\nMoviePy+ffmpeg", ORANGE),
    ]
    for x, y, text, color in stages:
        _box(ax, x, y, 13, 5, text, color, fontsize=6)

    # arrows from orchestrator to pipeline
    for x in (10, 25, 40, 55, 70, 85, 100):
        _arrow(ax, 70, 71, x + 6.5, 62, color="#30363d")

    # arrow compose -> output
    _arrow(ax, 100, 57, 115, 57, color=GREEN)

    # -- Infrastructure layer --
    ax.text(70, 50, "Infrastructure", ha="center", fontsize=9, color=DIM, fontweight="bold")

    infra = [
        (3, 42, "config.py\npydantic-settings", CYAN),
        (18, 42, "logging.py\nstructlog", CYAN),
        (33, 42, "models/\nPydantic", CYAN),
        (48, 42, "storage/\nSQLAlchemy", RED),
        (63, 42, "upload/\nYouTube API", RED),
        (78, 42, "editor/\nffmpeg", ORANGE),
        (93, 42, "queue/\nWorker", PURPLE),
    ]
    for x, y, text, color in infra:
        _box(ax, x, y, 13, 5, text, color, fontsize=6)

    # dashed connections: infrastructure used by pipeline/orchestrator
    for x in (10, 25, 40, 55, 70, 85, 100):
        ax.plot([x + 6.5, x + 6.5], [42, 57], color="#30363d", lw=0.5,
                linestyle=":", alpha=0.4)

    # -- External services --
    ax.text(70, 35, "External Services", ha="center", fontsize=9, color=DIM, fontweight="bold")
    ext = [
        (3, 27, "OpenRouter\nLLM API", "#1f6feb"),
        (18, 27, "DuckDuckGo\nSearch", "#1f6feb"),
        (33, 27, "Pixabay\nImages+Music", "#1f6feb"),
        (48, 27, "Pexels\nImages", "#1f6feb"),
        (63, 27, "Microsoft\nEdge TTS", "#1f6feb"),
        (78, 27, "YouTube\nData API v3", "#1f6feb"),
        (93, 27, "ffmpeg\nffprobe", "#1f6feb"),
    ]
    for x, y, text, color in ext:
        _box(ax, x, y, 13, 5, text, color, fontsize=6)

    # arrows infrastructure -> external
    _darrow(ax, 10, 27, 10, 42, color="#30363d")
    _darrow(ax, 25, 27, 25, 42, color="#30363d")
    _darrow(ax, 40, 27, 40, 42, color="#30363d")
    _darrow(ax, 55, 27, 55, 42, color="#30363d")
    _darrow(ax, 70, 27, 70, 42, color="#30363d")
    _darrow(ax, 85, 27, 85, 42, color="#30363d")
    _darrow(ax, 100, 27, 100, 42, color="#30363d")

    # -- Data flow legend --
    _box(ax, 3, 15, 13, 4, "Entry", PURPLE, fontsize=6)
    _box(ax, 18, 15, 13, 4, "Orchestrator", GREEN, fontsize=6)
    _box(ax, 33, 15, 13, 4, "Pipeline", BLUE, fontsize=6)
    _box(ax, 48, 15, 13, 4, "Infrastructure", CYAN, fontsize=6)
    _box(ax, 63, 15, 13, 4, "External", "#1f6feb", fontsize=6)

    # -- Output --
    _box(ax, 108, 54, 25, 6, "outputs/\nfinal_short.mp4", GREEN, fontsize=7, bold=True)
    _arrow(ax, 120, 54, 120, 27, color=GREEN)
    _box(ax, 108, 20, 25, 5, "YouTube\nUploaded", "#da3633", fontsize=7, bold=True)

    ax.text(
        70, 8,
        "Data flows top-down: entry points trigger the orchestrator, which calls pipeline stages,",
        ha="center", fontsize=7, color=DIM,
    )
    ax.text(
        70, 5.5,
        "which depend on infrastructure modules, which communicate with external services.",
        ha="center", fontsize=7, color=DIM,
    )

    out = OUTPUT_DIR / "architecture.png"
    fig.savefig(out, dpi=200, facecolor=BG, bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)
    return out


# ============================================================
# Pipeline Flow Diagram
# ============================================================
def generate_pipeline() -> Path:
    fig, ax = plt.subplots(1, 1, figsize=(16, 6))
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 160)
    ax.set_ylim(0, 50)
    ax.axis("off")

    ax.text(80, 47, "Auto Video Creator -- Generation Pipeline",
            ha="center", va="center", fontsize=14, color=WHITE, fontweight="bold")

    # main pipeline steps (horizontal)
    steps = [
        (3,  "1. Research",       "DuckDuckGo\nsearch_trends()",     BLUE),
        (22, "2. Script",         "LLM tool-call\nsubmit_spec()",    GREEN),
        (41, "3. TTS",            "Edge TTS\naudio + SRT",           BLUE),
        (60, "4. Images",         "Pixabay->Pexels\n->DDG dedup",    BLUE),
        (79, "5. Music",          "Pixabay music\ndownload",         BLUE),
        (98, "6. Compose",        "MoviePy\n9:16 + overlays",        ORANGE),
        (117, "7. Upload",        "YouTube API\nOAuth + publish",    RED),
    ]

    y_main = 30
    for x, label, desc, color in steps:
        _box(ax, x, y_main, 16, 7, f"{label}\n{desc}", color, fontsize=6, bold=True)

    # arrows between main steps
    for i in range(len(steps) - 1):
        x_end = steps[i + 1][0]
        _arrow(ax, steps[i][0] + 16, y_main + 3.5, x_end, y_main + 3.5, color=GREEN)

    # final output
    _box(
        ax, 137, y_main, 16, 7,
        "Output\nfinal_short.mp4\n+ YouTube URL", GREEN, fontsize=6, bold=True,
    )
    _arrow(ax, 133, y_main + 3.5, 137, y_main + 3.5, color=GREEN)

    # -- parallel inputs to compose step --
    ax.text(106, 20, "Enrichment Overlays", ha="center", fontsize=7, color=DIM, fontweight="bold")
    enrich = [
        (98, 12, "Countdown\nTimer", PURPLE),
        (98, 4,  "Quiz Q&A\nReveal", PURPLE),
    ]
    for x, y, text, color in enrich:
        _box(ax, x, y, 14, 5, text, color, fontsize=5)

    _arrow(ax, 106, 12, 106, y_main, color="#30363d")
    _arrow(ax, 106, 9, 106, y_main, color="#30363d")

    # subtitle overlay feeds compose
    _box(ax, 79, 12, 14, 5, "Subtitles\nWord-synced", PURPLE, fontsize=5)
    _arrow(ax, 86, 17, 100, y_main, color="#30363d")

    # hook text feeds compose
    _box(ax, 60, 12, 14, 5, "Hook Text\n1.8s overlay", PURPLE, fontsize=5)
    _arrow(ax, 67, 17, 100, y_main, color="#30363d")

    # -- database persistence --
    _box(ax, 22, 12, 14, 5, "SQLite\nspec persisted", RED, fontsize=5)
    _arrow(ax, 29, 17, 29, y_main, color="#30363d")

    # background video feeds compose
    _box(ax, 41, 12, 14, 5, "BG Video\nRandom chunks", ORANGE, fontsize=5)
    _arrow(ax, 48, 17, 100, y_main, color="#30363d")

    # -- legend --
    _box(ax, 3, 4, 12, 3, "Pipeline", BLUE, fontsize=5)
    _box(ax, 17, 4, 12, 3, "Overlay", PURPLE, fontsize=5)
    _box(ax, 31, 4, 12, 3, "Storage", RED, fontsize=5)
    _box(ax, 45, 4, 12, 3, "External", ORANGE, fontsize=5)

    out = OUTPUT_DIR / "pipeline.png"
    fig.savefig(out, dpi=200, facecolor=BG, bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)
    return out


if __name__ == "__main__":
    arch = generate_architecture()
    print(f"Architecture diagram: {arch}")
    pipe = generate_pipeline()
    print(f"Pipeline diagram: {pipe}")
