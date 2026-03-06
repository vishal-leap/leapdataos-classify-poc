"""Tests for pipeline sources."""

from pathlib import Path

import pytest

from pipeline.sources import FileSource


class TestFileSource:
    """Tests for FileSource."""

    def test_read_returns_file_content(self, tmp_path):
        path = tmp_path / "input.txt"
        path.write_text("hello world\n", encoding="utf-8")
        source = FileSource(path)
        assert source.read() == "hello world\n"

    def test_read_accepts_str_path(self, tmp_path):
        path = tmp_path / "input.txt"
        path.write_text("content", encoding="utf-8")
        source = FileSource(str(path))
        assert source.read() == "content"

    def test_read_utf8(self, tmp_path):
        path = tmp_path / "input.txt"
        path.write_text("café 日本語", encoding="utf-8")
        source = FileSource(path)
        assert source.read() == "café 日本語"

    def test_read_empty_file(self, tmp_path):
        path = tmp_path / "empty.txt"
        path.touch()
        source = FileSource(path)
        assert source.read() == ""

    def test_read_nonexistent_file_raises(self, tmp_path):
        path = tmp_path / "missing.txt"
        source = FileSource(path)
        with pytest.raises(FileNotFoundError):
            source.read()
