# auto_commit/cli.py
import click
from rich.console import Console
from rich.panel import Panel
from git import Repo, InvalidGitRepositoryError
from .analyzer import generate_smart_message
from ._version import __version__

console = Console()


@click.command()
@click.version_option(__version__, "--version", "-v")
@click.option("--dry-run", is_flag=True, help="Show message without committing")
@click.option("--amend", is_flag=True, help="Amend last commit")
def main(dry_run: bool, amend: bool):
    """Smart git commit with AI-style messages"""
    try:
        repo = Repo(search_parent_directories=True)
    except InvalidGitRepositoryError:
        console.print("[red]Not a git repository![/red]")
        raise click.Abort()

    if repo.bare:
        console.print("[red]Bare repo detected![/red]")
        raise click.Abort()

    message = generate_smart_message(repo)
    if message["subject"] == "No changes detected":
        console.print(
            "[yellow]No staged changes to commit. Stage the files you want included.[/yellow]"
        )
        return

    full_msg = f"{message['type']}({message['scope']}): {message['subject']}\n\n{message['body']}"
    staged_tree = repo.index.write_tree().hexsha

    console.print(
        Panel(
            f"[bold cyan]Suggested Commit[/bold cyan]\n\n{full_msg}",
            title=f"auto-commit.py v{__version__}",
            border_style="blue",
        )
    )
    console.print("[bold]Files to commit:[/bold]")
    for path in message["files"]:
        console.print(f"  - {path}", markup=False)

    if dry_run:
        console.print("[green]Dry run complete.[/green]")
        return

    if not click.confirm("Commit these staged files with this message?", default=True):
        console.print("[yellow]Commit aborted.[/yellow]")
        return

    try:
        if repo.index.write_tree().hexsha != staged_tree:
            console.print(
                "[yellow]Staged changes changed after preview; no commit was made.[/yellow]"
            )
            return

        if amend:
            repo.index.commit(full_msg, head=True, amend=True)
            action = "amended"
        else:
            repo.index.commit(full_msg)
            action = "committed"

        console.print(f"[bold green]Successfully {action}![/bold green]")
    except Exception as e:
        console.print(f"[red]Commit failed: {e}[/red]")
