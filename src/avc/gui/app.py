"""CustomTkinter desktop interface for the Auto Video Creator.

The GUI is an optional dependency (``pip install avc[gui]``).  It wraps the
same orchestrator, storage, and queue modules used by the CLI and API, so a
creator can kick off a Short, watch its progress, and browse past specs from a
single window.
"""

from __future__ import annotations

import threading
from datetime import datetime
from pathlib import Path

import customtkinter as ctk

from avc.config import settings
from avc.logging import get_logger
from avc.models.job import Job, JobStatus
from avc.models.video_spec import VideoSpec
from avc.storage.repository import init_db, job_repo, spec_repo

log = get_logger(__name__)

_STATUS_COLORS: dict[JobStatus, str] = {
    JobStatus.PENDING: "#8a8d93",
    JobStatus.RUNNING: "#3b82f6",
    JobStatus.COMPLETED: "#22c55e",
    JobStatus.FAILED: "#ef4444",
    JobStatus.CANCELLED: "#f59e0b",
}

_PROVIDER_LABELS: dict[str, str] = {
    "openrouter_api_key": "OpenRouter (LLM)",
    "pixabay_api_key": "Pixabay (images/music)",
    "pexels_api_key": "Pexels (images)",
}


class App(ctk.CTk):
    """Main application window."""

    def __init__(self) -> None:
        super().__init__()
        self.title("AVC — AI Video Creator")
        self.geometry("1000x720")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        init_db()
        self._build_header()
        self._build_controls()
        self._build_tabs()
        self._refresh_jobs()
        self._refresh_specs()
        self._refresh_settings()

    # ------------------------------------------------------------------ UI
    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, height=70, fg_color=("gray18", "gray18"))
        header.pack(fill="x", padx=12, pady=(12, 6))
        ctk.CTkLabel(
            header, text="Auto Video Creator", font=ctk.CTkFont(size=22, weight="bold")
        ).pack(side="left", padx=16)
        ctk.CTkLabel(
            header,
            text="Research · Script · Render · Publish, autonomously",
            text_color="gray60",
        ).pack(side="left", padx=8)

    def _build_controls(self) -> None:
        panel = ctk.CTkFrame(self)
        panel.pack(fill="x", padx=12, pady=6)

        ctk.CTkLabel(panel, text="Topic / niche", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(12, 2)
        )
        self.topic = ctk.CTkEntry(
            panel, placeholder_text="e.g. why electric cars lose range in winter"
        )
        self.topic.pack(fill="x", padx=16, pady=(0, 10))

        ctk.CTkLabel(
            panel, text="Custom instructions (optional)", font=ctk.CTkFont(weight="bold")
        ).pack(anchor="w", padx=16, pady=(0, 2))
        self.instructions = ctk.CTkTextbox(panel, height=60)
        self.instructions.pack(fill="x", padx=16, pady=(0, 10))

        opts = ctk.CTkFrame(panel, fg_color="transparent")
        opts.pack(fill="x", padx=16, pady=(0, 10))
        self.auto_upload = ctk.CTkSwitch(opts, text="Auto-upload to YouTube")
        self.auto_upload.select()
        self.auto_upload.pack(side="left")

        self.generate_btn = ctk.CTkButton(
            opts, text="Generate Short", command=self._on_generate, width=160
        )
        self.generate_btn.pack(side="right")

        self.progress = ctk.CTkProgressBar(panel)
        self.progress.set(0)
        self.progress.pack(fill="x", padx=16, pady=(0, 6))
        self.status = ctk.CTkLabel(panel, text="Idle", text_color="gray60")
        self.status.pack(anchor="w", padx=16, pady=(0, 12))

    def _build_tabs(self) -> None:
        self.tabs = ctk.CTkTabview(self)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.tabs.add("Jobs")
        self.tabs.add("Specs")
        self.tabs.add("Settings")

        self.jobs_frame = ctk.CTkScrollableFrame(self.tabs.tab("Jobs"))
        self.jobs_frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.specs_frame = ctk.CTkScrollableFrame(self.tabs.tab("Specs"))
        self.specs_frame.pack(fill="both", expand=True, padx=8, pady=8)

    # -------------------------------------------------------------- actions
    def _on_generate(self) -> None:
        topic = self.topic.get().strip()
        if not topic:
            self.status.configure(text="Enter a topic first", text_color="#ef4444")
            return
        self.generate_btn.configure(state="disabled")
        self.progress.set(0.05)
        self.status.configure(text="Queued…", text_color="#3b82f6")

        thread = threading.Thread(target=self._run_job, args=(topic,), daemon=True)
        thread.start()

    def _run_job(self, topic: str) -> None:
        from avc.agent.orchestrator import AgentOrchestrator

        try:
            agent = AgentOrchestrator()
            self.after(0, lambda: self.status.configure(text="Researching…"))
            spec = agent.generate_spec(custom_instructions=topic)
            if not spec:
                raise RuntimeError("Agent produced no spec")
            self.after(0, lambda: self.progress.set(0.4))
            self.after(0, lambda: self.status.configure(text="Rendering video…"))
            output = agent.render(spec)
            if self.auto_upload.get():
                self.after(0, lambda: self.status.configure(text="Uploading…"))
                agent.upload(spec, output)
            self.after(0, lambda: self.progress.set(1.0))
            self.after(0, lambda: self.status.configure(
                text=f"Done → {Path(output).name}", text_color="#22c55e"
            ))
        except Exception as exc:  # noqa: BLE001 - surface any failure in the UI
            error_msg = str(exc)
            log.error("gui.job_error", error=error_msg)
            self.after(0, lambda: self.status.configure(
                text=f"Error: {error_msg}", text_color="#ef4444"
            ))
        finally:
            self.after(0, lambda: self.generate_btn.configure(state="normal"))
            self.after(0, self._refresh_jobs)
            self.after(0, self._refresh_specs)

    # --------------------------------------------------------------- refresh
    def _refresh_jobs(self) -> None:
        for child in self.jobs_frame.winfo_children():
            child.destroy()
        jobs = job_repo.list_all(limit=20)
        if not jobs:
            ctk.CTkLabel(
                self.jobs_frame, text="No jobs yet — generate your first Short."
            ).pack(padx=8, pady=8)
            return
        for job in jobs:
            self._job_row(job)

    def _job_row(self, job: Job) -> None:
        row = ctk.CTkFrame(self.jobs_frame)
        row.pack(fill="x", padx=4, pady=4)
        ctk.CTkLabel(
            row, text=job.id[:8], width=70, font=ctk.CTkFont(weight="bold")
        ).pack(side="left", padx=8)
        dot = ctk.CTkFrame(
            row, width=12, height=12, corner_radius=6,
            fg_color=_STATUS_COLORS[job.status],
        )
        dot.pack(side="left", padx=(0, 8))
        ctk.CTkLabel(row, text=job.status.value, width=90).pack(side="left")
        ctk.CTkLabel(row, text=f"{job.progress * 100:.0f}%", width=50).pack(side="left")
        if job.youtube_url:
            ctk.CTkButton(
                row, text="Open", width=70,
                command=lambda u=job.youtube_url: self._open(u),
            ).pack(side="right", padx=8)

    def _refresh_specs(self) -> None:
        for child in self.specs_frame.winfo_children():
            child.destroy()
        specs = spec_repo.list_all(limit=20)
        if not specs:
            ctk.CTkLabel(
                self.specs_frame, text="No specs generated yet."
            ).pack(padx=8, pady=8)
            return
        for spec in specs:
            self._spec_card(spec)

    def _spec_card(self, spec: VideoSpec) -> None:
        card = ctk.CTkFrame(self.specs_frame)
        card.pack(fill="x", padx=4, pady=4)
        ctk.CTkLabel(
            card, text=spec.title, font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", padx=10, pady=(8, 2))
        ctk.CTkLabel(
            card, text=spec.hook_text, text_color="gray70", wraplength=860,
        ).pack(anchor="w", padx=10, pady=(0, 8))

    def _refresh_settings(self) -> None:
        tab = self.tabs.tab("Settings")
        for child in tab.winfo_children():
            child.destroy()
        ctk.CTkLabel(
            tab, text="Provider configuration", font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=16, pady=(12, 8))
        for key, label in _PROVIDER_LABELS.items():
            configured = bool(getattr(settings, key, None))
            row = ctk.CTkFrame(tab, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=3)
            ctk.CTkLabel(row, text=label, width=240).pack(side="left")
            ctk.CTkLabel(
                row,
                text="● configured" if configured else "○ not set",
                text_color="#22c55e" if configured else "gray55",
            ).pack(side="left")
        ctk.CTkLabel(
            tab, text=f"Worker concurrency: {settings.worker_concurrency}",
            text_color="gray70",
        ).pack(anchor="w", padx=16, pady=(12, 4))
        ctk.CTkLabel(
            tab, text=f"Database: {settings.database_url}", text_color="gray70",
        ).pack(anchor="w", padx=16, pady=(0, 4))

    @staticmethod
    def _open(url: str) -> None:
        import webbrowser

        webbrowser.open(url)


def seed_demo_data() -> None:
    """Populate the database with sample jobs/specs for screenshots & demos."""
    init_db()
    sample_specs = [
        VideoSpec(
            id="spec-ev-winter",
            title="Why EVs Lose Range in Winter (and How to Beat It)",
            hook_text="Your Tesla just lost 30% range",
            script="Cold batteries are chemically sluggish…",
            description="A data-driven explainer on winter EV range loss.",
            image_query="electric car snow winter",
            created_at=datetime(2026, 1, 12, 9, 30),
        ),
        VideoSpec(
            id="spec-productivity",
            title="The 3-Minute Productivity System That Actually Sticks",
            hook_text="Stop planning. Start shipping.",
            script="Most productivity systems fail because…",
            description="A no-fluff productivity framework for builders.",
            image_query="minimal desk workspace",
            created_at=datetime(2026, 1, 11, 18, 5),
        ),
    ]
    for spec in sample_specs:
        spec_repo.create(spec)

    states = [
        ("a1b2c3d4", JobStatus.COMPLETED, 1.0, "https://youtu.be/demo1"),
        ("e5f6a7b8", JobStatus.RUNNING, 0.42, None),
        ("c9d0e1f2", JobStatus.PENDING, 0.0, None),
        ("b3c4d5e6", JobStatus.FAILED, 0.0, None),
    ]
    for job_id, status, progress, url in states:
        job_repo.create(
            Job(id=job_id, status=JobStatus.PENDING, created_at=datetime(2026, 1, 12, 9, 30))
        )
        job_repo.update_status(
            job_id, status, progress=progress, youtube_url=url,
            video_spec_id=sample_specs[0].id if status == JobStatus.COMPLETED else None,
        )


if __name__ == "__main__":
    seed_demo_data()
    App().mainloop()
