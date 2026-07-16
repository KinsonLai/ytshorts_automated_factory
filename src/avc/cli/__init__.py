"""Command-line interface for the Auto Video Creator.

Usage::

    avc generate                   # run a full generation cycle
    avc generate --instructions "focus on AI news"
    avc list-jobs                  # show recent jobs
    avc serve                      # start the REST API
"""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from avc import __version__
from avc.logging import setup_logging

app = typer.Typer(
    name="avc",
    help="Auto Video Creator -- autonomous short-form video generation.",
    no_args_is_help=True,
)
console = Console()


@app.command()
def generate(
    instructions: str = typer.Option(
        "", "--instructions", "-i", help="Custom instructions for the agent"
    ),
    model: str | None = typer.Option(
        None, "--model", "-m", help="Override the AI model"
    ),
    no_upload: bool = typer.Option(
        False, "--no-upload", help="Skip YouTube upload"
    ),
) -> None:
    """Run a full generation cycle: research -> script -> render -> upload."""
    setup_logging()
    from avc.agent.orchestrator import AgentOrchestrator
    from avc.config import settings

    settings.auto_upload = not no_upload
    agent = AgentOrchestrator(model=model)
    console.print("[bold cyan]Generating video specification...[/]")

    spec = agent.generate_spec(custom_instructions=instructions)
    if not spec:
        console.print("[bold red]Failed to generate specification.[/]")
        raise typer.Exit(1)

    console.print(f"[green]Spec created:[/] {spec.title}")
    console.print(f"  Hook: {spec.hook_text}")
    console.print(f"  Script: {spec.script[:80]}...")

    console.print("[bold cyan]Rendering video...[/]")
    output = agent.render(spec)
    console.print(f"[green]Rendered:[/] {output}")

    if settings.auto_upload:
        console.print("[bold cyan]Uploading to YouTube...[/]")
        result = agent.upload(spec, output)
        if result:
            console.print(f"[bold green]Uploaded:[/] {result[1]}")

    console.print("[bold green]Done![/]")


@app.command(name="list-jobs")
def list_jobs(
    limit: int = typer.Option(20, "--limit", "-n", help="Number of jobs to show"),
) -> None:
    """List recent jobs from the database."""
    setup_logging()
    from avc.storage.repository import init_db, job_repo

    init_db()
    jobs = job_repo.list_all(limit)
    if not jobs:
        console.print("[yellow]No jobs found.[/]")
        return

    table = Table(title="Recent Jobs")
    table.add_column("ID", style="cyan")
    table.add_column("Status", style="magenta")
    table.add_column("Progress")
    table.add_column("Created")
    table.add_column("URL")

    for job in jobs:
        table.add_row(
            job.id,
            job.status.value,
            f"{job.progress * 100:.0f}%",
            job.created_at.strftime("%Y-%m-%d %H:%M"),
            job.youtube_url or "-",
        )
    console.print(table)


@app.command()
def serve() -> None:
    """Start the REST API server."""
    from avc.api.serve import main as serve_main
    serve_main()


@app.command()
def worker() -> None:
    """Start the background worker process."""
    from avc.queue.worker import main as worker_main
    worker_main()


@app.callback()
def main() -> None:
    """Auto Video Creator -- autonomous short-form video generation pipeline."""
    console.print(f"[dim]Auto Video Creator v{__version__}[/]")


if __name__ == "__main__":
    app()
