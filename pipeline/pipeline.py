"""Main pipeline: source -> LLM -> destination."""

from pipeline.destinations.base import Destination
from pipeline.processor.openai_processor import OpenAIProcessor
from pipeline.sources.base import Source


def run_pipeline(
    source: Source,
    destination: Destination,
    *,
    processor: OpenAIProcessor | None = None,
) -> str:
    """
    Run the pipeline: read from source, process with LLM, write to destination.
    Returns the processed output string.
    """
    processor = processor or OpenAIProcessor()
    content = source.read()
    result = processor.process(content)
    destination.write(result)
    return result
