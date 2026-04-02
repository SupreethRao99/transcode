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
