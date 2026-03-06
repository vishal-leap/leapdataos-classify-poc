"""Tests for Neo4jSource (mocked driver)."""

from unittest.mock import MagicMock, patch

import pytest

from pipeline.sources import Neo4jConnectionError, Neo4jSource


class TestNeo4jSourceVerifyConnectivity:
    """Tests for Neo4jSource.verify_connectivity (Neo4j connection tests)."""

    def test_verify_connectivity_raises_when_not_configured(self, monkeypatch):
        monkeypatch.delenv("NEO4J_URI", raising=False)
        monkeypatch.delenv("NEO4J_USER", raising=False)
        source = Neo4jSource()
        with pytest.raises(Neo4jConnectionError, match="Neo4j connection not configured"):
            source.verify_connectivity()

    def test_verify_connectivity_returns_true_when_ok(self, monkeypatch):
        monkeypatch.setenv("NEO4J_URI", "bolt://localhost:7687")
        monkeypatch.setenv("NEO4J_USER", "neo4j")
        monkeypatch.setenv("NEO4J_PASSWORD", "secret")
        mock_driver = MagicMock()
        with patch("pipeline.sources.neo4j_source.GraphDatabase") as mock_gdb:
            mock_gdb.driver.return_value = mock_driver
            source = Neo4jSource()
            result = source.verify_connectivity()
        assert result is True
        mock_driver.verify_connectivity.assert_called_once()
        mock_driver.close.assert_called_once()

    def test_verify_connectivity_raises_on_driver_failure(self, monkeypatch):
        monkeypatch.setenv("NEO4J_URI", "bolt://localhost:7687")
        monkeypatch.setenv("NEO4J_USER", "neo4j")
        monkeypatch.setenv("NEO4J_PASSWORD", "secret")
        mock_driver = MagicMock()
        mock_driver.verify_connectivity.side_effect = OSError("Connection refused")
        with patch("pipeline.sources.neo4j_source.GraphDatabase") as mock_gdb:
            mock_gdb.driver.return_value = mock_driver
            source = Neo4jSource()
            with pytest.raises(Neo4jConnectionError, match="Neo4j connection failed"):
                source.verify_connectivity()
        mock_driver.close.assert_called_once()

    def test_verify_connectivity_closes_driver_even_on_failure(self, monkeypatch):
        monkeypatch.setenv("NEO4J_URI", "bolt://localhost:7687")
        monkeypatch.setenv("NEO4J_USER", "neo4j")
        mock_driver = MagicMock()
        mock_driver.verify_connectivity.side_effect = RuntimeError("fail")
        with patch("pipeline.sources.neo4j_source.GraphDatabase") as mock_gdb:
            mock_gdb.driver.return_value = mock_driver
            source = Neo4jSource()
            with pytest.raises(Neo4jConnectionError):
                source.verify_connectivity()
        mock_driver.close.assert_called_once()


class TestNeo4jSource:
    """Tests for Neo4jSource with mocked Neo4j driver."""

    def test_read_raises_when_connection_not_configured(self, monkeypatch):
        monkeypatch.delenv("NEO4J_URI", raising=False)
        monkeypatch.delenv("NEO4J_USER", raising=False)
        source = Neo4jSource()
        with pytest.raises(ValueError, match="Neo4j connection not configured"):
            source.read()

    def test_read_returns_formatted_labels_and_procedures(self, monkeypatch):
        monkeypatch.setenv("NEO4J_URI", "bolt://localhost:7687")
        monkeypatch.setenv("NEO4J_USER", "neo4j")
        monkeypatch.setenv("NEO4J_PASSWORD", "secret")

        # session.run() is called: labels, relationshipTypes, then procedures (SHOW or CALL)
        mock_session = MagicMock()
        mock_session.run.side_effect = [
            [{"label": "User"}, {"label": "Product"}],
            [{"relationshipType": "OWNS"}],
            [{"name": "db.labels", "signature": "()"}],
        ]

        mock_driver = MagicMock()
        mock_driver.session.return_value.__enter__ = lambda self: mock_session
        mock_driver.session.return_value.__exit__ = lambda self, *a: None

        with patch("pipeline.sources.neo4j_source.GraphDatabase") as mock_gdb:
            mock_gdb.driver.return_value = mock_driver
            source = Neo4jSource()
            result = source.read()

        assert "## Node labels (tables)" in result
        assert "- Product" in result
        assert "- User" in result
        assert "## Relationship types" in result
        assert "- OWNS" in result
        assert "## Procedures" in result
        mock_driver.close.assert_called_once()

    def test_init_uses_explicit_uri_user_password(self):
        with patch("pipeline.sources.neo4j_source.GraphDatabase") as mock_gdb:
            mock_driver = MagicMock()
            mock_session = MagicMock()
            mock_session.run.return_value = iter([])
            mock_driver.session.return_value.__enter__ = lambda self: mock_session
            mock_driver.session.return_value.__exit__ = lambda self, *a: None
            mock_gdb.driver.return_value = mock_driver

            source = Neo4jSource(uri="bolt://host:7687", user="u", password="p")
            source.read()

        mock_gdb.driver.assert_called_once_with("bolt://host:7687", auth=("u", "p"))
