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


# --- scaffold functions ---

def test_scaffold_rust_detects_rayon():
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        code = "use rayon::prelude::*;\nfn main() {}"
        tools._scaffold_rust(tmpdir, code)
        cargo_toml = Path(tmpdir) / "Cargo.toml"
        content = cargo_toml.read_text()
        assert 'rayon = "1"' in content


def test_scaffold_rust_detects_rand():
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        code = "use rand::Rng;\nfn main() {}"
        tools._scaffold_rust(tmpdir, code)
        cargo_toml = Path(tmpdir) / "Cargo.toml"
        content = cargo_toml.read_text()
        assert 'rand = "0.8"' in content


def test_scaffold_rust_detects_multiple_deps():
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        code = "use rayon::prelude::*;\nuse rand::Rng;\nfn main() {}"
        tools._scaffold_rust(tmpdir, code)
        cargo_toml = Path(tmpdir) / "Cargo.toml"
        content = cargo_toml.read_text()
        assert 'rayon = "1"' in content
        assert 'rand = "0.8"' in content


def test_scaffold_rust_detects_tokio():
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        code = "#[tokio::main]\nasync fn main() {}"
        tools._scaffold_rust(tmpdir, code)
        cargo_toml = Path(tmpdir) / "Cargo.toml"
        content = cargo_toml.read_text()
        assert 'tokio = { version = "1", features = ["full"] }' in content


# --- tool registry ---

def test_tool_registry_has_all_tools():
    registry = tools.TOOL_REGISTRY
    for name in ["read_file", "write_file", "lint", "typecheck", "compile_code", "run_code"]:
        assert name in registry
        assert callable(registry[name])
