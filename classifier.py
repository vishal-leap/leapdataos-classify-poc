"""
LLM-based classifier for Oracle assets: Technical Utility vs Business Function.
Uses OpenAI (gpt-4-turbo or gpt-4o) with a strict system prompt to minimize hallucinations.
"""

import json
import logging
import os
from typing import Any, Dict, List, Literal, Optional, Tuple

from openai import OpenAI

logger = logging.getLogger(__name__)

Classification = Literal["Technical Utility", "Business Function"]

SYSTEM_PROMPT = """You are a data governance classifier. Your task is to classify Oracle database objects (tables and stored procedures) into exactly one of two categories based ONLY on the metadata provided. Do not infer or assume anything beyond the given metadata.

## Categories

1. **Technical Utility**
   Objects that handle cross-cutting, infrastructure, or support concerns. Examples (by naming or purpose when evident from metadata):
   - Logging, error handling, auditing
   - Scheduling, job queues, ETL metadata
   - System/config tables (e.g. control tables, parameter tables)
   - Staging, temp, or internal utility tables/procedures
   - Generic helpers (e.g. write_log, raise_error, get_config)

2. **Business Function**
   Objects that contain or support domain logic relevant to business stakeholders. Examples:
   - Domain entities: orders, customers, products, invoices
   - Business processes: customer_valuation, calculate_tax, process_order
   - Tables/views that clearly represent business concepts (e.g. ORDER_LINES, CUSTOMER_ACCOUNTS)

## Rules (strict)

- Base your decision ONLY on: object name, schema, and any provided description/source snippet. Do not invent or assume context.
- If the name and metadata are ambiguous, prefer "Business Function" only when there is clear business-domain wording (e.g. order, customer, invoice, tax, valuation). Otherwise prefer "Technical Utility" for generic or technical-sounding names.
- Respond with a single JSON object: {"classification": "Technical Utility"} or {"classification": "Business Function"}, and optionally {"reason": "one short sentence"}.
- No other keys or text. No markdown code fences."""


def _build_user_message(node: Dict[str, Any]) -> str:
    """Build the user message from node metadata (name and other fields only)."""
    parts = [
        "Classify this Oracle object using only the metadata below.",
        "",
        "Node type: " + str(node.get("node_type", "Unknown")),
        "Name (identifier): " + str(node.get("name") or ""),
    ]
    if node.get("schema"):
        parts.append("Schema: " + str(node["schema"]))
    if node.get("table"):
        parts.append("Table name: " + str(node["table"]))
    if node.get("procedureName"):
        parts.append("Procedure/function name: " + str(node["procedureName"]))
    if node.get("description"):
        parts.append("Description/comment: " + str(node["description"]))
    if node.get("sourceCode"):
        parts.append("Source snippet (may be truncated):\n" + str(node["sourceCode"]))
    return "\n".join(parts)


def _parse_response(content: str) -> Classification:
    """Parse LLM response to classification; default to Technical Utility on parse error."""
    content = (content or "").strip()
    # Allow optional markdown code block
    if content.startswith("```"):
        lines = content.split("\n")
        content = "\n".join(
            line for line in lines if not line.strip().startswith("```")
        )
    try:
        data = json.loads(content)
        c = (data.get("classification") or "").strip()
        if c == "Business Function":
            return "Business Function"
        if c == "Technical Utility":
            return "Technical Utility"
    except json.JSONDecodeError:
        pass
    logger.warning("classifier_parse_fallback", raw=content[:200])
    return "Technical Utility"


def classify_node(
    node: Dict[str, Any],
    *,
    model: str = "gpt-4o",
    client: Optional[OpenAI] = None,
) -> Tuple[Classification, Optional[str]]:
    """
    Classify a single node (Table or Procedure) into Technical Utility or Business Function.
    Returns (classification, optional_reason).
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY must be set in the environment")
    if client is None:
        client = OpenAI(api_key=api_key)

    user_message = _build_user_message(node)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0,
        max_tokens=150,
    )
    choice = response.choices[0] if response.choices else None
    content = choice.message.content if choice and choice.message else ""
    classification = _parse_response(content)
    reason = None
    try:
        data = json.loads(
            content.replace("```json", "").replace("```", "").strip()
        )
        reason = data.get("reason")
    except Exception:
        pass
    return classification, reason


def classify_batch(
    nodes: List[Dict[str, Any]],
    *,
    model: str = "gpt-4o",
    client: Optional[OpenAI] = None,
) -> List[Tuple[Classification, Optional[str]]]:
    """Classify multiple nodes; returns list of (classification, reason) in same order."""
    if client is None:
        client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY") or "")
    results = []
    for node in nodes:
        try:
            result = classify_node(node, model=model, client=client)
            results.append(result)
        except Exception as e:
            logger.exception("classify_node_failed", node_id=node.get("id"), error=str(e))
            results.append(("Technical Utility", f"Error: {e}"))
    return results
