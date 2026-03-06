#!/usr/bin/env python3
"""
CLI: Fetch Neo4j schema (optional), then run prompt (input.txt) through LLM → output.txt.

Usage:
  python main.py input.txt output.txt                    # prompt only
  python main.py input.txt output.txt --from-neo4j       # fetch Neo4j → input_neo4j.txt, then schema+prompt → LLM → output.txt
  python main.py --verify-neo4j                          # test Neo4j connection only
"""

import argparse
import os
import sys

from dotenv import load_dotenv

from pipeline import run_pipeline
from pipeline.destinations import FileDestination
from pipeline.processor import OpenAIProcessor
from pipeline.sources import FileSource, Neo4jConnectionError, Neo4jSource, StringSource


DEFAULT_NEO4J_SCHEMA_FILE = "input_neo4j.txt"


def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Fetch Neo4j schema (optional), run prompt through LLM to output file",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--from-neo4j",
        action="store_true",
        help="Fetch tables and procedures from Neo4j, save to input_neo4j file, then send schema + prompt to LLM",
    )
    parser.add_argument(
        "--neo4j-schema-file",
        default=DEFAULT_NEO4J_SCHEMA_FILE,
        metavar="FILE",
        help=f"Where to save Neo4j schema when using --from-neo4j (default: {DEFAULT_NEO4J_SCHEMA_FILE})",
    )
    parser.add_argument(
        "--verify-neo4j",
        action="store_true",
        help="Verify Neo4j connection and exit (requires NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD in .env)",
    )
    parser.add_argument(
        "files",
        nargs="*",
        metavar="FILE",
        help="INPUT OUTPUT (prompt file and output file)",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        help="OpenAI model (default: OPENAI_MODEL or gpt-4o-mini)",
    )
    parser.add_argument(
        "--system-prompt",
        default="Process the user input and respond clearly and concisely.",
        help="System prompt for the LLM",
    )
    args = parser.parse_args()

    if args.verify_neo4j:
        _run_verify_neo4j()
        return

    if not os.environ.get("OPENAI_API_KEY"):
        parser.error("OPENAI_API_KEY is not set. Set it in the environment or in a .env file.")

    if len(args.files) != 2:
        parser.error("Provide INPUT (prompt file) and OUTPUT (result file). Use --verify-neo4j to only test Neo4j.")
    input_file, output_file = args.files[0], args.files[1]

    if args.from_neo4j:
        if not os.environ.get("NEO4J_URI") or not os.environ.get("NEO4J_USER"):
            parser.error(
                "Neo4j connection required for --from-neo4j. "
                "Set NEO4J_URI, NEO4J_USER, and NEO4J_PASSWORD in .env"
            )
        schema = Neo4jSource().read()
        FileDestination(args.neo4j_schema_file).write(schema)
        prompt_content = FileSource(input_file).read()
        combined = f"{schema}\n\n---\n\nPrompt:\n{prompt_content}"
        source = StringSource(combined)
    else:
        source = FileSource(input_file)

    destination = FileDestination(output_file)
    processor = OpenAIProcessor(model=args.model, system_prompt=args.system_prompt)
    run_pipeline(source, destination, processor=processor)


def _run_verify_neo4j() -> None:
    """Verify Neo4j connection; exit 0 on success, 1 on failure."""
    if not os.environ.get("NEO4J_URI") or not os.environ.get("NEO4J_USER"):
        print("Neo4j connection not configured. Set NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD in .env", file=sys.stderr)
        sys.exit(1)
    try:
        Neo4jSource().verify_connectivity()
        print("Neo4j connection successful.")
    except Neo4jConnectionError as e:
        print(f"Neo4j connection failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
