import json

import pytest

from backend.app.knowledge.corpus import (
    CHUNK_CHARACTERS,
    DEFAULT_CORPUS,
    load_chunks,
    text_spans,
)


def test_curated_chunks_trace_back_to_the_repository_source():
    data = json.loads(DEFAULT_CORPUS.read_text(encoding="utf-8"))
    provenance = {
        (source["id"], section["id"]): (source, section)
        for source in data["sources"]
        for section in source["sections"]
    }
    chunks = load_chunks()
    assert {(chunk.source_id, chunk.section_id) for chunk in chunks} == set(provenance)
    assert len({chunk.chunk_id for chunk in chunks}) == len(chunks)
    for chunk in chunks:
        source, section = provenance[(chunk.source_id, chunk.section_id)]
        assert chunk.title == source["title"]
        assert chunk.url == source["url"]
        assert chunk.locator == section["locator"]
        assert chunk.corpus_version == data["version"]
        assert chunk.text == section["text"][chunk.start : chunk.end]
        assert len(chunk.text) <= CHUNK_CHARACTERS


def test_chunking_retains_exact_unicode_spans_and_skips_whitespace():
    text = "  petit axe\n\ngrand diamètre et mesure  "
    spans = list(text_spans(text, limit=13))
    assert all(0 < end - start <= 13 for start, end in spans)
    assert " ".join(
        " ".join(text[start:end].split()) for start, end in spans
    ) == " ".join(text.split())
    assert list(text_spans(" \n ")) == []


def test_duplicate_section_identity_is_rejected(tmp_path):
    data = json.loads(DEFAULT_CORPUS.read_text(encoding="utf-8"))
    data["sources"][0]["sections"].append(data["sources"][0]["sections"][0])
    path = tmp_path / "corpus.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate section ID"):
        load_chunks(path)


def test_faiss_ranks_across_query_chunks_and_resolves_citations():
    pytest.importorskip("faiss")
    pytest.importorskip("model2vec")
    from backend.app.knowledge.retrieval import KnowledgeIndex

    axes, nodes, selection, *_ = load_chunks()
    vectors = {
        f"{axes.heading}\n{axes.text}": [5, 0, 0],
        f"{nodes.heading}\n{nodes.text}": [0, 10, 0],
        f"{selection.heading}\n{selection.text}": [0, 0, 1],
        "x" * CHUNK_CHARACTERS: [1, 2, 0],
        "seconde partie": [0, 3, 0],
        "sans signal": [0, 0, 0],
    }
    index = KnowledgeIndex(
        (axes, nodes, selection), lambda texts: [vectors[text] for text in texts]
    )
    hits = index.search("x" * CHUNK_CHARACTERS + "\nseconde partie", limit=2)
    assert [hit["chunk_id"] for hit in hits] == [nodes.chunk_id, axes.chunk_id]
    assert hits[0]["similarity"] == 1.0
    assert hits[0]["text"] == nodes.text
    assert hits[0]["url"] == nodes.url
    assert index.search("sans signal") == []
