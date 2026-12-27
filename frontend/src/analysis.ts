import type { DocumentRecord, Examination, DocumentText } from "./api";

export const methods = {
  regex: "Regex",
  ner: "spaCy · NER",
  llm: "LLM local",
  llm_rag: "LLM + RAG",
};
export type Method = keyof typeof methods;
export const decisions = {
  draft: "Brouillon",
  validated: "Validée",
  rejected: "Rejetée",
};
export type Decision = keyof typeof decisions;
export type Revision = {
  id: number;
  run_id: number;
  reviewer_id: number;
  status: Decision;
  created_at: string;
};
export type Run = {
  id: number;
  document_id: number;
  method: Method;
  status: string;
  model_name: string | null;
  created_at: string;
  review: Revision | null;
};
export type ReportFile = DocumentRecord & { runs: Run[] };
export type Visit = Examination & { documents: ReportFile[] };
export type Workspace = {
  patient_id: number;
  code: string;
  examinations: Visit[];
};
export type Span = {
  page: number | null;
  start: number;
  end: number;
  text: string;
};
export type Evidence = Record<string, Span>;
export type Lesion = {
  lesion_id: string;
  reported_lesion_id: string | null;
  organ: string;
  location: string | null;
  lesion_type: string;
  presence: string;
  current_size_mm: number | null;
  previous_size_mm: number | null;
  current_axis: string;
  previous_axis: string;
  source_evidence: Evidence;
  requires_review: boolean;
  review_reasons: string[];
};
export type Extraction = {
  schema_version: string;
  document_id: string;
  patient_id: string | null;
  exam_date: string | null;
  new_lesions: boolean | null;
  source_evidence: Evidence;
  validation_status: "pending";
  lesions: Lesion[];
};
export type Issue = {
  code: string;
  severity: string;
  message: string;
  path: string;
};
export type Result = {
  extraction: Extraction;
  document_context: {
    patient_id_match: boolean | null;
    exam_date_match: boolean | null;
  };
  validation: {
    status: string;
    issues: Issue[];
    document_sha256: string;
    normalized_text_sha256: string;
    extraction_sha256: string;
  };
  knowledge_citations?: { title: string; url: string; chunk_id: string }[];
};
export type History = {
  history: Revision[];
  review: (Revision & { reason: string; result: Result }) | null;
};
export type Observation = {
  lesion: Lesion;
  status: string;
  track_id: string | null;
  candidate_track_ids: string[];
  method: string;
};
export type Timepoint = {
  document_id: string;
  exam_date: string;
  observations: Observation[];
  new_lesions: boolean | null;
  not_observed_track_ids: string[];
  unresolved_track_ids: string[];
};
export type Timeline = {
  patient_id: string;
  timeline: Timepoint[];
  tracks: { track_id: string }[];
};
type Finding = {
  code: string;
  message: string;
  examination_id: string | null;
  lesion_id: string | null;
};
export type Assessment = {
  category: "CR" | "PR" | "SD" | "PD" | "NE";
  rule: string;
  review_status: "pending";
  baseline_sum_mm: string | null;
  current_sum_mm: string | null;
  nadir_sum_mm: string | null;
  baseline_change_pct: string | null;
  nadir_change_pct: string | null;
  nadir_change_mm: string | null;
  nadir_examination_id: string | null;
  new_lesions: boolean | null;
  warnings: Finding[];
  blocking_reasons: Finding[];
  comparison_sums: { examination_id: string; sum_mm: string | null }[];
};
export type Links = Record<string, (string | null)[]>;

export const organLabels: Record<string, string> = {
  lung: "Poumon",
  breast: "Sein",
  liver: "Foie",
  colon: "Côlon",
  rectum: "Rectum",
  lymph_node: "Ganglion",
  other: "Autre",
  unknown: "Inconnu",
};
export function lesionLabel(lesion: Lesion) {
  return [
    organLabels[lesion.organ] ?? lesion.organ,
    lesion.location,
    lesion.reported_lesion_id ?? lesion.lesion_id,
  ]
    .filter(Boolean)
    .join(" · ");
}

export function displayNumber(value: number | string | null, unit = "mm") {
  if (value === null || value === "" || !Number.isFinite(Number(value)))
    return "—";
  return (
    new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 4 }).format(
      Number(value),
    ) +
    " " +
    unit
  );
}

// The extraction schema indexes Unicode code points. The DOM uses UTF-16.
export function highlight(source: DocumentText, span: Span) {
  const page = source.pages.find((item) => item.page === span.page);
  if (
    !page ||
    !Number.isInteger(span.start) ||
    !Number.isInteger(span.end) ||
    span.start < 0 ||
    span.end <= span.start
  )
    return null;
  const chars = Array.from(page.text);
  if (
    span.end > chars.length ||
    chars.slice(span.start, span.end).join("") !== span.text
  )
    return null;
  return {
    before: chars.slice(0, span.start).join(""),
    quote: span.text,
    after: chars.slice(span.end).join(""),
  };
}

export function sourceSelection(
  page: DocumentText["pages"][number],
  start: number,
  end: number,
): Span | null {
  const text = page.text.slice(start, end);
  if (start < 0 || end > page.text.length || !text.trim()) return null;
  return {
    page: page.page,
    start: Array.from(page.text.slice(0, start)).length,
    end: Array.from(page.text.slice(0, end)).length,
    text,
  };
}

export function targetLinks(
  timeline: Timeline,
  baseline: Observation,
): (string | null)[] {
  return timeline.timeline.map((visit, index) => {
    if (index === 0) return baseline.lesion.lesion_id;
    const match = visit.observations.find(
      (item) =>
        item.track_id !== null &&
        item.track_id === baseline.track_id &&
        item.status === "matched" &&
        item.lesion.organ === baseline.lesion.organ,
    );
    return match?.lesion.lesion_id ?? null;
  });
}

export function hasDuplicateLinks(links: Links) {
  const rows = Object.values(links);
  return rows.some((row) =>
    row.some(
      (id, index) =>
        id !== null && rows.filter((item) => item[index] === id).length > 1,
    ),
  );
}

export function chartSegments(points: (number | null)[]) {
  const segments: { index: number; value: number }[][] = [];
  let line: { index: number; value: number }[] = [];
  points.forEach((value, index) => {
    if (value === null || !Number.isFinite(value)) {
      line = [];
      return;
    }
    if (!line.length) segments.push(line);
    line.push({ index, value });
  });
  return segments;
}
