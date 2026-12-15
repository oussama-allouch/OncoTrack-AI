from typing import TYPE_CHECKING

from ..document_processing import ProcessedDocument
from .entities import EntitySpan
from .regex import extract_structured


if TYPE_CHECKING:
    from spacy.language import Language


def extract_ner(document: ProcessedDocument, document_id: str, nlp: "Language") -> dict:
    """Recognize entities page by page and associate them within each finding."""
    predictions = nlp.pipe(page.text for page in document.pages)
    entities = {
        page.page: tuple(
            EntitySpan(entity.label_, entity.start_char, entity.end_char)
            for entity in prediction.ents
        )
        for page, prediction in zip(document.pages, predictions, strict=True)
    }
    return extract_structured(document, document_id, entities)
