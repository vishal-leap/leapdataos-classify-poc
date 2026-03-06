"""Tests for StringSource."""

import pytest

from pipeline.sources import StringSource


def test_read_returns_content():
    source = StringSource("hello world")
    assert source.read() == "hello world"


def test_read_empty_string():
    source = StringSource("")
    assert source.read() == ""


def test_read_preserves_multiline():
    content = "line1\nline2\n"
    source = StringSource(content)
    assert source.read() == content
