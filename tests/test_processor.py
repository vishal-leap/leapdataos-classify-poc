"""Tests for OpenAI processor (mocked)."""

from unittest.mock import MagicMock, patch

import pytest

from pipeline.processor import OpenAIProcessor


class TestOpenAIProcessor:
    """Tests for OpenAIProcessor with mocked OpenAI client."""

    @pytest.fixture
    def mock_client(self):
        """Create a mock OpenAI client with chat.completions.create returning a fixed message."""
        client = MagicMock()
        mock_choice = MagicMock()
        mock_choice.message.content = "Mocked LLM response"
        client.chat.completions.create.return_value.choices = [mock_choice]
        return client

    def test_process_returns_assistant_content(self, mock_client):
        with patch("pipeline.processor.openai_processor.OpenAI", return_value=mock_client):
            processor = OpenAIProcessor(api_key="sk-test")
            result = processor.process("user input")
        assert result == "Mocked LLM response"

    def test_process_calls_api_with_model_and_messages(self, mock_client):
        with patch("pipeline.processor.openai_processor.OpenAI", return_value=mock_client):
            processor = OpenAIProcessor(
                api_key="sk-test",
                model="gpt-4o",
                system_prompt="You are a helper.",
            )
            processor.process("hello")
        mock_client.chat.completions.create.assert_called_once()
        call_kw = mock_client.chat.completions.create.call_args.kwargs
        assert call_kw["model"] == "gpt-4o"
        messages = call_kw["messages"]
        assert len(messages) == 2
        assert messages[0]["role"] == "system" and messages[0]["content"] == "You are a helper."
        assert messages[1]["role"] == "user" and messages[1]["content"] == "hello"

    def test_process_uses_default_system_prompt_when_none(self, mock_client):
        with patch("pipeline.processor.openai_processor.OpenAI", return_value=mock_client):
            processor = OpenAIProcessor(api_key="sk-test")
            processor.process("hi")
        call_kw = mock_client.chat.completions.create.call_args.kwargs
        default = "Process the user input and respond clearly and concisely."
        assert call_kw["messages"][0]["content"] == default

    def test_process_handles_empty_content_in_response(self, mock_client):
        mock_client.chat.completions.create.return_value.choices[0].message.content = None
        with patch("pipeline.processor.openai_processor.OpenAI", return_value=mock_client):
            processor = OpenAIProcessor(api_key="sk-test")
            result = processor.process("input")
        assert result == ""

    def test_init_uses_env_for_api_key_and_model(self, monkeypatch, mock_client):
        monkeypatch.setenv("OPENAI_API_KEY", "sk-env-key")
        monkeypatch.setenv("OPENAI_MODEL", "gpt-4o-mini")
        with patch("pipeline.processor.openai_processor.OpenAI", return_value=mock_client) as mock_openai:
            processor = OpenAIProcessor()
        assert processor.model == "gpt-4o-mini"
        mock_openai.assert_called_once_with(api_key="sk-env-key")
        processor.process("x")
        mock_client.chat.completions.create.assert_called_once()
