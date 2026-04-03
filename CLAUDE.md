# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Transcode** is an agentic code translation tool. It uses the OpenAI Responses API to create an AI agent that translates source code between languages (e.g., Python → Go or Rust) while preserving logic and structure. The agent autonomously reads source files, translates code, runs linting/type-checking, compiles, executes, and saves the result.

Key points:
- Single entry point: `transcode` REPL command
- All compilation and execution happens in Docker containers (Go 1.22, Rust 1.78)
- Requires `OPENAI_API_KEY` in `.env` file
- Uses OpenAI's Responses API with tool dispatch for streaming agent execution

## Development Commands

### Setup
- Install dependencies: `uv sync`
- Create `.env` file from `.env.example` and add your `OPENAI_API_KEY`
- Ensure Docker is running

### Running the Application
- Start the REPL: `uv run transcode`
- Example interaction: "translate samples/fibonacci.py to Go"

### Testing
- Run all tests: `uv run pytest`
- Run specific test file: `uv run pytest tests/test_agent.py`
- Run specific test: `uv run pytest tests/test_agent.py::test_agent_run_no_tool_calls`
- Run with verbose output: `uv run pytest -v`
- Run with output capture disabled: `uv run pytest -s`

### Code Quality
- No linting or formatting tools configured in the repo currently; rely on code review

## Architecture

### Core Agent Loop (`transcode/agent.py`)
The `TranscodeAgent` class implements a streaming agent that:
1. Sends user message + system prompt + available tools to OpenAI Responses API
2. Streams text output (thinking/reasoning) as it's generated
3. Parses tool calls from the response
4. Dispatches tool calls to `tools.TOOL_REGISTRY`
5. Collects tool outputs and feeds them back as the next input (continues conversation)
6. Stores `response_id` to maintain conversation state across REPL interactions

**Important:** The agent uses `previous_response_id` to continue multi-turn conversations within a single REPL session. This enables the agent to remember its prior reasoning and tool calls.

### Tool System (`transcode/tools.py`)
The agent has access to 6 tools, all registered in `TOOL_REGISTRY`:

| Tool | Purpose | Implementation |
|------|---------|-----------------|
| `read_file(path)` | Read source file from disk | Direct file read |
| `write_file(path, content)` | Write translated file to disk | Creates parent dirs if needed |
| `lint(code, language)` | Run linter (Go: `go vet`, Rust: `cargo clippy`) | Docker execution |
| `typecheck(code, language)` | Run type checker (Go: `go vet`, Rust: `cargo check`) | Docker execution |
| `compile_code(code, language)` | Compile (Go: `go build`, Rust: `cargo build`) | Docker execution |
| `run_code(code, language)` | Execute binary (Go: `go run`, Rust: `cargo run`) | Docker execution |

All language-specific operations run in short-lived Docker containers for isolation:
- **Go** code: Scaffolded as `main.go` with minimal `go.mod`
- **Rust** code: Scaffolded as Cargo project with auto-detection of `tokio` dependency

### Display Module (`transcode/display.py`)
Rich-powered terminal output for:
- Banner on startup
- Streaming text (thinking) with dim italic styling
- Tool call badges showing function name and parameters (code truncated)
- Tool results in panels with syntax highlighting by language
- Error messages in red

### Entry Point (`transcode/main.py`)
REPL harness that:
- Loads environment variables from `.env`
- Validates `OPENAI_API_KEY` presence
- Validates Docker is running
- Runs agent.run() in a loop until user exits

## Key Design Decisions

1. **Responses API**: Uses OpenAI's Responses API (not Assistants) for direct control over tool dispatch and conversation flow.
2. **Streaming Output**: Agent thinking/reasoning is streamed to the user in real-time (dim italic text) before tool calls appear.
3. **Docker Isolation**: All compilation happens in containers with `--network none` for safety; no network access during builds.
4. **Single Tool Registry**: All tools registered in one dict for easy dispatch; lookup by name.
5. **Conversation Memory**: Within a REPL session, agent remembers prior responses via `response_id`, allowing multi-step conversations.

## Testing Strategy

Tests use mocks for OpenAI API calls and subprocess calls (Docker). Key test categories:
- **Agent tests**: Verify tool dispatch, response ID management, streaming parsing
- **Display tests**: Smoke tests ensuring Rich output doesn't raise
- **Tool tests**: Unit tests for file I/O and Docker execution flow

Run with `uv run pytest -v` to see all 30 tests in detail.

## Troubleshooting

### Docker connection fails
- Ensure Docker daemon is running: `docker info`
- REPL will exit if Docker is unreachable

### OPENAI_API_KEY error
- Check `.env` file exists and contains valid key: `echo $OPENAI_API_KEY`
- If using different env var name, update `main.py:18`

### Agent gets stuck or produces wrong output
- Read agent's system prompt in `agent.py:7-19` — defines the expected workflow
- Check tool outputs for compilation/runtime errors — agent will retry up to 3 times per system prompt
- Increase context by providing more detailed user instructions (e.g., "translate to Go with error handling")
