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
