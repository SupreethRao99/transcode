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
