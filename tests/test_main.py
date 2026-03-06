"""Tests for main CLI."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from main import main


class TestMainCLI:
    """Tests for main() CLI."""

    def test_requires_openai_api_key(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "")
        with patch("main.run_pipeline") as mock_run:
            with patch("sys.argv", ["main.py", "in.txt", "out.txt"]):
                with pytest.raises(SystemExit):
                    main()
        mock_run.assert_not_called()

    def test_requires_input_and_output_files(self, openai_api_key):
        with patch("main.run_pipeline") as mock_run:
            with patch("sys.argv", ["main.py"]):
                with pytest.raises(SystemExit):
                    main()
        mock_run.assert_not_called()

    def test_requires_two_files(self, openai_api_key):
        with patch("main.run_pipeline") as mock_run:
            with patch("sys.argv", ["main.py", "only_one.txt"]):
                with pytest.raises(SystemExit):
                    main()
        mock_run.assert_not_called()

    def test_calls_pipeline_with_input_and_output_files(self, openai_api_key, tmp_path):
        inp = tmp_path / "in.txt"
        inp.write_text("question", encoding="utf-8")
        out = tmp_path / "out.txt"

        with patch("main.run_pipeline") as mock_run:
            with patch("sys.argv", ["main.py", str(inp), str(out)]):
                main()

        mock_run.assert_called_once()
        call = mock_run.call_args
        source, dest, kwargs = call[0][0], call[0][1], call[1]
        assert source.path == inp
        assert dest.path == out
        assert "processor" in kwargs

    def test_from_neo4j_requires_neo4j_env(self, openai_api_key, tmp_path, monkeypatch):
        monkeypatch.setenv("NEO4J_URI", "")
        monkeypatch.setenv("NEO4J_USER", "")
        inp = tmp_path / "in.txt"
        inp.write_text("prompt", encoding="utf-8")
        out = tmp_path / "out.txt"
        with patch("main.load_dotenv"):  # avoid .env overwriting our empty env
            with patch("main.run_pipeline") as mock_run:
                with patch("sys.argv", ["main.py", str(inp), str(out), "--from-neo4j"]):
                    with pytest.raises(SystemExit):
                        main()
        mock_run.assert_not_called()

    def test_from_neo4j_saves_schema_and_runs_pipeline_with_combined_content(
        self, openai_api_key, tmp_path, monkeypatch
    ):
        monkeypatch.setenv("NEO4J_URI", "bolt://localhost:7687")
        monkeypatch.setenv("NEO4J_USER", "neo4j")
        monkeypatch.setenv("NEO4J_PASSWORD", "x")
        inp = tmp_path / "in.txt"
        inp.write_text("Summarize the schema.", encoding="utf-8")
        out = tmp_path / "out.txt"
        schema_file = tmp_path / "input_neo4j.txt"
        schema_content = "## Node labels (tables)\n- User"

        with patch("main.run_pipeline") as mock_run:
            with patch("main.Neo4jSource") as mock_neo4j_class:
                mock_neo4j = MagicMock()
                mock_neo4j.read.return_value = schema_content
                mock_neo4j_class.return_value = mock_neo4j
                with patch("sys.argv", [
                    "main.py", str(inp), str(out),
                    "--from-neo4j", "--neo4j-schema-file", str(schema_file),
                ]):
                    main()

        mock_neo4j.read.assert_called_once()
        assert schema_file.exists()
        assert schema_file.read_text(encoding="utf-8") == schema_content
        mock_run.assert_called_once()
        source = mock_run.call_args[0][0]
        assert type(source).__name__ == "StringSource"
        assert schema_content in source.read()
        assert "Summarize the schema." in source.read()
        assert "Prompt:" in source.read()
        assert mock_run.call_args[0][1].path == out

    def test_from_neo4j_uses_custom_schema_file_when_specified(
        self, openai_api_key, tmp_path, monkeypatch
    ):
        monkeypatch.setenv("NEO4J_URI", "bolt://localhost:7687")
        monkeypatch.setenv("NEO4J_USER", "neo4j")
        monkeypatch.setenv("NEO4J_PASSWORD", "x")
        inp = tmp_path / "in.txt"
        inp.write_text("prompt", encoding="utf-8")
        out = tmp_path / "out.txt"
        custom_schema = tmp_path / "my_schema.txt"

        with patch("main.run_pipeline") as mock_run:
            with patch("main.Neo4jSource") as mock_neo4j_class:
                mock_neo4j = MagicMock()
                mock_neo4j.read.return_value = "schema"
                mock_neo4j_class.return_value = mock_neo4j
                with patch("sys.argv", [
                    "main.py", str(inp), str(out),
                    "--from-neo4j", "--neo4j-schema-file", str(custom_schema),
                ]):
                    main()

        assert custom_schema.exists()
        assert custom_schema.read_text(encoding="utf-8") == "schema"

    def test_passes_model_and_system_prompt_to_processor(self, openai_api_key, tmp_path):
        inp = tmp_path / "in.txt"
        inp.write_text("x", encoding="utf-8")
        out = tmp_path / "out.txt"
        with patch("main.run_pipeline") as mock_run:
            with patch("sys.argv", [
                "main.py", str(inp), str(out),
                "--model", "gpt-4o",
                "--system-prompt", "Custom prompt.",
            ]):
                main()

        processor = mock_run.call_args[1]["processor"]
        assert processor.model == "gpt-4o"
        assert processor.system_prompt == "Custom prompt."


class TestVerifyNeo4j:
    """Tests for --verify-neo4j (Neo4j connection test)."""

    def test_verify_neo4j_exits_1_when_env_missing(self, monkeypatch):
        monkeypatch.setenv("NEO4J_URI", "")
        monkeypatch.setenv("NEO4J_USER", "")
        with patch("main.load_dotenv"):
            with patch("sys.argv", ["main.py", "--verify-neo4j"]):
                with pytest.raises(SystemExit) as exc_info:
                    main()
        assert exc_info.value.code == 1

    def test_verify_neo4j_succeeds_when_connection_ok(self, monkeypatch, capsys):
        monkeypatch.setenv("NEO4J_URI", "bolt://localhost:7687")
        monkeypatch.setenv("NEO4J_USER", "neo4j")
        monkeypatch.setenv("NEO4J_PASSWORD", "x")
        with patch("main.Neo4jSource") as mock_neo4j_class:
            mock_neo4j = MagicMock()
            mock_neo4j.verify_connectivity.return_value = True
            mock_neo4j_class.return_value = mock_neo4j
            with patch("sys.argv", ["main.py", "--verify-neo4j"]):
                main()
        out = capsys.readouterr().out
        assert "Neo4j connection successful" in out
        mock_neo4j.verify_connectivity.assert_called_once()

    def test_verify_neo4j_exits_1_when_connection_fails(self, monkeypatch):
        from pipeline.sources import Neo4jConnectionError
        monkeypatch.setenv("NEO4J_URI", "bolt://localhost:7687")
        monkeypatch.setenv("NEO4J_USER", "neo4j")
        monkeypatch.setenv("NEO4J_PASSWORD", "x")
        with patch("main.Neo4jSource") as mock_neo4j_class:
            mock_neo4j = MagicMock()
            mock_neo4j.verify_connectivity.side_effect = Neo4jConnectionError("Connection refused")
            mock_neo4j_class.return_value = mock_neo4j
            with patch("sys.argv", ["main.py", "--verify-neo4j"]):
                with patch("sys.exit") as mock_exit:
                    main()
                    mock_exit.assert_called_once_with(1)
