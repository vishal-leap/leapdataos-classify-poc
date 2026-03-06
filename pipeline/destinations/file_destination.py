"""Write output to a file."""

from pathlib import Path

from pipeline.destinations.base import Destination


class FileDestination(Destination):
    """Destination that writes content to a file."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def write(self, content: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(content, encoding="utf-8")
