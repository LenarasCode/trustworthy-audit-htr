from dataclasses import dataclass
from typing import Protocol

from PIL import Image


@dataclass
class LineResult:
    text: str
    confidence: float  # in [0, 1]; for TrOCR: geometric mean of generated-token probabilities


class Recognizer(Protocol):
    version: str

    def recognize(self, lines: list[Image.Image], context: dict | None = None) -> list[LineResult]:
        """Recognize a batch of single-line images; one result per input, same order."""
        ...
