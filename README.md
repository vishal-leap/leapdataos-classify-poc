# Clasify Pipeline

A Python pipeline that (1) optionally fetches **tables and procedures from Neo4j** and saves them to `input_neo4j.txt`, and (2) runs your **prompt** (`input.txt`) through OpenAI's LLM and writes the result to `output.txt`. When using `--from-neo4j`, the LLM receives both the Neo4j schema and your prompt.

## Setup

1. **Create a virtual environment (recommended):**

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Linux/macOS
   # or:  .venv\Scripts\activate   # Windows
   ```

2. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   # For running tests:
   pip install -r requirements-dev.txt
   ```

3. **Configure environment:**

   Copy `.env.example` to `.env` and set the required variables:

   ```bash
   cp .env.example .env
   ```

   **Required (OpenAI):**

   - `OPENAI_API_KEY` – Your OpenAI API key

   **Required when using `--from-neo4j` (Neo4j connection):**

   - `NEO4J_URI` – Neo4j bolt URI (e.g. `bolt://localhost:7687`)
   - `NEO4J_USER` – Neo4j user (e.g. `neo4j`)
   - `NEO4J_PASSWORD` – Neo4j password

   **Optional:**

   - `OPENAI_MODEL` – Model to use (default: `gpt-4o-mini`)

## Usage

You always provide **input.txt** (your prompt to the LLM) and **output.txt** (where the LLM response is written).

**Prompt only (no Neo4j):**

```bash
python main.py input.txt output.txt
```

**With Neo4j (fetch schema and send schema + prompt to LLM):**

1. Fetches all node labels, relationship types, and procedures from Neo4j.
2. Saves them to **input_neo4j.txt** (or a path you set with `--neo4j-schema-file`).
3. Sends the schema plus your prompt (`input.txt`) to the LLM and writes the result to **output.txt**.

```bash
python main.py input.txt output.txt --from-neo4j
```

**Verify Neo4j connection (no pipeline run):**

```bash
python main.py --verify-neo4j
```

**Options:**

- `INPUT` `OUTPUT`              Prompt file and output file (required for pipeline)
- `--from-neo4j`               Fetch Neo4j schema → input_neo4j file, then run schema + prompt through LLM
- `--neo4j-schema-file FILE`    Where to save Neo4j schema (default: `input_neo4j.txt`)
- `--verify-neo4j`             Test Neo4j connection and exit
- `--model MODEL`               OpenAI model (default: `gpt-4o-mini`)
- `--system-prompt S`           System prompt for the LLM

**Examples:**

```bash
python main.py input.txt output.txt
python main.py input.txt output.txt --from-neo4j
python main.py --verify-neo4j
python main.py input.txt output.txt --from-neo4j --neo4j-schema-file schema.txt
```

## Using as a library

**File as input:**

```python
from pipeline import run_pipeline
from pipeline.sources import FileSource
from pipeline.destinations import FileDestination
from pipeline.processor import OpenAIProcessor

source = FileSource("input.txt")
destination = FileDestination("output.txt")
processor = OpenAIProcessor(
    model="gpt-4o-mini",
    system_prompt="You are a helpful assistant. Summarize the following.",
)
result = run_pipeline(source, destination, processor=processor)
```

**Neo4j as input (connection from environment or explicit):**

```python
from pipeline import run_pipeline
from pipeline.sources import Neo4jSource
from pipeline.destinations import FileDestination
from pipeline.processor import OpenAIProcessor

# Uses NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD from environment
source = Neo4jSource()
# Or pass explicitly:
# source = Neo4jSource(uri="bolt://localhost:7687", user="neo4j", password="secret")
destination = FileDestination("output.txt")
result = run_pipeline(source, destination, processor=OpenAIProcessor())
```

## Testing

```bash
pip install -r requirements-dev.txt
pytest
```

Tests cover sources (file, Neo4j mocked, string), destinations, the OpenAI processor (mocked), the pipeline runner, Neo4j connection verification (`verify_connectivity`), and the CLI (including `--from-neo4j` and `--verify-neo4j`). No API key or Neo4j instance is required to run tests.

## Project layout

```
pipeline/
  sources/       Input sources (file, Neo4j)
  processor/     OpenAI LLM processor
  destinations/  Output destination (file)
  pipeline.py    Pipeline runner
tests/           Pytest test cases
main.py          CLI entrypoint
requirements.txt
requirements-dev.txt
.env.example
```
