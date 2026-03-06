"""Read input from a file."""

from pathlib import Path

from pipeline.sources.base import Source


class FileSource(Source):
    """Source that reads content from a file."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def read(self) -> str:
        return self.path.read_text(encoding="utf-8")
