import json
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from unittest.mock import Mock

import pytest

from app.document_processing import ProcessedDocument
from app.document_processing.text import normalize_page
from app.extraction.llm import MAX_INPUT_CHARACTERS, extract_llm
from app.extraction.llm_client import LlmExtractionError, LocalLlmClient


BACKEND = Path(__file__).resolve().parents[1]
MENTION = "Nodule pulmonaire du lobe inférieur droit, 1,2 cm contre 16 mm."


def quote(text, page=1):
    return {"page": page, "text": text}


@pytest.fixture
def report():
    first = normalize_page(
        f"Patient P001. TDM du 04/03/2026. {MENTION} Aucune nouvelle lésion.",
        1,
        "ocr",
    )
    second = normalize_page("Autre nodule hépatique de 22 mm.", 2, "pdf_text")
    return ProcessedDocument("pdf", "", (first, second))


@pytest.fixture
def draft():
    return {
        "patient_id": "P001",
        "exam_date": "2026-03-04",
        "new_lesions": False,
        "lesions": [
            {
                "organ": "lung",
                "presence": "present",
                "current_size_mm": 12,
                "previous_size_mm": 16,
                "source_evidence": {
                    "mention": quote(MENTION),
                    "organ": quote("pulmonaire"),
                    "presence": quote("Nodule pulmonaire"),
                    "current_size_mm": quote("1,2 cm"),
                    "previous_size_mm": quote("contre 16 mm"),
                },
            }
        ],
        "source_evidence": {
            "patient_id": quote("P001"),
            "exam_date": quote("04/03/2026"),
            "new_lesions": quote("Aucune nouvelle lésion."),
        },
    }


@pytest.fixture
def server():
    state = {"status": 200, "response": b"", "request": None}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            state["request"] = self.path, json.loads(body)
            self.send_response(state["status"])
            self.end_headers()
            self.wfile.write(state["response"])

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as http:
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{http.server_port}/v1", state
        finally:
            http.shutdown()
            thread.join()


def completion(draft, reason="stop"):
    return json.dumps(
        {
            "choices": [
                {"message": {"content": json.dumps(draft)}, "finish_reason": reason}
            ]
        }
    ).encode()


def test_grounded_output_through_local_http(report, draft, server):
    url, state = server
    state["response"] = completion(draft)
    result = extract_llm(report, "SYNTHETIC-DEMO", LocalLlmClient("local-test", url, 5))
    path, payload = state["request"]
    assert path == "/v1/chat/completions"
    assert payload["model"] == "local-test"
    assert not payload["stream"]
    assert (
        payload["response_format"]["json_schema"]["schema"]["additionalProperties"]
        is False
    )
    assert payload["messages"][0]["role"] == "system"
    assert json.loads(payload["messages"][1]["content"]) == [
        {"page": page.page, "text": page.text} for page in report.pages
    ]

    schema = json.loads(
        (BACKEND.parent / "docs/research/extraction.schema.json").read_text(
            encoding="utf-8"
        )
    )
    assert set(result) == set(schema["required"])
    assert result["document_id"] == "SYNTHETIC-DEMO"
    assert result["validation_status"] == "pending"
    assert result["new_lesions"] is False
    (lesion,) = result["lesions"]
    assert set(lesion) == set(schema["$defs"]["lesion"]["required"])
    assert lesion["lesion_id"] == "L001"
    assert (lesion["current_size_mm"], lesion["previous_size_mm"]) == (12, 16)
    assert lesion["review_reasons"] == [
        "ocr_uncertainty",
        "unclear_axis",
        "unknown_lesion_type",
    ]
    for item in (
        *lesion["source_evidence"].values(),
        *result["source_evidence"].values(),
    ):
        assert item["page"] == 1
        assert item["text"] == report.pages[0].text[item["start"] : item["end"]]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("current_size_mm", "12"),
        ("current_size_mm", -1),
        ("current_size_mm", float("inf")),
        ("presence", "absent"),
        ("current_axis", "diameter"),
        ("validation_status", "approved"),
    ],
)
def test_pydantic_rejects_invalid_fields(report, draft, key, value):
    draft["lesions"][0][key] = value
    client = Mock(spec=LocalLlmClient)
    client.complete.return_value = json.dumps(draft)
    with pytest.raises(LlmExtractionError, match="Pydantic validation"):
        extract_llm(report, "DEMO", client)


@pytest.mark.parametrize(
    ("citation", "error"),
    [
        (quote("22 mm", page=2), "wrong source page"),
        (quote("13 cm"), "unique source quote"),
        (quote("contre 16 mm"), "does not match"),
    ],
)
def test_invalid_measurement_provenance_is_rejected(report, draft, citation, error):
    draft["lesions"][0]["source_evidence"]["current_size_mm"] = citation
    client = Mock(spec=LocalLlmClient)
    client.complete.return_value = json.dumps(draft)
    with pytest.raises(LlmExtractionError, match=error):
        extract_llm(report, "DEMO", client)


def test_uncited_claims_abstain_without_losing_grounded_measurements(report, draft):
    draft["source_evidence"]["exam_date"] = None
    lesion = draft["lesions"][0]
    lesion["current_axis"] = "long"
    lesion["source_evidence"]["previous_size_mm"] = None
    client = Mock(spec=LocalLlmClient)
    client.complete.return_value = json.dumps(draft)
    result = extract_llm(report, "DEMO", client)
    (observation,) = result["lesions"]
    assert result["exam_date"] is None
    assert "exam_date" not in result["source_evidence"]
    assert observation["current_size_mm"] == 12
    assert observation["current_axis"] == "unknown"
    assert observation["previous_size_mm"] is None
    assert "conflicting_evidence" in observation["review_reasons"]


def test_ambiguous_mention_is_rejected(draft):
    page = normalize_page(f"{MENTION}\n{MENTION}", 1, "pdf_text")
    doc = ProcessedDocument("pdf", "", (page,))
    client = Mock(spec=LocalLlmClient)
    client.complete.return_value = json.dumps(
        {"lesions": draft["lesions"], "source_evidence": {}}
    )
    with pytest.raises(LlmExtractionError, match="unique source quote for mention"):
        extract_llm(doc, "DEMO", client)


@pytest.mark.parametrize("text", (" ", "a" * (MAX_INPUT_CHARACTERS + 1)))
def test_blank_or_oversized_source_is_rejected_before_request(text):
    doc = ProcessedDocument("txt", "", (normalize_page(text, None, "txt"),))
    client = Mock(spec=LocalLlmClient)
    with pytest.raises(LlmExtractionError):
        extract_llm(doc, "DEMO", client)
    client.complete.assert_not_called()


@pytest.mark.parametrize(
    ("status", "body", "error"),
    [
        (503, b"private input should not appear in the error", "HTTP 503"),
        (200, b"invalid wrapper", "invalid response"),
        (200, completion({}, "length"), "complete JSON answer"),
    ],
)
def test_provider_errors_are_reported_without_echoing_response(
    server, status, body, error
):
    url, state = server
    state.update(status=status, response=body)
    with pytest.raises(LlmExtractionError, match=error) as caught:
        LocalLlmClient("local-test", url, 5).complete([], {})
    assert body.decode() not in str(caught.value)


def test_cli_preserves_explicit_abstention(tmp_path, monkeypatch, server):
    url, state = server
    state["response"] = completion({"lesions": [], "source_evidence": {}})
    filename = tmp_path / "ambigu.txt"
    filename.write_text("Possible foyer. Mesure indéterminée.", encoding="utf-8")
    monkeypatch.setenv("ONCOTRACK_LLM_URL", url)
    monkeypatch.setenv("ONCOTRACK_LLM_MODEL", "local-test")
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "app.extraction",
            str(filename),
            "--llm",
            "--document-id",
            "DEMO",
        ],
        cwd=BACKEND,
        capture_output=True,
        check=True,
        timeout=15,
    )
    result = json.loads(run.stdout)
    assert result == {
        "schema_version": "0.1.0",
        "document_id": "DEMO",
        "patient_id": None,
        "exam_date": None,
        "new_lesions": None,
        "lesions": [],
        "source_evidence": {},
        "validation_status": "pending",
    }


def test_llm_rejects_nonlocal_destination():
    with pytest.raises(LlmExtractionError, match="loopback"):
        LocalLlmClient("local-test", "http://example.org/v1")


def test_rag_injects_curated_context_and_returns_application_citations(
    report, draft, server
):
    url, state = server
    state["response"] = completion(draft)
    citation = {
        "chunk_id": "recist/axes/0",
        "heading": "Axes",
        "text": "Utiliser le petit axe pour un ganglion.",
        "url": "https://recist.eortc.org/recist-1-1/",
        "similarity": 0.5,
    }
    retrieve = Mock(return_value=[citation])
    result = extract_llm(
        report, "DEMO", LocalLlmClient("local-test", url, 5), retrieve=retrieve
    )
    retrieve.assert_called_once_with("\n".join(page.text for page in report.pages))
    payload = state["request"][1]
    context = json.loads(payload["messages"][0]["content"].splitlines()[-1])
    assert context == [{key: citation[key] for key in ("chunk_id", "heading", "text")}]
    assert (
        json.loads(payload["messages"][1]["content"])[0]["text"] == report.pages[0].text
    )
    assert result["knowledge_citations"] == [citation]
    assert (
        result["extraction"]["lesions"][0]["source_evidence"]["current_size_mm"]["text"]
        == "1,2 cm"
    )
    assert result["extraction"]["validation_status"] == "pending"


def test_rag_rejects_quotes_present_only_in_knowledge_context(report, draft):
    lesion = draft["lesions"][0]
    lesion["current_size_mm"] = 15
    lesion["source_evidence"]["current_size_mm"] = quote("15 mm")
    client = Mock(spec=LocalLlmClient)
    client.complete.return_value = json.dumps(draft)
    citations = [
        {
            "chunk_id": "recist/ganglions/0",
            "heading": "Ganglions",
            "text": "Seuil de 15 mm.",
        }
    ]
    with pytest.raises(
        LlmExtractionError, match="unique source quote for current_size_mm"
    ):
        extract_llm(report, "DEMO", client, retrieve=lambda _: citations)
