# Transcode

An AI-powered code translation agent that converts source code between languages while preserving logic and structure. Built with OpenAI's Responses API.

## Features

- **Autonomous translation** — Describe what you want in natural language; the agent handles the entire workflow
- **Multi-language support** — Translate to Go or Rust (easily extensible)
- **Guaranteed correctness** — Automatically lints, type-checks, compiles, and executes translated code
- **Streaming output** — See the agent's reasoning in real-time as it works
- **Docker isolation** — All compilation happens in sandboxed containers for safety

## Quick Start

### Prerequisites

- Python 3.12+
- Docker running
- OpenAI API key

### Installation

```bash
uv sync
cp .env.example .env
# Add your OPENAI_API_KEY to .env
```

### Usage

```bash
uv run transcode
```

Then describe what you want:

```
transcode> translate samples/fibonacci.py to Go
```

The agent will:
1. Read your source file
2. Translate it to the target language
3. Run linting and type checks
4. Compile the code
5. Execute it to verify correctness
6. Save the translated file

## Example

Translate a Python Fibonacci implementation to Go:

```
transcode> translate samples/fibonacci.py to Go
```

Output: `samples/fibonacci.go` with identical behavior.

## Architecture

The system uses a **streaming agent pattern**:

1. **User input** → OpenAI Responses API with available tools
2. **Streaming output** → Real-time thinking/reasoning displayed to user
3. **Tool dispatch** → Agent calls read_file, lint, typecheck, compile, run_code, write_file
4. **Conversation loop** → Tool outputs feed back into the agent; continues until complete

See [CLAUDE.md](CLAUDE.md) for detailed architecture and design decisions.

## Development

### Running Tests

```bash
uv run pytest                          # All tests
uv run pytest tests/test_agent.py      # Agent tests only
uv run pytest -v                       # Verbose output
uv run pytest -s                       # Disable output capture
```

### Project Structure

```
transcode/
├── transcode/
│   ├── agent.py        # Core agent loop and OpenAI integration
│   ├── tools.py        # Tool implementations (file I/O, Docker-based compilation)
│   ├── display.py      # Terminal output formatting (Rich)
│   └── main.py         # REPL entry point
├── tests/              # 30 unit tests covering agent, tools, display
├── samples/            # Example source files (fibonacci.py, web_scraper.py)
└── docs/               # Additional documentation
```

### Common Commands

- **Setup**: `uv sync`
- **Run app**: `uv run transcode`
- **Run tests**: `uv run pytest`
- **Single test**: `uv run pytest tests/test_agent.py::test_agent_run_no_tool_calls`

See [CLAUDE.md](CLAUDE.md) for more commands and troubleshooting.

## Design Highlights

- **Responses API** — Direct tool dispatch instead of Assistants API; gives precise control over agent flow
- **Docker containers** — Go and Rust compilation sandboxed with `--network none`
- **Conversation memory** — Agent remembers prior steps via `response_id`, enabling complex multi-step workflows
- **Streaming** — User sees reasoning in real-time before tool calls execute

## Contributing

This is a demonstration project. For bugs or improvements, check [CLAUDE.md](CLAUDE.md) for development guidance.

## License

See LICENSE file (if applicable).
