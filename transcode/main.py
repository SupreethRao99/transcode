import os
import subprocess
import sys

from dotenv import load_dotenv
from rich.prompt import Prompt

from transcode import display
from transcode.agent import TranscodeAgent


def main() -> None:
    """Rich REPL entry point for the Transcode agent."""
    # Load environment variables from .env
    load_dotenv()

    # Check for OPENAI_API_KEY
    if not os.getenv("OPENAI_API_KEY"):
        display.print_error(
            "OPENAI_API_KEY not found. Please set it in .env or environment."
        )
        sys.exit(1)

    # Check if Docker is running
    try:
        subprocess.run(["docker", "info"], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        display.print_error(
            "Docker is not running or not installed. Please start Docker and try again."
        )
        sys.exit(1)

    # Print banner
    display.print_banner()

    # Create agent instance
    agent = TranscodeAgent()

    # REPL loop
    while True:
        try:
            user_input = Prompt.ask("[cyan]transcode[/cyan]")

            # Handle exit commands
            if user_input.lower() in ("exit", "quit", "q"):
                display.print_agent_message("Goodbye!")
                break

            # Skip empty input
            if not user_input.strip():
                continue

            # Run agent on valid input
            agent.run(user_input)

        except (KeyboardInterrupt, EOFError):
            display.print_agent_message("\nGoodbye!")
            break
        except Exception as e:
            display.print_error(f"An error occurred: {str(e)}")


if __name__ == "__main__":
    main()
