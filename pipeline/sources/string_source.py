"""In-memory string source for the pipeline."""

from pipeline.sources.base import Source


class StringSource(Source):
    """Source that returns a fixed string (e.g. combined schema + prompt)."""

    def __init__(self, content: str) -> None:
        self._content = content

    def read(self) -> str:
        return self._content
