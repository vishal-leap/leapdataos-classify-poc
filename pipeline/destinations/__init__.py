"""Output destinations for the pipeline."""

from pipeline.destinations.base import Destination
from pipeline.destinations.file_destination import FileDestination

__all__ = ["Destination", "FileDestination"]
