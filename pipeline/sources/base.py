"""Base class for pipeline sources."""

from abc import ABC, abstractmethod


class Source(ABC):
    """Abstract source that yields input content for the pipeline."""

    @abstractmethod
    def read(self) -> str:
        """Read and return the full input content."""
        pass
