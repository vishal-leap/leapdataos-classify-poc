"""Base class for pipeline destinations."""

from abc import ABC, abstractmethod


class Destination(ABC):
    """Abstract destination that receives pipeline output."""

    @abstractmethod
    def write(self, content: str) -> None:
        """Write the given content to the destination."""
        pass
