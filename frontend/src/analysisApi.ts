import {
  authorizedJson,
  isId,
  isRecord,
  parseDocument,
  parseExamination,
} from "./api";
import {
  methods,
  decisions,
  type Method,
  type Decision,
  type Run,
  type Revision,
  type Result,
  type History,
  type Workspace,
  type Extraction,
  type Timeline,
  type Assessment,
  type Links,
} from "./analysis";

function check(condition: unknown): asserts condition {
  if (!condition) throw new Error("Invalid analysis response");
}

function revision(value: unknown): Revision {
  check(
    isRecord(value) &&
      isId(value.id) &&
      isId(value.run_id) &&
      isId(value.reviewer_id) &&
      typeof value.created_at === "string" &&
      typeof value.status === "string" &&
      Object.hasOwn(decisions, value.status),
  );
  return value as Revision;
}
function readRun(value: unknown): Run {
  check(
    isRecord(value) &&
      isId(value.id) &&
      isId(value.document_id) &&
      typeof value.method === "string" &&
      Object.hasOwn(methods, value.method) &&
      typeof value.status === "string" &&
      typeof value.created_at === "string",
  );
  if (value.review != null) check(revision(value.review).run_id === value.id);
  return value as Run;
}
function readResult(value: unknown): Result {
  check(
    isRecord(value) &&
      isRecord(value.extraction) &&
      Array.isArray(value.extraction.lesions) &&
      isRecord(value.validation) &&
      Array.isArray(value.validation.issues) &&
      isRecord(value.document_context),
  );
  for (const lesion of value.extraction.lesions)
    check(
      isRecord(lesion) &&
        typeof lesion.lesion_id === "string" &&
        isRecord(lesion.source_evidence),
    );
  return value as Result;
}
export function workspace(
  token: string,
  patientId: number,
  signal: AbortSignal,
) {
  return authorizedJson(
    `/patients/${patientId}/analysis`,
    token,
    (data): Workspace => {
      check(
        isRecord(data) &&
          data.patient_id === patientId &&
          typeof data.code === "string" &&
          Array.isArray(data.examinations),
      );
      const examinations = data.examinations.map((item: unknown) => {
        const exam = parseExamination(item);
        check(
          exam.patient_id === patientId &&
            isRecord(item) &&
            Array.isArray(item.documents),
        );
        const documents = item.documents.map((file: unknown) => {
          const doc = parseDocument(file);
          check(
            doc.examination_id === exam.id &&
              isRecord(file) &&
              Array.isArray(file.runs),
          );
          const runs = file.runs.map(readRun);
          check(runs.every((run) => run.document_id === doc.id));
          return { ...doc, runs };
        });
        return { ...exam, documents };
      });
      return { patient_id: patientId, code: data.code, examinations };
    },
    signal,
  );
}
export function extract(
  token: string,
  id: number,
  method: Method,
  signal: AbortSignal,
) {
  return authorizedJson(
    `/documents/${id}/extractions`,
    token,
    (value) => {
      const run = readRun(value);
      check(run.document_id === id && run.method === method);
      return run;
    },
    signal,
    "POST",
    { method },
    600000,
  );
}
export function originalResult(token: string, run: Run, signal: AbortSignal) {
  return authorizedJson(
    `/extractions/${run.id}`,
    token,
    (value) => {
      check(
        readRun(value).document_id === run.document_id &&
          isRecord(value) &&
          value.id === run.id,
      );
      return readResult(value.result);
    },
    signal,
  );
}
export function historyFor(
  token: string,
  id: number,
  signal: AbortSignal,
  version?: number,
) {
  return authorizedJson(
    `/extractions/${id}/reviews${version ? `?revision=${version}` : ""}`,
    token,
    (value): History => {
      check(isRecord(value) && Array.isArray(value.history));
      const history = value.history.map(revision);
      check(history.every((row) => row.run_id === id));
      if (value.review === null) {
        check(history.length === 0 && version === undefined);
        return { history, review: null };
      }
      check(isRecord(value.review) && typeof value.review.reason === "string");
      const current = revision(value.review);
      check(
        current.run_id === id && current.id === (version ?? history[0]?.id),
      );
      return {
        history,
        review: {
          ...current,
          reason: value.review.reason,
          result: readResult(value.review.result),
        },
      };
    },
    signal,
  );
}
export function submitReview(
  token: string,
  id: number,
  previous: number | null,
  extraction: Extraction,
  status: Decision,
  reason: string,
  signal: AbortSignal,
) {
  return authorizedJson(
    `/extractions/${id}/reviews`,
    token,
    (value) => {
      const saved = revision(value);
      check(saved.run_id === id && saved.status === status);
      return saved;
    },
    signal,
    "POST",
    { previous_id: previous, extraction, status, reason },
  );
}
export function reviewedTimeline(
  token: string,
  patientId: number,
  ids: number[],
  signal: AbortSignal,
) {
  return authorizedJson(
    `/patients/${patientId}/reviewed-timeline`,
    token,
    (value): Timeline => {
      check(
        isRecord(value) &&
          Array.isArray(value.timeline) &&
          value.timeline.length === ids.length &&
          Array.isArray(value.tracks),
      );
      check(
        value.timeline.every(
          (visit: unknown) =>
            isRecord(visit) &&
            Array.isArray(visit.observations) &&
            typeof visit.exam_date === "string",
        ),
      );
      return value as Timeline;
    },
    signal,
    "POST",
    { review_ids: ids },
    30000,
  );
}
export function evaluateTargets(
  token: string,
  patientId: number,
  ids: number[],
  targets: Links,
  confirmed: boolean,
  signal: AbortSignal,
) {
  if (!confirmed || !Object.keys(targets).length)
    throw new Error("Explicit target confirmation required");
  return authorizedJson(
    `/patients/${patientId}/analysis/recist`,
    token,
    (value): Assessment => {
      check(
        isRecord(value) &&
          typeof value.category === "string" &&
          ["CR", "PR", "SD", "PD", "NE"].includes(value.category) &&
          value.review_status === "pending" &&
          Array.isArray(value.comparison_sums) &&
          Array.isArray(value.warnings) &&
          Array.isArray(value.blocking_reasons),
      );
      return value as Assessment;
    },
    signal,
    "POST",
    { review_ids: ids, targets, confirmed },
    30000,
  );
}
