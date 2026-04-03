from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax

console = Console()


def print_banner() -> None:
    console.print(
        Panel(
            "[bold cyan]transcode[/bold cyan] — Agentic Code Translation\n"
            "[dim]Describe what you want in natural language. Type [bold]exit[/bold] to quit.[/dim]",
            box=box.DOUBLE,
            border_style="cyan",
            padding=(1, 2),
        )
    )


def print_thinking(text: str) -> None:
    console.print(text, end="", style="dim italic")


def print_tool_call(name: str, args: dict) -> None:
    args_display = ", ".join(
        f"[white]{k}[/white]=[yellow]{repr(v)[:60]}[/yellow]"
        for k, v in args.items()
        if k != "code"  # don't print full code in the badge
    )
    console.print(
        f"\n[bold yellow]→[/bold yellow] [bold cyan]{name}[/bold cyan]({args_display})"
    )


def print_tool_result(output: str, language: str | None = None) -> None:
    truncated = output[:3000] if len(output) > 3000 else output
    if language and len(truncated.strip()) > 0:
        try:
            syntax = Syntax(truncated, language, theme="monokai", line_numbers=False)
            console.print(Panel(syntax, border_style="dim", padding=(0, 1)))
            return
        except Exception:
            pass
    console.print(
        Panel(truncated or "[dim](no output)[/dim]", border_style="dim", padding=(0, 1))
    )


def print_final_code(code: str, language: str, filepath: str) -> None:
    syntax = Syntax(code, language, theme="monokai", line_numbers=True)
    console.print(
        Panel(
            syntax,
            title=f"[bold green]✓ Saved → {filepath}[/bold green]",
            border_style="green",
            padding=(0, 1),
        )
    )


def print_error(msg: str) -> None:
    console.print(
        Panel(
            f"[red]{msg}[/red]",
            border_style="red",
            title="[red]Error[/red]",
            padding=(0, 1),
        )
    )


def print_agent_message(text: str) -> None:
    console.print(f"\n{text}\n")
