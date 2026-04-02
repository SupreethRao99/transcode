import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture(autouse=True)
def mock_openai_client():
    """Mock OpenAI client to avoid API key requirement during tests."""
    with patch("transcode.agent.OpenAI") as mock_openai_class:
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        yield mock_client
