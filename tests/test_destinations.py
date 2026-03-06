"""Tests for pipeline destinations."""

from pathlib import Path

import pytest

from pipeline.destinations import FileDestination


class TestFileDestination:
    """Tests for FileDestination."""

    def test_write_creates_file_with_content(self, tmp_path):
        path = tmp_path / "out.txt"
        dest = FileDestination(path)
        dest.write("hello world")
        assert path.read_text(encoding="utf-8") == "hello world"

    def test_write_accepts_str_path(self, tmp_path):
        path = tmp_path / "out.txt"
        dest = FileDestination(str(path))
        dest.write("content")
        assert path.read_text(encoding="utf-8") == "content"

    def test_write_creates_parent_dirs(self, tmp_path):
        path = tmp_path / "a" / "b" / "out.txt"
        dest = FileDestination(path)
        dest.write("nested")
        assert path.read_text(encoding="utf-8") == "nested"

    def test_write_overwrites_existing(self, tmp_path):
        path = tmp_path / "out.txt"
        path.write_text("old", encoding="utf-8")
        dest = FileDestination(path)
        dest.write("new")
        assert path.read_text(encoding="utf-8") == "new"

    def test_write_empty_string(self, tmp_path):
        path = tmp_path / "out.txt"
        dest = FileDestination(path)
        dest.write("")
        assert path.read_text(encoding="utf-8") == ""
