from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


DEFAULT_CORPUS = Path(__file__).resolve().parents[3] / "data/knowledge/recist-fr.json"
CHUNK_CHARACTERS = 450
Identifier = Annotated[str, Field(pattern=r"^[a-z0-9]+(?:[-.][a-z0-9]+)*$")]
Text = Annotated[str, Field(pattern=r"\S")]


class CorpusEntry(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Section(CorpusEntry):
    id: Identifier
    heading: Text
    locator: Text
    text: Text


class Source(CorpusEntry):
    id: Identifier
    title: Text
    url: Annotated[str, Field(pattern=r"^https://[^\s/]+(?:/[^\s]*)?$")]
    sections: Annotated[list[Section], Field(min_length=1)]


class Corpus(CorpusEntry):
    version: Identifier
    sources: Annotated[list[Source], Field(min_length=1)]


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    corpus_version: str
    source_id: str
    title: str
    url: str
    section_id: str
    heading: str
    locator: str
    start: int
    end: int
    text: str


def text_spans(text: str, limit: int = CHUNK_CHARACTERS):
    """Yield non-overlapping source coordinates without trimming internal text."""
    if limit < 1:
        raise ValueError("Chunk size must be positive")
    start = 0
    while start < len(text):
        while start < len(text) and text[start].isspace():
            start += 1
        if start == len(text):
            break
        end = min(start + limit, len(text))
        if end < len(text) and not text[end].isspace():
            boundary = text.rfind(" ", start, end)
            if boundary > start:
                end = boundary
        while text[end - 1].isspace():
            end -= 1
        yield start, end
        start = end


def load_chunks(path: Path = DEFAULT_CORPUS) -> tuple[Chunk, ...]:
    corpus = Corpus.model_validate_json(path.read_bytes())
    chunks = []
    sources = set()
    for source in corpus.sources:
        if source.id in sources:
            raise ValueError(f"Duplicate knowledge source ID: {source.id}")
        sources.add(source.id)
        sections = set()
        for section in source.sections:
            if section.id in sections:
                raise ValueError(f"Duplicate section ID in {source.id}: {section.id}")
            sections.add(section.id)
            for start, end in text_spans(section.text):
                chunks.append(
                    Chunk(
                        chunk_id=f"{source.id}/{section.id}/{start}",
                        corpus_version=corpus.version,
                        source_id=source.id,
                        title=source.title,
                        url=source.url,
                        section_id=section.id,
                        heading=section.heading,
                        locator=section.locator,
                        start=start,
                        end=end,
                        text=section.text[start:end],
                    )
                )
    return tuple(chunks)
