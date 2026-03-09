"""
Entry point for classifying Neo4j nodes (Oracle Tables and Stored Procedures)
into Technical Utility vs Business Function using OpenAI.
"""

import argparse
import logging
import os
import sys
from typing import Any, Dict, List

from dotenv import load_dotenv

from classifier import classify_node, Classification
from db_utils import (
    get_database_name,
    get_neo4j_driver,
    fetch_all_classifiable_assets,
    set_classification,
)

# Load .env from project root
load_dotenv()

# Configure logging: log classification results to stdout
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


def run_classification(
    *,
    write_to_neo4j: bool = True,
    model: str = "gpt-4o",
) -> None:
    """
    Fetch all TableAsset and ProcedureAsset nodes, classify each with the LLM,
    log results, and optionally write businessCategory back to Neo4j.
    """
    if not os.environ.get("OPENAI_API_KEY"):
        logger.error("OPENAI_API_KEY is not set. Exiting.")
        sys.exit(1)

    driver = get_neo4j_driver()
    database = get_database_name()
    try:
        assets = fetch_all_classifiable_assets(driver, database)
        if not assets:
            logger.info("no_assets_found", message="No TableAsset or ProcedureAsset nodes to classify.")
            return

        logger.info("classifying_assets", total=len(assets), model=model)

        from openai import OpenAI
        client = OpenAI()

        for node in assets:
            node_id = node.get("id") or node.get("name")
            node_type = node.get("node_type", "Unknown")
            display_name = node.get("procedureName") or node.get("table") or node_id

            try:
                classification, reason = classify_node(node, model=model, client=client)
            except Exception as e:
                logger.exception("classification_failed", node_id=node_id, error=str(e))
                classification = "Technical Utility"
                reason = str(e)

            # Log the classification in the output
            logger.info(
                "classification_result",
                node_id=node_id,
                node_type=node_type,
                display_name=display_name,
                classification=classification,
                reason=reason or "",
            )
            # Also print a readable line for quick scan
            print(
                f"[{classification}] {node_type}: {display_name} | id={node_id}"
                + (f" | reason={reason}" if reason else ""),
                flush=True,
            )

            if write_to_neo4j:
                label = "ProcedureAsset" if node_type == "Procedure" else "TableAsset"
                try:
                    set_classification(
                        driver,
                        database,
                        node_id=node_id,
                        node_type=node_type,
                        classification=classification,
                        label=label,
                    )
                except Exception as e:
                    logger.error(
                        "write_classification_failed",
                        node_id=node_id,
                        error=str(e),
                        exc_info=True,
                    )

        logger.info("classification_run_complete", total_processed=len(assets))
    finally:
        driver.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Classify Neo4j Oracle assets (Tables, Procedures) into Technical Utility vs Business Function."
    )
    parser.add_argument(
        "--no-write",
        action="store_true",
        help="Do not write classification (businessCategory) back to Neo4j; only log.",
    )
    parser.add_argument(
        "--model",
        default="gpt-4o",
        help="OpenAI model (default: gpt-4o). Use gpt-4-turbo if preferred.",
    )
    args = parser.parse_args()
    run_classification(
        write_to_neo4j=not args.no_write,
        model=args.model,
    )


if __name__ == "__main__":
    main()
