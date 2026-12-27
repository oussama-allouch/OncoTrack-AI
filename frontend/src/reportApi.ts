import { authorizedJson, isId, isRecord, PAGE_SIZE } from "./api";
import type { Links } from "./analysis";

export type ReportStatus = "pending" | "approved" | "rejected";
export type ReportSummary = {
  id: number;
  created_at: string;
  exam_date: string;
  examination_code: string;
  review_status: ReportStatus;
};
export type ReportSource = {
  reference: string;
  document_id: number;
  examination_id: number;
  filename: string;
  exam_date: string;
  run_id: number;
  review_id: number;
};
export type Report = ReportSummary & {
  patient_id: number;
  content: string;
  review_reason: string | null;
  reviewed_at: string | null;
  reviewed_by_id: number | null;
  sources: ReportSource[];
};
export type ReportSelection =
  | { review_id: number }
  | { review_ids: number[]; targets: Links; confirmed: true };

function summary(value: unknown): ReportSummary {
  if (
    !isRecord(value) ||
    !isId(value.id) ||
    typeof value.created_at !== "string" ||
    typeof value.exam_date !== "string" ||
    typeof value.examination_code !== "string" ||
    (value.review_status !== "pending" &&
      value.review_status !== "approved" &&
      value.review_status !== "rejected")
  )
    throw new Error("Invalid report summary");
  return value as ReportSummary;
}

function report(value: unknown): Report {
  summary(value);
  if (
    !isRecord(value) ||
    !isId(value.patient_id) ||
    typeof value.content !== "string" ||
    !Array.isArray(value.sources) ||
    !value.sources.every(
      (source: unknown) =>
        isRecord(source) &&
        isId(source.document_id) &&
        isId(source.examination_id) &&
        isId(source.run_id) &&
        isId(source.review_id) &&
        typeof source.reference === "string" &&
        typeof source.filename === "string" &&
        typeof source.exam_date === "string",
    )
  )
    throw new Error("Invalid report detail");
  return value as Report;
}

export function listReports(
  token: string,
  patientId: number,
  offset: number,
  signal: AbortSignal,
) {
  return authorizedJson(
    `/patients/${patientId}/reports?offset=${offset}&limit=${PAGE_SIZE + 1}`,
    token,
    (value) => {
      if (!Array.isArray(value)) throw new Error("Invalid report list");
      return value.map(summary);
    },
    signal,
  );
}

export function getReport(token: string, id: number, signal: AbortSignal) {
  return authorizedJson(`/reports/${id}`, token, report, signal);
}

export function generateReport(
  token: string,
  patientId: number,
  selection: ReportSelection,
  signal: AbortSignal,
) {
  return authorizedJson(
    `/patients/${patientId}/reports`,
    token,
    report,
    signal,
    "POST",
    selection,
    30_000,
  );
}

export function decideReport(
  token: string,
  id: number,
  status: "approved" | "rejected",
  reason: string,
  signal: AbortSignal,
) {
  return authorizedJson(
    `/reports/${id}/decision`,
    token,
    report,
    signal,
    "POST",
    { status, reason },
  );
}
