from dataclasses import dataclass


@dataclass(frozen=True)
class EntitySpan:
    """A labeled span in the normalized text of one page."""

    label: str
    start: int
    end: int
