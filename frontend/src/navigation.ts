export type Page =
  | "dashboard"
  | "patients"
  | "examinations"
  | "documents"
  | "analysis"
  | "recist"
  | "reports"
  | "benchmark"
  | "services"
  | "account";

export type Route = {
  page: Page;
  patientId?: number;
  examinationId?: number;
  documentId?: number;
  reportId?: number;
};

function parseId(value: string): number | undefined {
  if (!/^[1-9]\d*$/.test(value)) return undefined;
  const id = Number(value);
  return Number.isSafeInteger(id) && id <= 2_147_483_647 ? id : undefined;
}

export function parseRoute(hash: string): Route {
  const [page, ...parts] = hash.replace(/^#/, "").split("/");
  if (page === "benchmark" || page === "services" || page === "account")
    return { page };
  if (
    page !== "patients" &&
    page !== "examinations" &&
    page !== "documents" &&
    page !== "analysis" &&
    page !== "recist" &&
    page !== "reports"
  )
    return { page: "dashboard" };
  const ids = parts.map(parseId);
  if (page === "reports") {
    if (ids.length > 2 || ids.some((id) => id === undefined)) return { page };
    return { page, patientId: ids[0], reportId: ids[1] };
  }
  if (
    ids.some((id) => id === undefined) ||
    ids.length > (page === "documents" || page === "analysis" ? 3 : 1)
  )
    return { page };
  return { page, patientId: ids[0], examinationId: ids[1], documentId: ids[2] };
}

export function documentPath(
  patientId: number,
  examinationId?: number,
  documentId?: number,
) {
  return `#documents/${patientId}${examinationId === undefined ? "" : `/${examinationId}`}${documentId === undefined ? "" : `/${documentId}`}`;
}
