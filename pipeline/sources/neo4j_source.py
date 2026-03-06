"""Read schema (labels, relationship types, procedures) from Neo4j."""

import os
from typing import Any

from neo4j import GraphDatabase

from pipeline.sources.base import Source


class Neo4jConnectionError(Exception):
    """Raised when Neo4j connection or verification fails."""

    pass


class Neo4jSource(Source):
    """
    Source that reads node labels, relationship types, and procedures from Neo4j
    and returns them as formatted text.
    """

    def __init__(
        self,
        *,
        uri: str | None = None,
        user: str | None = None,
        password: str | None = None,
    ) -> None:
        self._uri = uri or os.environ.get("NEO4J_URI", "")
        self._user = user or os.environ.get("NEO4J_USER", "")
        self._password = password or os.environ.get("NEO4J_PASSWORD", "")

    def verify_connectivity(self) -> bool:
        """
        Verify that the Neo4j connection is valid. Raises Neo4jConnectionError
        on failure; returns True on success.
        """
        if not self._uri or not self._user:
            raise Neo4jConnectionError(
                "Neo4j connection not configured. Set NEO4J_URI and NEO4J_USER in .env"
            )
        driver = GraphDatabase.driver(
            self._uri,
            auth=(self._user, self._password),
        )
        try:
            driver.verify_connectivity()
            return True
        except Exception as e:
            raise Neo4jConnectionError(f"Neo4j connection failed: {e}") from e
        finally:
            driver.close()

    def read(self) -> str:
        """Connect to Neo4j, query labels and procedures, return formatted text."""
        if not self._uri or not self._user:
            raise ValueError(
                "Neo4j connection not configured. Set NEO4J_URI and NEO4J_USER in .env"
            )
        driver = GraphDatabase.driver(
            self._uri,
            auth=(self._user, self._password),
        )
        try:
            with driver.session() as session:
                sections: list[str] = []
                sections.append(self._read_labels(session))
                sections.append(self._read_relationship_types(session))
                sections.append(self._read_procedures(session))
                return "\n\n".join(s for s in sections if s)
        finally:
            driver.close()

    def _read_labels(self, session: Any) -> str:
        """Query node labels (CALL db.labels()) and format as text."""
        try:
            result = session.run("CALL db.labels()")
            labels = [record["label"] for record in result if record.get("label")]
            if not labels:
                return ""
            return "## Node labels (tables)\n" + "\n".join(f"- {label}" for label in sorted(labels))
        except Exception:
            return ""

    def _read_relationship_types(self, session: Any) -> str:
        """Query relationship types and format as text."""
        try:
            result = session.run("CALL db.relationshipTypes()")
            rels = [record["relationshipType"] for record in result if record.get("relationshipType")]
            if not rels:
                return ""
            return "## Relationship types\n" + "\n".join(f"- {r}" for r in sorted(rels))
        except Exception:
            return ""

    def _read_procedures(self, session: Any) -> str:
        """Query procedures (SHOW PROCEDURES or CALL dbms.procedures()) and format as text."""
        procedures: list[str] = []
        for query in ("SHOW PROCEDURES YIELD name, signature", "CALL dbms.procedures()"):
            try:
                result = session.run(query)
                for record in result:
                    name = record.get("name") or record.get("procedureName")
                    sig = record.get("signature") or record.get("procedureSignature") or ""
                    if name:
                        procedures.append(f"- {name}({sig})" if sig else f"- {name}")
                break
            except Exception:
                continue
        if not procedures:
            return ""
        return "## Procedures\n" + "\n".join(sorted(set(procedures)))
