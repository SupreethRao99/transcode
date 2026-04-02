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
    if language not in _IMAGES:
        return "", f"Error: unsupported language '{language}'. Supported: {', '.join(_IMAGES.keys())}"

    image = _IMAGES[language]

    with tempfile.TemporaryDirectory() as tmpdir:
        if language == "go":
            _scaffold_go(tmpdir, code)
        elif language == "rust":
            _scaffold_rust(tmpdir, code)

        try:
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
        except subprocess.TimeoutExpired:
            return "", "Error: Docker command timed out after 60 seconds"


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
