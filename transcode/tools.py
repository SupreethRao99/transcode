import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

# Docker images per language
_IMAGES = {
    "go": "golang:1.26-alpine",
    "rust": "rust:1.94-slim",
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
        return (
            "",
            f"Error: unsupported language '{language}'. Supported: {', '.join(_IMAGES.keys())}",
        )

    image = _IMAGES[language]

    with tempfile.TemporaryDirectory() as tmpdir:
        if language == "go":
            _scaffold_go(tmpdir, code)
        elif language == "rust":
            _scaffold_rust(tmpdir, code)

        try:
            result = subprocess.run(
                [
                    "docker",
                    "run",
                    "--rm",
                    "-v",
                    f"{tmpdir}:/work",
                    "-w",
                    "/work",
                    image,
                ]
                + command,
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
    # Detect common dependencies and add them
    deps = []
    if "tokio" in code or "#[tokio::main]" in code:
        deps.append('tokio = { version = "1.51.0", features = ["full"] }')
    if "rayon" in code:
        deps.append('rayon = "1.11.0"')
    if "rand" in code:
        deps.append('rand = "0.10.0"')

    deps_str = "\n".join(deps)
    deps_section = f"\n{deps_str}" if deps_str else ""
    (base / "Cargo.toml").write_text(
        f'[package]\nname = "transcode_tmp"\nversion = "0.1.0"\nedition = "2021"\n\n[dependencies]{deps_section}\n'
    )


def _tool_result(stdout: str, stderr: str, success_msg: str = "OK — no issues") -> str:
    """Format Docker output into a clean result string."""
    output = (stdout + "\n" + stderr).strip()
    if not output:
        return success_msg
    return output


def _unsupported_error(operation: str, language: str) -> str:
    """Return error message for unsupported language."""
    return f"Unsupported language '{language}' for {operation}. Supported: {', '.join(_IMAGES.keys())}"


def lint(code: str, language: str) -> str:
    """Run linter on code. Go: go vet. Rust: cargo clippy."""
    if language == "go":
        stdout, stderr = _run_in_docker(language, code, ["go", "vet", "./..."])
    elif language == "rust":
        # Install clippy component first, then run clippy
        stdout, stderr = _run_in_docker(
            language, code, ["sh", "-c", "rustup component add clippy && cargo clippy -- -D warnings"]
        )
    else:
        return _unsupported_error("lint", language)
    return _tool_result(stdout, stderr)


def typecheck(code: str, language: str) -> str:
    """Run type checker on code. Go: go vet. Rust: cargo check."""
    if language == "go":
        stdout, stderr = _run_in_docker(language, code, ["go", "vet", "./..."])
    elif language == "rust":
        stdout, stderr = _run_in_docker(language, code, ["cargo", "check"])
    else:
        return _unsupported_error("typecheck", language)
    return _tool_result(stdout, stderr)


def compile_code(code: str, language: str) -> str:
    """Compile code. Go: go build. Rust: cargo build."""
    if language == "go":
        stdout, stderr = _run_in_docker(language, code, ["go", "build", "./..."])
    elif language == "rust":
        stdout, stderr = _run_in_docker(language, code, ["cargo", "build"])
    else:
        return _unsupported_error("compile", language)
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
        return _unsupported_error("run", language)
    return _tool_result(stdout, stderr, success_msg="(program completed)")


TOOL_REGISTRY: dict[str, Callable] = {
    "read_file": read_file,
    "write_file": write_file,
    "lint": lint,
    "typecheck": typecheck,
    "compile_code": compile_code,
    "run_code": run_code,
}
