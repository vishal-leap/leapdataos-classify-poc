"""
Neo4j connection and Cypher queries for Oracle Table and Procedure assets.
Uses the same node structure as oracle-internal-representation-poc1:
- TableAsset: name (uais_uri), schema, table, legacyName
- ProcedureAsset: name (uais_uri), procedureName, schema, sourceCode, description
"""

import os
import logging
from typing import Any, Dict, List

from neo4j import GraphDatabase, Driver

logger = logging.getLogger(__name__)


def get_neo4j_driver() -> Driver:
    """Create and return a Neo4j driver from environment variables."""
    uri = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
    user = os.environ.get("NEO4J_USER", "neo4j")
    password = os.environ.get("NEO4J_PASSWORD", "password")
    if not password:
        raise ValueError("NEO4J_PASSWORD must be set")
    return GraphDatabase.driver(uri, auth=(user, password))


def get_database() -> str:
    """Return Neo4j database name from environment."""
    return os.environ.get("NEO4J_DATABASE", "neo4j")


def fetch_table_assets(driver: Driver, database: str) -> List[Dict[str, Any]]:
    """
    Fetch all TableAsset nodes with metadata needed for classification.
    Returns list of dicts with: id (name), name, schema, table, legacyName, node_type.
    """
    query = """
    MATCH (t:TableAsset)
    WHERE t.name IS NOT NULL AND t.name <> "TableAsset"
    RETURN t.name AS id,
           t.name AS name,
           t.schema AS schema,
           t.table AS table,
           t.legacyName AS legacyName
    """
    with driver.session(database=database) as session:
        result = session.run(query)
        rows = [dict(record) for record in result]
    for row in rows:
        row["node_type"] = "Table"
    logger.info("fetched_table_assets", count=len(rows))
    return rows


def fetch_procedure_assets(driver: Driver, database: str) -> List[Dict[str, Any]]:
    """
    Fetch all ProcedureAsset nodes with metadata needed for classification.
    Returns list of dicts with: id (name), name, procedureName, schema, sourceCode (truncated), description, node_type.
    """
    query = """
    MATCH (p:ProcedureAsset)
    WHERE p.name IS NOT NULL AND p.name <> "ProcedureAsset"
    RETURN p.name AS id,
           p.name AS name,
           p.procedureName AS procedureName,
           p.schema AS schema,
           p.sourceCode AS sourceCode,
           p.description AS description
    """
    with driver.session(database=database) as session:
        result = session.run(query)
        rows = [dict(record) for record in result]
    for row in rows:
        row["node_type"] = "Procedure"
        # Truncate sourceCode for LLM context (e.g. first 4000 chars to stay within token limits)
        sc = row.get("sourceCode")
        if isinstance(sc, str) and len(sc) > 4000:
            row["sourceCode"] = sc[:4000] + "\n... [truncated]"
    logger.info("fetched_procedure_assets", count=len(rows))
    return rows


def fetch_all_classifiable_assets(driver: Driver, database: str) -> List[Dict[str, Any]]:
    """Fetch both TableAsset and ProcedureAsset nodes for classification."""
    tables = fetch_table_assets(driver, database)
    procedures = fetch_procedure_assets(driver, database)
    return tables + procedures


def set_classification(
    driver: Driver,
    database: str,
    node_id: str,
    node_type: str,
    classification: str,
    label: str,
) -> None:
    """
    Set classification on a node. node_id is the asset's name (UAIS URI).
    classification: 'Technical Utility' | 'Business Function'
    label: 'TableAsset' | 'ProcedureAsset'
    """
    if label == "TableAsset":
        query = """
        MATCH (t:TableAsset {name: $node_id})
        SET t.businessCategory = $classification
        RETURN t.name AS id
        """
    else:
        query = """
        MATCH (p:ProcedureAsset {name: $node_id})
        SET p.businessCategory = $classification
        RETURN p.name AS id
        """
    with driver.session(database=database) as session:
        result = session.run(
            query,
            node_id=node_id,
            classification=classification,
        )
        result.consume()
