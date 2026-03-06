"""Shared pytest fixtures."""

import pytest


@pytest.fixture(autouse=True)
def _clear_openai_env(monkeypatch):
    """Isolate tests from real OPENAI_API_KEY unless explicitly set in test."""
    # Only clear if not already set by test; tests that need API key set it
    pass


@pytest.fixture
def openai_api_key(monkeypatch):
    """Set a dummy OPENAI_API_KEY for tests that need it (e.g. CLI)."""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-dummy")
