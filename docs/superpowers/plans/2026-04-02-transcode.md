# Transcode — Agentic Code Translation Demo Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Rich-powered terminal REPL that translates Python code to Go or Rust using an OpenAI agent that autonomously lints, typechecks, compiles, and runs the translated code in Docker containers.

**Architecture:** A `TranscodeAgent` class uses the OpenAI Responses API with streaming and `previous_response_id` chaining for multi-turn REPL sessions. Each tool call (lint, typecheck, compile, run) spawns a short-lived Docker container. Rich formats all output — streamed reasoning, tool call badges, syntax-highlighted code blocks.

**Tech Stack:** Python 3.12+, OpenAI Python SDK v2 (Responses API), Rich, Docker (via subprocess), uv, pytest

---

## File Map

| File | Role |
|------|------|
| `pyproject.toml` | Add `rich`, `python-dotenv`; add `[project.scripts]` entry |
| `transcode/__init__.py` | Package marker (empty) |
| `transcode/display.py` | All Rich formatting: banner, tool call badges, syntax panels, errors |
| `transcode/tools.py` | All tool implementations: file I/O + Docker-based lint/typecheck/compile/run |
| `transcode/agent.py` | OpenAI Responses API streaming loop, tool dispatch, conversation chaining |
| `transcode/main.py` | Entry point: load env, start Rich REPL, call agent |
| `samples/fibonacci.py` | Demo source file — recursive + iterative Fibonacci with type hints |
| `samples/web_scraper.py` | Demo source file — async urllib fetch with error handling |
| `.env.example` | Template for OPENAI_API_KEY |
| `tests/test_tools.py` | Unit tests for tools.py (subprocess mocked) |
| `tests/test_agent.py` | Unit tests for agent.py (OpenAI client mocked) |

---

### Task 0: Project Scaffold

**Files:**
- Modify: `pyproject.toml`
- Create: `transcode/__init__.py`
- Create: `.env.example`
- Create: `tests/__init__.py`

- [ ] **Step 1: Add dependencies and entry point to pyproject.toml**

Replace the entire `pyproject.toml` with:

```toml
[project]
name = "transcode"
version = "0.1.0"
description = "Agentic code translation demo"
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
    "openai>=2.30.0",
    "rich>=13.0",
    "python-dotenv>=1.0",
]

[project.scripts]
transcode = "transcode.main:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

- [ ] **Step 2: Install dependencies**

```bash
uv add rich python-dotenv
```

Expected: uv resolves and installs both packages, updates `uv.lock`.

- [ ] **Step 3: Create package and test markers**

```bash
mkdir -p transcode tests
touch transcode/__init__.py tests/__init__.py
```

- [ ] **Step 4: Create .env.example**

Create `.env.example`:

```
OPENAI_API_KEY=sk-...
```

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml uv.lock transcode/__init__.py tests/__init__.py .env.example
git commit -m "chore: scaffold project with rich, python-dotenv, entry point"
```

---

### Task 1: display.py — Rich Formatting Helpers

**Files:**
- Create: `transcode/display.py`
- Create: `tests/test_display.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_display.py`:

```python
from io import StringIO
from unittest.mock import patch
from rich.console import Console
import transcode.display as display


def test_print_banner_does_not_raise():
    with patch.object(display.console, "print"):
        display.print_banner()  # just verify it runs without error


def test_print_tool_call_does_not_raise():
    with patch.object(display.console, "print"):
        display.print_tool_call("lint", {"language": "go", "code": "package main"})


def test_print_error_does_not_raise():
    with patch.object(display.console, "print"):
        display.print_error("Docker not running")


def test_print_tool_result_with_language_does_not_raise():
    with patch.object(display.console, "print"):
        display.print_tool_result("package main\nfunc main() {}", language="go")


def test_print_tool_result_without_language_does_not_raise():
    with patch.object(display.console, "print"):
        display.print_tool_result("Build succeeded")


def test_print_final_code_does_not_raise():
    with patch.object(display.console, "print"):
        display.print_final_code("package main", "go", "samples/fibonacci.go")
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/test_display.py -v
```

Expected: `ImportError` or `ModuleNotFoundError` — `transcode.display` does not exist yet.

- [ ] **Step 3: Create transcode/display.py**

```python
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich import box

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
    console.print(f"\n[bold yellow]→[/bold yellow] [bold cyan]{name}[/bold cyan]({args_display})")


def print_tool_result(output: str, language: str | None = None) -> None:
    truncated = output[:3000] if len(output) > 3000 else output
    if language and len(truncated.strip()) > 0:
        try:
            syntax = Syntax(truncated, language, theme="monokai", line_numbers=False)
            console.print(Panel(syntax, border_style="dim", padding=(0, 1)))
            return
        except Exception:
            pass
    console.print(Panel(truncated or "[dim](no output)[/dim]", border_style="dim", padding=(0, 1)))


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
    console.print(Panel(f"[red]{msg}[/red]", border_style="red", title="[red]Error[/red]", padding=(0, 1)))


def print_agent_message(text: str) -> None:
    console.print(f"\n{text}\n")
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/test_display.py -v
```

Expected: All 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add transcode/display.py tests/test_display.py
git commit -m "feat: add Rich display helpers"
```

---

### Task 2: tools.py — File I/O + Docker Helper

**Files:**
- Create: `transcode/tools.py`
- Create: `tests/test_tools.py`

- [ ] **Step 1: Write failing tests for file I/O and Docker helper**

Create `tests/test_tools.py`:

```python
import json
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

import transcode.tools as tools


# --- read_file ---

def test_read_file_returns_content(tmp_path):
    f = tmp_path / "hello.py"
    f.write_text("print('hello')")
    assert tools.read_file(str(f)) == "print('hello')"


def test_read_file_missing_returns_error():
    result = tools.read_file("/nonexistent/does_not_exist.py")
    assert "error" in result.lower() or "not found" in result.lower()


# --- write_file ---

def test_write_file_creates_file(tmp_path):
    path = str(tmp_path / "out.go")
    result = tools.write_file(path, "package main")
    assert Path(path).read_text() == "package main"
    assert "saved" in result.lower() or path in result


def test_write_file_creates_parent_dirs(tmp_path):
    path = str(tmp_path / "nested" / "dir" / "out.go")
    tools.write_file(path, "package main")
    assert Path(path).exists()


# --- _run_in_docker (Go) ---

@patch("transcode.tools.subprocess.run")
def test_run_in_docker_go_calls_correct_image(mock_run, tmp_path):
    mock_run.return_value = MagicMock(returncode=0, stdout="ok", stderr="")
    stdout, stderr = tools._run_in_docker(
        language="go",
        code="package main\nfunc main() {}",
        command=["go", "vet", "./..."],
    )
    assert mock_run.called
    cmd = mock_run.call_args[0][0]
    assert "docker" in cmd[0]
    assert any("golang" in arg for arg in cmd)


@patch("transcode.tools.subprocess.run")
def test_run_in_docker_rust_calls_correct_image(mock_run, tmp_path):
    mock_run.return_value = MagicMock(returncode=0, stdout="ok", stderr="")
    stdout, stderr = tools._run_in_docker(
        language="rust",
        code="fn main() { println!(\"hello\"); }",
        command=["cargo", "check"],
    )
    assert mock_run.called
    cmd = mock_run.call_args[0][0]
    assert any("rust" in arg for arg in cmd)


@patch("transcode.tools.subprocess.run")
def test_run_in_docker_returns_stdout_stderr(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="hello output", stderr="a warning")
    stdout, stderr = tools._run_in_docker(
        language="go",
        code="package main",
        command=["go", "run", "main.go"],
    )
    assert stdout == "hello output"
    assert stderr == "a warning"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/test_tools.py -v
```

Expected: `ImportError` — `transcode.tools` doesn't exist yet.

- [ ] **Step 3: Create transcode/tools.py with file I/O and Docker helper**

```python
import os
import subprocess
import tempfile
from pathlib import Path

# Docker images per language
_IMAGES = {
    "go": "golang:1.22-alpine",
    "rust": "rust:1.78-slim",
}


def read_file(path: str) -> str:
    """Read a file from disk and return its contents."""
    try:
        return Path(path).read_text()
    except FileNotFoundError:
        return f"Error: file not found: {path}"
    except Exception as e:
        return f"Error reading file: {e}"


def write_file(path: str, content: str) -> str:
    """Write content to a file, creating parent directories as needed."""
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return f"Saved to {path}"
    except Exception as e:
        return f"Error writing file: {e}"


def _run_in_docker(language: str, code: str, command: list[str]) -> tuple[str, str]:
    """
    Run a command inside a short-lived Docker container.

    For Go: writes code as main.go inside a module directory.
    For Rust: scaffolds a minimal Cargo project with src/main.rs.

    Returns (stdout, stderr).
    """
    image = _IMAGES[language]

    with tempfile.TemporaryDirectory() as tmpdir:
        if language == "go":
            _scaffold_go(tmpdir, code)
        elif language == "rust":
            _scaffold_rust(tmpdir, code)

        result = subprocess.run(
            [
                "docker", "run", "--rm",
                "--network", "none",       # no network access for safety
                "-v", f"{tmpdir}:/work",
                "-w", "/work",
                image,
            ] + command,
            capture_output=True,
            text=True,
            timeout=60,
        )
        return result.stdout, result.stderr


def _scaffold_go(tmpdir: str, code: str) -> None:
    """Write a minimal Go module + main.go."""
    base = Path(tmpdir)
    # Ensure package main header is present
    if "package main" not in code:
        code = "package main\n\n" + code
    (base / "main.go").write_text(code)
    (base / "go.mod").write_text("module transcode_tmp\n\ngo 1.22\n")


def _scaffold_rust(tmpdir: str, code: str) -> None:
    """Write a minimal Cargo project with src/main.rs."""
    base = Path(tmpdir)
    src = base / "src"
    src.mkdir()
    (src / "main.rs").write_text(code)
    # Detect if code uses tokio (async) and add it as a dep
    tokio_dep = '\ntokio = { version = "1", features = ["full"] }' if "tokio" in code or "#[tokio::main]" in code else ""
    (base / "Cargo.toml").write_text(
        f'[package]\nname = "transcode_tmp"\nversion = "0.1.0"\nedition = "2021"\n\n[dependencies]{tokio_dep}\n'
    )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_tools.py -v -k "read_file or write_file or docker"
```

Expected: All 7 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add transcode/tools.py tests/test_tools.py
git commit -m "feat: add file I/O and Docker scaffold helper"
```

---

### Task 3: tools.py — Lint, Typecheck, Compile, Run + Tool Registry

**Files:**
- Modify: `transcode/tools.py`
- Modify: `tests/test_tools.py`

- [ ] **Step 1: Write failing tests for lint, typecheck, compile, run_code**

Append to `tests/test_tools.py`:

```python
# --- lint ---

@patch("transcode.tools.subprocess.run")
def test_lint_go_success(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
    result = tools.lint("package main\nfunc main() {}", "go")
    assert "ok" in result.lower() or result == "" or "no issues" in result.lower()


@patch("transcode.tools.subprocess.run")
def test_lint_go_failure_returns_stderr(mock_run):
    mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="./main.go:3:2: undefined: foo")
    result = tools.lint("bad code", "go")
    assert "undefined: foo" in result


@patch("transcode.tools.subprocess.run")
def test_lint_rust_success(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
    result = tools.lint('fn main() { println!("hi"); }', "rust")
    assert "ok" in result.lower() or result == "" or "no issues" in result.lower()


# --- typecheck ---

@patch("transcode.tools.subprocess.run")
def test_typecheck_go(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
    result = tools.typecheck("package main\nfunc main() {}", "go")
    assert isinstance(result, str)


@patch("transcode.tools.subprocess.run")
def test_typecheck_rust(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
    result = tools.typecheck('fn main() {}', "rust")
    assert isinstance(result, str)


# --- compile_code ---

@patch("transcode.tools.subprocess.run")
def test_compile_code_go_success(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
    result = tools.compile_code("package main\nfunc main() {}", "go")
    assert "success" in result.lower() or result == "" or "compiled" in result.lower()


@patch("transcode.tools.subprocess.run")
def test_compile_code_go_failure(mock_run):
    mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="syntax error")
    result = tools.compile_code("bad go code", "go")
    assert "syntax error" in result


# --- run_code ---

@patch("transcode.tools.subprocess.run")
def test_run_code_returns_stdout(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="1 1 2 3 5\n", stderr="")
    result = tools.run_code("package main\nfunc main() {}", "go")
    assert "1 1 2 3 5" in result


@patch("transcode.tools.subprocess.run")
def test_run_code_failure_includes_stderr(mock_run):
    mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="panic: index out of range")
    result = tools.run_code("bad code", "go")
    assert "panic" in result


# --- tool registry ---

def test_tool_registry_has_all_tools():
    registry = tools.TOOL_REGISTRY
    for name in ["read_file", "write_file", "lint", "typecheck", "compile_code", "run_code"]:
        assert name in registry
        assert callable(registry[name])
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_tools.py -v -k "lint or typecheck or compile or run_code or registry"
```

Expected: `AttributeError` — functions not defined yet.

- [ ] **Step 3: Add lint, typecheck, compile_code, run_code, and TOOL_REGISTRY to transcode/tools.py**

Append to `transcode/tools.py`:

```python
def _tool_result(stdout: str, stderr: str, success_msg: str = "OK — no issues") -> str:
    """Format Docker output into a clean result string."""
    output = (stdout + "\n" + stderr).strip()
    if not output:
        return success_msg
    return output


def lint(code: str, language: str) -> str:
    """Run linter on code. Go: go vet. Rust: cargo clippy."""
    if language == "go":
        stdout, stderr = _run_in_docker(language, code, ["go", "vet", "./..."])
    elif language == "rust":
        stdout, stderr = _run_in_docker(
            language, code,
            ["cargo", "clippy", "--", "-D", "warnings"]
        )
    else:
        return f"Unsupported language for lint: {language}"
    return _tool_result(stdout, stderr)


def typecheck(code: str, language: str) -> str:
    """Run type checker on code. Go: go vet. Rust: cargo check."""
    if language == "go":
        stdout, stderr = _run_in_docker(language, code, ["go", "vet", "./..."])
    elif language == "rust":
        stdout, stderr = _run_in_docker(language, code, ["cargo", "check"])
    else:
        return f"Unsupported language for typecheck: {language}"
    return _tool_result(stdout, stderr)


def compile_code(code: str, language: str) -> str:
    """Compile code. Go: go build. Rust: cargo build."""
    if language == "go":
        stdout, stderr = _run_in_docker(language, code, ["go", "build", "./..."])
    elif language == "rust":
        stdout, stderr = _run_in_docker(language, code, ["cargo", "build"])
    else:
        return f"Unsupported language for compile: {language}"
    if not (stdout + stderr).strip():
        return "Compilation successful"
    return _tool_result(stdout, stderr)


def run_code(code: str, language: str) -> str:
    """Run compiled code. Go: go run. Rust: cargo run."""
    if language == "go":
        stdout, stderr = _run_in_docker(language, code, ["go", "run", "main.go"])
    elif language == "rust":
        stdout, stderr = _run_in_docker(language, code, ["cargo", "run"])
    else:
        return f"Unsupported language for run: {language}"
    output = (stdout + "\n" + stderr).strip()
    return output if output else "(no output)"


TOOL_REGISTRY: dict[str, callable] = {
    "read_file": read_file,
    "write_file": write_file,
    "lint": lint,
    "typecheck": typecheck,
    "compile_code": compile_code,
    "run_code": run_code,
}
```

- [ ] **Step 4: Run all tool tests**

```bash
uv run pytest tests/test_tools.py -v
```

Expected: All tests PASS.

- [ ] **Step 5: Commit**

```bash
git add transcode/tools.py tests/test_tools.py
git commit -m "feat: add lint, typecheck, compile, run_code tools and registry"
```

---

### Task 4: agent.py — OpenAI Responses API Streaming Loop

**Files:**
- Create: `transcode/agent.py`
- Create: `tests/test_agent.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_agent.py`:

```python
import json
from unittest.mock import MagicMock, patch, call

import pytest

from transcode.agent import TranscodeAgent, TOOL_DEFINITIONS, SYSTEM_PROMPT


def test_tool_definitions_cover_all_tools():
    names = {t["name"] for t in TOOL_DEFINITIONS}
    assert names == {"read_file", "write_file", "lint", "typecheck", "compile_code", "run_code"}


def test_tool_definitions_have_required_fields():
    for tool in TOOL_DEFINITIONS:
        assert tool["type"] == "function"
        assert "name" in tool
        assert "description" in tool
        assert "parameters" in tool


def test_system_prompt_mentions_key_steps():
    for keyword in ["read_file", "lint", "typecheck", "compile", "write_file"]:
        assert keyword in SYSTEM_PROMPT


def _make_mock_stream(text_deltas: list[str], tool_calls: list[dict] | None = None):
    """
    Build a mock stream context manager that yields text delta events
    and returns a final response with optional tool calls.

    The context manager returns itself from __enter__ so that
    stream.get_final_response() can be called on the same object.
    """
    # Events
    events = []
    for delta in text_deltas:
        ev = MagicMock()
        ev.type = "response.output_text.delta"
        ev.delta = delta
        events.append(ev)

    # Final response output items
    output_items = []
    if tool_calls:
        for tc in tool_calls:
            item = MagicMock()
            item.type = "function_call"
            item.call_id = tc["call_id"]
            item.name = tc["name"]
            item.arguments = json.dumps(tc["arguments"])
            output_items.append(item)

    final_response = MagicMock()
    final_response.id = "resp_test_123"
    final_response.output = output_items

    stream_ctx = MagicMock()
    # __enter__ must return the mock itself (not an iterator) so callers can
    # both iterate it and call .get_final_response() on the same object.
    stream_ctx.__enter__ = MagicMock(return_value=stream_ctx)
    stream_ctx.__iter__ = MagicMock(return_value=iter(events))
    stream_ctx.__exit__ = MagicMock(return_value=False)
    stream_ctx.get_final_response = MagicMock(return_value=final_response)

    return stream_ctx


def test_agent_run_no_tool_calls(capsys):
    agent = TranscodeAgent()

    stream_ctx = _make_mock_stream(["Hello, ", "I translated your code."])

    with patch.object(agent.client.responses, "stream", return_value=stream_ctx) as mock_stream:
        agent.run("translate foo.py from Python to Go")

    assert mock_stream.called
    assert agent.last_response_id == "resp_test_123"


def test_agent_run_stores_response_id():
    agent = TranscodeAgent()
    stream_ctx = _make_mock_stream(["Done"])

    with patch.object(agent.client.responses, "stream", return_value=stream_ctx):
        agent.run("hello")

    assert agent.last_response_id == "resp_test_123"


def test_agent_run_uses_previous_response_id_on_second_call():
    agent = TranscodeAgent()
    stream_ctx = _make_mock_stream(["Done"])

    with patch.object(agent.client.responses, "stream", return_value=stream_ctx):
        agent.run("first message")

    agent.last_response_id = "resp_previous_456"
    stream_ctx2 = _make_mock_stream(["Done again"])

    with patch.object(agent.client.responses, "stream", return_value=stream_ctx2) as mock_stream:
        agent.run("second message")

    call_kwargs = mock_stream.call_args[1]
    assert call_kwargs.get("previous_response_id") == "resp_previous_456"


def test_agent_dispatches_tool_call():
    agent = TranscodeAgent()
    fake_registry = {"read_file": MagicMock(return_value="file content")}

    # First stream: returns a tool call
    stream_with_tool = _make_mock_stream(
        ["Reading file..."],
        tool_calls=[{"call_id": "call_1", "name": "read_file", "arguments": {"path": "foo.py"}}],
    )
    # Second stream: no tool calls (agent finishes)
    stream_done = _make_mock_stream(["Translation complete."])

    streams = iter([stream_with_tool, stream_done])

    with patch.object(agent.client.responses, "stream", side_effect=lambda **kw: next(streams)), \
         patch("transcode.agent.tools.TOOL_REGISTRY", fake_registry):
        agent.run("translate foo.py")

    fake_registry["read_file"].assert_called_once_with(path="foo.py")
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_agent.py -v
```

Expected: `ImportError` — `transcode.agent` doesn't exist.

- [ ] **Step 3: Create transcode/agent.py**

```python
import json

from openai import OpenAI

from transcode import display, tools

SYSTEM_PROMPT = """You are a code translation agent. When asked to translate code:

1. Use read_file to read the source file
2. Translate the code to the target language, preserving all logic and structure
3. Run lint on the translated code to check for style issues
4. Run typecheck to verify type correctness
5. Run compile_code to attempt compilation — if it fails, fix the code and retry (max 3 retries)
6. Once compilation succeeds, run run_code to verify the program executes correctly
7. Use write_file to save the final translated file (same name, new extension)
8. Briefly summarize what changed and any notable translation decisions

Always explain your reasoning before calling a tool. If a tool returns errors, explain what went wrong and what you're fixing before retrying.
"""

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "name": "read_file",
        "description": "Read the contents of a source file from disk",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative or absolute path to the file"},
            },
            "required": ["path"],
        },
    },
    {
        "type": "function",
        "name": "write_file",
        "description": "Write the translated code to a file on disk",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Output file path (e.g. samples/fibonacci.go)"},
                "content": {"type": "string", "description": "Full file content to write"},
            },
            "required": ["path", "content"],
        },
    },
    {
        "type": "function",
        "name": "lint",
        "description": "Run the linter on translated code. Go: go vet. Rust: cargo clippy.",
        "parameters": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Full source code to lint"},
                "language": {"type": "string", "enum": ["go", "rust"]},
            },
            "required": ["code", "language"],
        },
    },
    {
        "type": "function",
        "name": "typecheck",
        "description": "Run the type checker on translated code. Go: go vet. Rust: cargo check.",
        "parameters": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Full source code to type-check"},
                "language": {"type": "string", "enum": ["go", "rust"]},
            },
            "required": ["code", "language"],
        },
    },
    {
        "type": "function",
        "name": "compile_code",
        "description": "Compile the translated code. Go: go build. Rust: cargo build.",
        "parameters": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Full source code to compile"},
                "language": {"type": "string", "enum": ["go", "rust"]},
            },
            "required": ["code", "language"],
        },
    },
    {
        "type": "function",
        "name": "run_code",
        "description": "Execute the compiled code and return its output. Go: go run. Rust: cargo run.",
        "parameters": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Full source code to run"},
                "language": {"type": "string", "enum": ["go", "rust"]},
            },
            "required": ["code", "language"],
        },
    },
]


class TranscodeAgent:
    def __init__(self) -> None:
        self.client = OpenAI()
        self.last_response_id: str | None = None

    def run(self, user_message: str) -> None:
        """Process one user message, running tool calls until the agent finishes."""
        if self.last_response_id is None:
            input_messages: list[dict] = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ]
        else:
            input_messages = [{"role": "user", "content": user_message}]

        current_response_id = self.last_response_id

        while True:
            stream_kwargs: dict = {
                "model": "gpt-4o",
                "input": input_messages,
                "tools": TOOL_DEFINITIONS,
            }
            if current_response_id:
                stream_kwargs["previous_response_id"] = current_response_id

            with self.client.responses.stream(**stream_kwargs) as stream:
                for event in stream:
                    if event.type == "response.output_text.delta":
                        display.print_thinking(event.delta)

                final_response = stream.get_final_response()

            current_response_id = final_response.id

            tool_calls = [
                item for item in final_response.output if item.type == "function_call"
            ]

            if not tool_calls:
                display.print_thinking("\n")
                break

            tool_outputs: list[dict] = []
            for tc in tool_calls:
                args = json.loads(tc.arguments)
                display.print_tool_call(tc.name, args)

                fn = tools.TOOL_REGISTRY[tc.name]
                result = fn(**args)

                language = args.get("language")
                display.print_tool_result(result, language=language)

                tool_outputs.append({
                    "type": "function_call_output",
                    "call_id": tc.call_id,
                    "output": result,
                })

            input_messages = tool_outputs

        self.last_response_id = current_response_id
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_agent.py -v
```

Expected: All tests PASS.

- [ ] **Step 5: Commit**

```bash
git add transcode/agent.py tests/test_agent.py
git commit -m "feat: add OpenAI Responses API streaming agent with tool dispatch"
```

---

### Task 5: main.py — Rich REPL Entry Point

**Files:**
- Create: `transcode/main.py`

- [ ] **Step 1: Create transcode/main.py**

```python
import os
import sys

from dotenv import load_dotenv
from rich.prompt import Prompt

from transcode import display
from transcode.agent import TranscodeAgent


def main() -> None:
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        display.print_error(
            "OPENAI_API_KEY not set.\n"
            "Copy .env.example to .env and add your API key."
        )
        sys.exit(1)

    try:
        import subprocess
        result = subprocess.run(["docker", "info"], capture_output=True, timeout=5)
        if result.returncode != 0:
            raise RuntimeError("Docker not running")
    except Exception:
        display.print_error(
            "Docker is not running or not installed.\n"
            "Please start Docker Desktop and try again."
        )
        sys.exit(1)

    display.print_banner()
    agent = TranscodeAgent()

    while True:
        try:
            user_input = Prompt.ask("\n[bold cyan]>[/bold cyan]")
        except (KeyboardInterrupt, EOFError):
            display.console.print("\n[dim]Goodbye.[/dim]")
            break

        if user_input.strip().lower() in ("exit", "quit", "q"):
            display.console.print("[dim]Goodbye.[/dim]")
            break

        if not user_input.strip():
            continue

        try:
            agent.run(user_input)
        except Exception as e:
            display.print_error(f"Agent error: {e}")
```

- [ ] **Step 2: Verify the entry point is wired correctly**

```bash
uv run transcode --help 2>&1 || uv run python -c "from transcode.main import main; print('import ok')"
```

Expected: Either `--help` output or `import ok` — no import errors.

- [ ] **Step 3: Commit**

```bash
git add transcode/main.py
git commit -m "feat: add REPL entry point with Docker and API key checks"
```

---

### Task 6: Sample Files

**Files:**
- Create: `samples/fibonacci.py`
- Create: `samples/web_scraper.py`

- [ ] **Step 1: Create samples/fibonacci.py**

```python
import functools


@functools.lru_cache(maxsize=None)
def fib_recursive(n: int) -> int:
    """Return the nth Fibonacci number using memoized recursion."""
    if n <= 1:
        return n
    return fib_recursive(n - 1) + fib_recursive(n - 2)


def fib_iterative(n: int) -> list[int]:
    """Return the first n Fibonacci numbers using iteration."""
    if n <= 0:
        return []
    sequence: list[int] = [0, 1]
    for _ in range(2, n):
        sequence.append(sequence[-1] + sequence[-2])
    return sequence[:n]


def main() -> None:
    count = 20
    print(f"First {count} Fibonacci numbers (iterative):")
    print(fib_iterative(count))

    print(f"\nFib(30) via memoized recursion: {fib_recursive(30)}")
    print(f"Fib(40) via memoized recursion: {fib_recursive(40)}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Create samples/web_scraper.py**

```python
import asyncio
import json
import urllib.error
import urllib.request
from typing import Any


async def fetch_json(url: str) -> dict[str, Any]:
    """Fetch JSON from a URL asynchronously using urllib in a thread pool."""
    loop = asyncio.get_event_loop()

    def _fetch() -> dict[str, Any]:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "transcode-demo/1.0"},
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                body = response.read().decode("utf-8")
                return json.loads(body)
        except urllib.error.HTTPError as e:
            return {"error": f"HTTP {e.code}: {e.reason}", "url": url}
        except urllib.error.URLError as e:
            return {"error": f"URL error: {e.reason}", "url": url}

    return await loop.run_in_executor(None, _fetch)


async def fetch_many(urls: list[str]) -> list[dict[str, Any]]:
    """Fetch multiple URLs concurrently."""
    tasks = [fetch_json(url) for url in urls]
    return await asyncio.gather(*tasks)


def main() -> None:
    urls = [
        "https://httpbin.org/json",
        "https://httpbin.org/get",
        "https://httpbin.org/status/404",
    ]
    print("Fetching URLs concurrently...")
    results = asyncio.run(fetch_many(urls))
    for url, result in zip(urls, results):
        status = "error" if "error" in result else "ok"
        print(f"  [{status}] {url}")
        if status == "ok":
            keys = list(result.keys())[:3]
            print(f"         keys: {keys}")
        else:
            print(f"         {result['error']}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Verify sample files run locally**

```bash
uv run python samples/fibonacci.py
```

Expected output:
```
First 20 Fibonacci numbers (iterative):
[0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987, 1597, 2584, 4181]

Fib(30) via memoized recursion: 832040
Fib(40) via memoized recursion: 102334155
```

- [ ] **Step 4: Commit**

```bash
git add samples/
git commit -m "feat: add fibonacci and web_scraper demo sample files"
```

---

### Task 7: End-to-End Verification

- [ ] **Step 1: Run all tests**

```bash
uv run pytest -v
```

Expected: All tests PASS. No failures.

- [ ] **Step 2: Set up .env**

```bash
cp .env.example .env
# Edit .env and add your real OPENAI_API_KEY
```

- [ ] **Step 3: Pull Docker images (do this before the demo)**

```bash
docker pull golang:1.22-alpine
docker pull rust:1.78-slim
```

Expected: Both images download successfully.

- [ ] **Step 4: Demo flow 1 — Python to Go**

```bash
uv run transcode
```

At the prompt, type:
```
translate samples/fibonacci.py from Python to Go
```

Expected sequence:
1. Agent streams reasoning text (dimmed italic)
2. `→ read_file(path='samples/fibonacci.py')` badge appears
3. File content shown in a dim panel
4. Agent streams translation reasoning
5. `→ lint(language='go')` → result panel
6. `→ typecheck(language='go')` → result panel
7. `→ compile_code(language='go')` → "Compilation successful"
8. `→ run_code(language='go')` → fibonacci output
9. `→ write_file(path='samples/fibonacci.go')` → saved confirmation
10. Final green panel with syntax-highlighted Go code

- [ ] **Step 5: Demo flow 2 — follow-up in same session**

Without restarting, at the prompt type:
```
now translate samples/web_scraper.py from Python to Rust
```

Expected: Agent remembers context (same session), translates to Rust, runs through cargo clippy → cargo check → cargo build → cargo run.

- [ ] **Step 6: Verify output files were created**

```bash
ls -la samples/
```

Expected: `fibonacci.go` and `web_scraper.rs` present alongside the original `.py` files.

- [ ] **Step 7: Final commit**

```bash
git add -A
git commit -m "docs: verify end-to-end demo flows complete"
```
