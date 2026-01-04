import asyncio
import logging
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.panel import Panel
from rich.table import Table

from src.config import get_config, Config
from src.pipeline import VideoGeneratorPipeline, GenerationRequest, GenerationMode
from src.utils.download import ModelDownloader

console = Console()
logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)


@click.group()
@click.option("--config", "-c", type=click.Path(exists=True), help="Path to config file")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose logging")
@click.pass_context
def cli(ctx, config: Optional[str], verbose: bool):
    ctx.ensure_object(dict)

    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    ctx.obj["config"] = get_config(config) if config else get_config()


@cli.command()
@click.argument("image", type=click.Path(exists=True))
@click.argument("text")
@click.option("--output", "-o", type=click.Path(), help="Output video path")
@click.option("--animator", "-a", type=click.Choice(["auto", "echomimic_v3", "latentsync", "hallo3"]), default="auto")
@click.option("--emotion", "-e", type=float, default=1.0, help="Emotion exaggeration (0.0-2.0)")
@click.option("--no-enhance", is_flag=True, help="Disable prompt enhancement")
@click.option("--prompt", "-p", type=str, help="Scene description prompt")
@click.pass_context
def generate(
    ctx,
    image: str,
    text: str,
    output: Optional[str],
    animator: str,
    emotion: float,
    no_enhance: bool,
    prompt: Optional[str],
):
    config: Config = ctx.obj["config"]

    output_dir = Path(output).parent if output else Path(config.app.output_dir)
    output_name = Path(output).stem if output else None

    request = GenerationRequest(
        image_path=Path(image),
        text=text,
        mode=GenerationMode.TEXT_TO_VIDEO,
        animator=animator,
        emotion_exaggeration=emotion,
        enhance_prompt=not no_enhance,
        prompt=prompt,
        output_dir=output_dir,
        output_name=output_name,
    )

    console.print(Panel.fit(
        f"[bold blue]Generating video from text[/bold blue]\n"
        f"Image: {image}\n"
        f"Text: {text[:50]}...\n"
        f"Animator: {animator}",
        title="Video Generator"
    ))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Initializing...", total=100)

        def update_progress(status: str, pct: float):
            progress.update(task, description=status, completed=int(pct * 100))

        async def run():
            pipeline = VideoGeneratorPipeline(config, progress_callback=update_progress)
            return await pipeline.generate(request)

        result = asyncio.run(run())

    if result.status.value == "completed":
        console.print(Panel.fit(
            f"[bold green]Video generated successfully![/bold green]\n"
            f"Output: {result.video_path}\n"
            f"Duration: {result.duration:.1f}s",
            title="Success"
        ))
    else:
        console.print(Panel.fit(
            f"[bold red]Generation failed[/bold red]\n"
            f"Error: {result.error}",
            title="Error"
        ))
        sys.exit(1)


@cli.command()
@click.argument("image", type=click.Path(exists=True))
@click.argument("audio", type=click.Path(exists=True))
@click.option("--output", "-o", type=click.Path(), help="Output video path")
@click.option("--animator", "-a", type=click.Choice(["auto", "echomimic_v3", "latentsync", "hallo3"]), default="auto")
@click.option("--prompt", "-p", type=str, help="Scene description prompt")
@click.pass_context
def animate(
    ctx,
    image: str,
    audio: str,
    output: Optional[str],
    animator: str,
    prompt: Optional[str],
):
    config: Config = ctx.obj["config"]

    output_dir = Path(output).parent if output else Path(config.app.output_dir)
    output_name = Path(output).stem if output else None

    request = GenerationRequest(
        image_path=Path(image),
        audio_path=Path(audio),
        mode=GenerationMode.AUDIO_TO_VIDEO,
        animator=animator,
        prompt=prompt,
        output_dir=output_dir,
        output_name=output_name,
    )

    console.print(Panel.fit(
        f"[bold blue]Animating image with audio[/bold blue]\n"
        f"Image: {image}\n"
        f"Audio: {audio}\n"
        f"Animator: {animator}",
        title="Video Generator"
    ))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Initializing...", total=100)

        def update_progress(status: str, pct: float):
            progress.update(task, description=status, completed=int(pct * 100))

        async def run():
            pipeline = VideoGeneratorPipeline(config, progress_callback=update_progress)
            return await pipeline.generate(request)

        result = asyncio.run(run())

    if result.status.value == "completed":
        console.print(Panel.fit(
            f"[bold green]Video generated successfully![/bold green]\n"
            f"Output: {result.video_path}",
            title="Success"
        ))
    else:
        console.print(Panel.fit(
            f"[bold red]Generation failed[/bold red]\n"
            f"Error: {result.error}",
            title="Error"
        ))
        sys.exit(1)


@cli.command()
@click.argument("video", type=click.Path(exists=True))
@click.argument("audio", type=click.Path(exists=True))
@click.option("--output", "-o", type=click.Path(), help="Output video path")
@click.pass_context
def lipsync(ctx, video: str, audio: str, output: Optional[str]):
    config: Config = ctx.obj["config"]

    output_dir = Path(output).parent if output else Path(config.app.output_dir)
    output_name = Path(output).stem if output else None

    request = GenerationRequest(
        video_path=Path(video),
        audio_path=Path(audio),
        mode=GenerationMode.LIP_SYNC,
        output_dir=output_dir,
        output_name=output_name,
    )

    console.print(Panel.fit(
        f"[bold blue]Lip-syncing video with audio[/bold blue]\n"
        f"Video: {video}\n"
        f"Audio: {audio}",
        title="Lip Sync"
    ))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Processing...", total=100)

        def update_progress(status: str, pct: float):
            progress.update(task, description=status, completed=int(pct * 100))

        async def run():
            pipeline = VideoGeneratorPipeline(config, progress_callback=update_progress)
            return await pipeline.generate(request)

        result = asyncio.run(run())

    if result.status.value == "completed":
        console.print(Panel.fit(
            f"[bold green]Lip-sync completed![/bold green]\n"
            f"Output: {result.video_path}",
            title="Success"
        ))
    else:
        console.print(Panel.fit(
            f"[bold red]Lip-sync failed[/bold red]\n"
            f"Error: {result.error}",
            title="Error"
        ))
        sys.exit(1)


@cli.command()
@click.option("--all", "-a", "download_all", is_flag=True, help="Download all models")
@click.option("--model", "-m", type=click.Choice(["chatterbox", "echomimic_v3", "latentsync", "hallo3"]))
@click.option("--force", "-f", is_flag=True, help="Force re-download")
@click.pass_context
def setup(ctx, download_all: bool, model: Optional[str], force: bool):
    config: Config = ctx.obj["config"]
    models_dir = Path("./models")

    downloader = ModelDownloader(models_dir)

    if download_all:
        console.print("[bold]Downloading all models...[/bold]")
        results = downloader.download_all(force=force)
        for name, path in results.items():
            if path:
                console.print(f"[green]✓[/green] {name}: {path}")
            else:
                console.print(f"[red]✗[/red] {name}: Failed")
    elif model:
        console.print(f"[bold]Downloading {model}...[/bold]")
        try:
            path = downloader.download(model, force=force)
            console.print(f"[green]✓[/green] Downloaded to: {path}")
        except Exception as e:
            console.print(f"[red]✗[/red] Failed: {e}")
            sys.exit(1)
    else:
        status = downloader.check_installed()
        table = Table(title="Model Status")
        table.add_column("Model", style="cyan")
        table.add_column("Status", style="green")

        for name, installed in status.items():
            status_str = "[green]Installed[/green]" if installed else "[red]Not installed[/red]"
            table.add_row(name, status_str)

        console.print(table)
        console.print("\nUse --model or --all to download models")


@cli.command()
@click.option("--port", "-p", type=int, default=7860, help="Port to run on")
@click.option("--share", "-s", is_flag=True, help="Create public link")
@click.pass_context
def web(ctx, port: int, share: bool):
    config: Config = ctx.obj["config"]
    config.web.port = port
    config.web.share = share

    console.print(Panel.fit(
        f"[bold blue]Starting Web UI[/bold blue]\n"
        f"Port: {port}\n"
        f"Share: {share}",
        title="Video Generator Web"
    ))

    from app.web import create_app
    app = create_app(config)
    app.launch(server_port=port, share=share)


def main():
    cli(obj={})


if __name__ == "__main__":
    main()
