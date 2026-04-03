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
                "path": {
                    "type": "string",
                    "description": "Relative or absolute path to the file",
                },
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
                "path": {
                    "type": "string",
                    "description": "Output file path (e.g. samples/fibonacci.go)",
                },
                "content": {
                    "type": "string",
                    "description": "Full file content to write",
                },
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
                "code": {
                    "type": "string",
                    "description": "Full source code to type-check",
                },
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
                "code": {
                    "type": "string",
                    "description": "Full source code to compile",
                },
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
                "model": "gpt-5.4-nano",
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

                tool_outputs.append(
                    {
                        "type": "function_call_output",
                        "call_id": tc.call_id,
                        "output": result,
                    }
                )

            input_messages = tool_outputs

        self.last_response_id = current_response_id
