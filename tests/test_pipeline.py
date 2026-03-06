"""Tests for run_pipeline."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from pipeline import run_pipeline
from pipeline.destinations import FileDestination
from pipeline.sources import FileSource


class TestRunPipeline:
    """Tests for run_pipeline with mocked processor."""

    def test_run_pipeline_reads_source_processes_writes_destination(self, tmp_path):
        input_path = tmp_path / "in.txt"
        input_path.write_text("input content", encoding="utf-8")
        output_path = tmp_path / "out.txt"

        mock_processor = MagicMock()
        mock_processor.process.return_value = "processed result"

        result = run_pipeline(
            FileSource(input_path),
            FileDestination(output_path),
            processor=mock_processor,
        )

        mock_processor.process.assert_called_once_with("input content")
        assert output_path.read_text(encoding="utf-8") == "processed result"
        assert result == "processed result"

    def test_run_pipeline_returns_processor_output(self, tmp_path):
        (tmp_path / "in.txt").write_text("any", encoding="utf-8")
        output_path = tmp_path / "out.txt"
        mock_processor = MagicMock()
        mock_processor.process.return_value = "returned value"

        result = run_pipeline(
            FileSource(tmp_path / "in.txt"),
            FileDestination(output_path),
            processor=mock_processor,
        )

        assert result == "returned value"
        assert output_path.read_text(encoding="utf-8") == "returned value"

    def test_run_pipeline_uses_default_processor_when_none(self, tmp_path, monkeypatch):
        """Without passing processor, OpenAIProcessor is used (we only check it runs)."""
        input_path = tmp_path / "in.txt"
        input_path.write_text("hello", encoding="utf-8")
        output_path = tmp_path / "out.txt"

        mock_create = MagicMock()
        mock_choice = MagicMock()
        mock_choice.message.content = "api response"
        mock_create.return_value.choices = [mock_choice]

        with patch(
            "pipeline.processor.openai_processor.OpenAI"
        ) as mock_openai_class:
            mock_client = MagicMock()
            mock_client.chat.completions.create = mock_create
            mock_openai_class.return_value = mock_client
            monkeypatch.setenv("OPENAI_API_KEY", "sk-test")

            result = run_pipeline(
                FileSource(input_path),
                FileDestination(output_path),
            )

        assert result == "api response"
        assert output_path.read_text(encoding="utf-8") == "api response"
        mock_create.assert_called_once()
