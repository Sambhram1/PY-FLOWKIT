"""Command-line interface for PyFlowKit."""

import os
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from pyflowkit.engine.dag import DAG
from pyflowkit.engine.pipeline import Pipeline

app = typer.Typer(
    name="pyflow",
    help="PyFlowKit - A CLI-first data/AI workflow builder",
    add_completion=False,
)
console = Console()


@app.command()
def new(
    name: str = typer.Argument(..., help="Name of the new pipeline project"),
    template: str = typer.Option("basic", "--template", "-t", help="Project template"),
    path: Optional[Path] = typer.Option(None, "--path", "-p", help="Project path"),
) -> None:
    """Create a new pipeline project."""
    from pyflowkit.templates import create_project

    project_path = path or Path.cwd() / name

    if project_path.exists():
        console.print(f"❌ Directory {project_path} already exists", style="red")
        raise typer.Exit(1)

    try:
        create_project(name, template, project_path)
        console.print(f"✅ Created project '{name}' at {project_path}", style="green")
        console.print(f"\nNext steps:")
        console.print(f"  cd {project_path}")
        console.print(f"  pyflow run")
    except Exception as e:
        console.print(f"❌ Failed to create project: {e}", style="red")
        raise typer.Exit(1)


@app.command()
def add(
    step_type: str = typer.Option(..., "--type", help="Type of step to add"),
    interactive: bool = typer.Option(True, "--interactive/--no-interactive", help="Interactive mode"),
) -> None:
    """Add a new step to the pipeline."""
    from pyflowkit.engine.step_registry import get_available_steps
    from pyflowkit.interactive import add_step_interactive

    # Check if we're in a pipeline project
    if not Path("pipeline.toml").exists():
        console.print("❌ No pipeline.toml found. Run 'pyflow new' first.", style="red")
        raise typer.Exit(1)

    available_steps = get_available_steps()
    if step_type not in available_steps:
        console.print(f"❌ Unknown step type: {step_type}", style="red")
        console.print(f"Available types: {', '.join(available_steps.keys())}")
        raise typer.Exit(1)

    try:
        if interactive:
            add_step_interactive(step_type)
        else:
            # Non-interactive mode would require additional parameters
            console.print("Non-interactive mode not yet implemented", style="yellow")
            raise typer.Exit(1)

        console.print(f"✅ Added {step_type} step to pipeline", style="green")
    except Exception as e:
        console.print(f"❌ Failed to add step: {e}", style="red")
        raise typer.Exit(1)


@app.command()
def run(
    config: Path = typer.Option(Path("pipeline.toml"), "--config", "-c", help="Pipeline config file"),
    watch: bool = typer.Option(False, "--watch", "-w", help="Watch for file changes"),
    step: Optional[str] = typer.Option(None, "--step", "-s", help="Run specific step only"),
) -> None:
    """Execute the pipeline."""
    from pyflowkit.engine.runner import PipelineRunner

    if not config.exists():
        console.print(f"❌ Pipeline config not found: {config}", style="red")
        raise typer.Exit(1)

    try:
        runner = PipelineRunner(config)

        if watch:
            console.print("🔄 Watching for changes... (Ctrl+C to stop)", style="blue")
            runner.run_with_watch()
        else:
            if step:
                runner.run_step(step)
            else:
                runner.run()

        console.print("✅ Pipeline completed successfully", style="green")
    except KeyboardInterrupt:
        console.print("\n⏹️  Pipeline execution stopped", style="yellow")
    except Exception as e:
        console.print(f"❌ Pipeline execution failed: {e}", style="red")
        raise typer.Exit(1)


@app.command()
def viz(
    config: Path = typer.Option(Path("pipeline.toml"), "--config", "-c", help="Pipeline config file"),
) -> None:
    """Open TUI DAG viewer."""
    try:
        from pyflowkit.ui.tui import DAGViewer
    except ImportError:
        console.print(
            "❌ Textual not installed. Install with: pip install pyflowkit[viz]",
            style="red"
        )
        raise typer.Exit(1)

    if not config.exists():
        console.print(f"❌ Pipeline config not found: {config}", style="red")
        raise typer.Exit(1)

    try:
        pipeline = Pipeline.from_toml(config)
        dag = DAG.from_pipeline(pipeline)
        
        app = DAGViewer(dag)
        app.run()
    except Exception as e:
        console.print(f"❌ Failed to open DAG viewer: {e}", style="red")
        raise typer.Exit(1)


@app.command()
def status(
    config: Path = typer.Option(Path("pipeline.toml"), "--config", "-c", help="Pipeline config file"),
) -> None:
    """Show pipeline status and step information."""
    if not config.exists():
        console.print(f"❌ Pipeline config not found: {config}", style="red")
        raise typer.Exit(1)

    try:
        pipeline = Pipeline.from_toml(config)
        dag = DAG.from_pipeline(pipeline)

        # Create status table
        table = Table(title="Pipeline Status")
        table.add_column("Step ID", style="cyan")
        table.add_column("Type", style="magenta")
        table.add_column("Status", style="green")
        table.add_column("Dependencies")

        for step in dag.steps:
            deps = ", ".join(step.depends_on) if step.depends_on else "None"
            status = "✅ Ready" if not step.depends_on else "⏳ Waiting"
            table.add_row(step.id, step.type, status, deps)

        console.print(table)

    except Exception as e:
        console.print(f"❌ Failed to get pipeline status: {e}", style="red")
        raise typer.Exit(1)


@app.command()
def validate(
    config: Path = typer.Option(Path("pipeline.toml"), "--config", "-c", help="Pipeline config file"),
) -> None:
    """Validate pipeline configuration."""
    if not config.exists():
        console.print(f"❌ Pipeline config not found: {config}", style="red")
        raise typer.Exit(1)

    try:
        pipeline = Pipeline.from_toml(config)
        dag = DAG.from_pipeline(pipeline)
        
        # Validate DAG
        issues = dag.validate()
        
        if not issues:
            console.print("✅ Pipeline configuration is valid", style="green")
        else:
            console.print("❌ Pipeline validation failed:", style="red")
            for issue in issues:
                console.print(f"  • {issue}", style="red")
            raise typer.Exit(1)

    except Exception as e:
        console.print(f"❌ Validation failed: {e}", style="red")
        raise typer.Exit(1)


@app.command()
def clean(
    cache: bool = typer.Option(False, "--cache", help="Clean cache files"),
    logs: bool = typer.Option(False, "--logs", help="Clean log files"),
    all: bool = typer.Option(False, "--all", help="Clean everything"),
) -> None:
    """Clean project artifacts."""
    if not any([cache, logs, all]):
        console.print("Specify what to clean: --cache, --logs, or --all", style="yellow")
        raise typer.Exit(1)

    try:
        cleaned = []
        
        if cache or all:
            cache_dir = Path("cache")
            if cache_dir.exists():
                import shutil
                shutil.rmtree(cache_dir)
                cleaned.append("cache")

        if logs or all:
            logs_dir = Path("logs")
            if logs_dir.exists():
                import shutil
                shutil.rmtree(logs_dir)
                cleaned.append("logs")

        if cleaned:
            console.print(f"✅ Cleaned: {', '.join(cleaned)}", style="green")
        else:
            console.print("Nothing to clean", style="yellow")

    except Exception as e:
        console.print(f"❌ Failed to clean: {e}", style="red")
        raise typer.Exit(1)


def main() -> None:
    """Main entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()
