export type Statistics = {
  patients: number;
  examinations: number;
  documents: number;
  extractions: number;
};

export type User = {
  id: number;
  username: string;
  role: "admin" | "reviewer";
};

export type Session = {
  token: string;
  user: User;
  expiresAt: number;
};

export class ApiError extends Error {
  status: number;

  constructor(status: number) {
    super(`HTTP ${status}`);
    this.status = status;
  }
}

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isCount(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

function requestSignal(signal?: AbortSignal, timeoutMs = 7000) {
  const timeout = AbortSignal.timeout(timeoutMs);
  return signal ? AbortSignal.any([signal, timeout]) : timeout;
}

async function request(
  path: string,
  options: RequestInit = {},
  timeoutMs = 7000,
) {
  const response = await fetch(`/api/v1${path}`, {
    ...options,
    cache: "no-store",
    signal: requestSignal(options.signal ?? undefined, timeoutMs),
  });
  if (!response.ok) throw new ApiError(response.status);
  return response;
}

export async function fetchStatistics(
  token: string,
  signal: AbortSignal,
): Promise<Statistics> {
  const response = await request("/stats", {
    headers: { Authorization: `Bearer ${token}` },
    signal,
  });
  const data: unknown = await response.json();
  if (
    !isRecord(data) ||
    !isCount(data.patients) ||
    !isCount(data.examinations) ||
    !isCount(data.documents) ||
    !isCount(data.extractions)
  ) {
    throw new Error("Invalid statistics response");
  }
  return {
    patients: data.patients,
    examinations: data.examinations,
    documents: data.documents,
    extractions: data.extractions,
  };
}

export async function login(
  username: string,
  password: string,
): Promise<Session> {
  const response = await request("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data: unknown = await response.json();
  if (
    !isRecord(data) ||
    typeof data.access_token !== "string" ||
    !/^[A-Za-z0-9_-]{43}$/.test(data.access_token) ||
    data.token_type !== "bearer" ||
    !isCount(data.expires_in) ||
    data.expires_in === 0 ||
    data.expires_in > Math.floor(2_147_483_647 / 1000) ||
    !isRecord(data.user) ||
    !isCount(data.user.id) ||
    typeof data.user.username !== "string" ||
    (data.user.role !== "admin" && data.user.role !== "reviewer")
  ) {
    throw new Error("Invalid login response");
  }
  return {
    token: data.access_token,
    user: {
      id: data.user.id,
      username: data.user.username,
      role: data.user.role,
    },
    expiresAt: Date.now() + data.expires_in * 1000,
  };
}

export async function logout(token: string) {
  try {
    await request("/auth/logout", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    });
  } catch (error) {
    // An expired or revoked token already has no active session.
    if (!(error instanceof ApiError && error.status === 401)) throw error;
  }
}

export type ServiceState = "checking" | "ready" | "unavailable" | "unknown";
export type Health = { api: ServiceState; database: ServiceState };

export async function checkHealth(signal: AbortSignal): Promise<Health> {
  const options = { cache: "no-store" as const, signal: requestSignal(signal) };
  const [api, database] = await Promise.allSettled([
    fetch("/api/v1/health", options).then(async (response) => {
      const data: unknown = await response.json();
      return response.ok && isRecord(data) && data.status === "ok";
    }),
    fetch("/api/v1/health/ready", options).then(async (response) => {
      const data: unknown = await response.json();
      if (isRecord(data)) {
        if (response.ok && data.status === "ready" && data.database === "ok")
          return "ready" as const;
        if (
          response.status === 503 &&
          data.status === "unavailable" &&
          data.database === "unavailable"
        )
          return "unavailable" as const;
      }
      return "unknown" as const;
    }),
  ]);
  return {
    api: api.status === "fulfilled" && api.value ? "ready" : "unavailable",
    database: database.status === "fulfilled" ? database.value : "unknown",
  };
}

export type Patient = {
  id: number;
  code: string;
  cancer_context: string | null;
  is_synthetic: boolean;
  created_at: string;
};

export type Examination = {
  id: number;
  code: string;
  patient_id: number;
  exam_date: string;
  modality: string;
  slice_thickness_mm: string | null;
  is_baseline: boolean;
  created_at: string;
};

export type DocumentRecord = {
  id: number;
  code: string;
  examination_id: number;
  filename: string;
  format: "txt" | "digital_pdf" | "scanned_pdf";
  size_bytes: number;
  sha256: string;
  processing_status: "pending" | "processed" | "failed";
  created_at: string;
};

export type ProcessedPage = {
  page: number | null;
  source: "txt" | "pdf_text" | "ocr" | "empty";
  text: string;
};

export type DocumentText = {
  format: "txt" | "pdf";
  sha256: string;
  pages: ProcessedPage[];
};

export type ExamInput = Omit<Examination, "id" | "patient_id" | "created_at">;
export const PAGE_SIZE = 12;
export const MAX_UPLOAD_BYTES = 20 * 1024 * 1024;
// The server permits 100 PDF pages, with up to 30 seconds of OCR per page.
const PROCESSING_TIMEOUT = 65 * 60 * 1000;

export function isId(value: unknown): value is number {
  return isCount(value) && value >= 1 && value <= 2_147_483_647;
}

function isNullableString(value: unknown): value is string | null {
  return typeof value === "string" || value === null;
}

function parsePatient(data: unknown): Patient {
  if (
    !isRecord(data) ||
    !isId(data.id) ||
    typeof data.code !== "string" ||
    !isNullableString(data.cancer_context) ||
    typeof data.is_synthetic !== "boolean" ||
    typeof data.created_at !== "string"
  ) {
    throw new Error("Invalid patient response");
  }
  return {
    id: data.id,
    code: data.code,
    cancer_context: data.cancer_context,
    is_synthetic: data.is_synthetic,
    created_at: data.created_at,
  };
}

export function parseExamination(data: unknown): Examination {
  if (
    !isRecord(data) ||
    !isId(data.id) ||
    !isId(data.patient_id) ||
    typeof data.code !== "string" ||
    typeof data.exam_date !== "string" ||
    !/^\d{4}-\d{2}-\d{2}$/.test(data.exam_date) ||
    typeof data.modality !== "string" ||
    !isNullableString(data.slice_thickness_mm) ||
    typeof data.is_baseline !== "boolean" ||
    typeof data.created_at !== "string"
  ) {
    throw new Error("Invalid examination response");
  }
  return {
    id: data.id,
    code: data.code,
    patient_id: data.patient_id,
    exam_date: data.exam_date,
    modality: data.modality,
    slice_thickness_mm: data.slice_thickness_mm,
    is_baseline: data.is_baseline,
    created_at: data.created_at,
  };
}

export function parseDocument(data: unknown): DocumentRecord {
  if (
    !isRecord(data) ||
    !isId(data.id) ||
    !isId(data.examination_id) ||
    typeof data.code !== "string" ||
    typeof data.filename !== "string" ||
    !isCount(data.size_bytes) ||
    data.size_bytes === 0 ||
    typeof data.sha256 !== "string" ||
    !/^[a-f0-9]{64}$/.test(data.sha256) ||
    typeof data.created_at !== "string" ||
    (data.format !== "txt" &&
      data.format !== "digital_pdf" &&
      data.format !== "scanned_pdf") ||
    (data.processing_status !== "pending" &&
      data.processing_status !== "processed" &&
      data.processing_status !== "failed")
  ) {
    throw new Error("Invalid document response");
  }
  return {
    id: data.id,
    code: data.code,
    examination_id: data.examination_id,
    filename: data.filename,
    format: data.format,
    size_bytes: data.size_bytes,
    sha256: data.sha256,
    processing_status: data.processing_status,
    created_at: data.created_at,
  };
}

function parseDocumentText(data: unknown): DocumentText {
  if (
    !isRecord(data) ||
    (data.format !== "txt" && data.format !== "pdf") ||
    typeof data.sha256 !== "string" ||
    !/^[a-f0-9]{64}$/.test(data.sha256) ||
    !Array.isArray(data.pages) ||
    data.pages.length === 0 ||
    data.pages.length > 100 ||
    (data.format === "txt" && data.pages.length !== 1)
  )
    throw new Error("Invalid document text response");
  const format = data.format;
  const pages = data.pages.map(
    (page: unknown, index: number): ProcessedPage => {
      if (
        !isRecord(page) ||
        page.page !== (format === "pdf" ? index + 1 : null) ||
        typeof page.text !== "string" ||
        (page.source !== "txt" &&
          page.source !== "pdf_text" &&
          page.source !== "ocr" &&
          page.source !== "empty") ||
        (format === "txt") !== (page.source === "txt")
      )
        throw new Error("Invalid document page");
      return {
        page: page.page as number | null,
        source: page.source,
        text: page.text,
      };
    },
  );
  return { format, sha256: data.sha256, pages };
}

type Parser<T> = (data: unknown) => T;
function parseList<T>(parse: Parser<T>): Parser<T[]> {
  return (data) => {
    if (!Array.isArray(data)) throw new Error("Invalid list response");
    return data.map(parse);
  };
}

export async function authorizedJson<T>(
  path: string,
  token: string,
  parse: Parser<T>,
  signal: AbortSignal,
  method = "GET",
  body?: unknown,
  timeout?: number,
): Promise<T> {
  const headers: Record<string, string> = { Authorization: `Bearer ${token}` };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const response = await request(
    path,
    {
      method,
      headers,
      signal,
      body: body === undefined ? undefined : JSON.stringify(body),
    },
    timeout,
  );
  return parse(await response.json());
}

function pagination(offset: number, search?: string) {
  const params = new URLSearchParams({
    offset: String(offset),
    limit: String(PAGE_SIZE + 1),
  });
  if (search) params.set("q", search);
  return params.toString();
}

export function listPatients(
  token: string,
  offset: number,
  search: string,
  signal: AbortSignal,
) {
  return authorizedJson(
    `/patients?${pagination(offset, search)}`,
    token,
    parseList(parsePatient),
    signal,
  );
}

export function getPatient(token: string, id: number, signal: AbortSignal) {
  return authorizedJson(`/patients/${id}`, token, parsePatient, signal);
}

export function createPatient(
  token: string,
  code: string,
  context: string | null,
  signal: AbortSignal,
) {
  return authorizedJson("/patients", token, parsePatient, signal, "POST", {
    code,
    cancer_context: context,
  });
}

export function updatePatient(
  token: string,
  id: number,
  context: string | null,
  signal: AbortSignal,
) {
  return authorizedJson(
    `/patients/${id}`,
    token,
    parsePatient,
    signal,
    "PATCH",
    { cancer_context: context },
  );
}

export function listExaminations(
  token: string,
  patientId: number,
  offset: number,
  signal: AbortSignal,
) {
  return authorizedJson(
    `/patients/${patientId}/examinations?${pagination(offset)}`,
    token,
    parseList(parseExamination),
    signal,
  );
}

export function createExamination(
  token: string,
  patientId: number,
  input: ExamInput,
  signal: AbortSignal,
) {
  return authorizedJson(
    `/patients/${patientId}/examinations`,
    token,
    parseExamination,
    signal,
    "POST",
    input,
  );
}

export function getExamination(token: string, id: number, signal: AbortSignal) {
  return authorizedJson(`/examinations/${id}`, token, parseExamination, signal);
}

export function listDocuments(
  token: string,
  examinationId: number,
  offset: number,
  signal: AbortSignal,
) {
  return authorizedJson(
    `/examinations/${examinationId}/documents?${pagination(offset)}`,
    token,
    parseList(parseDocument),
    signal,
  );
}

export function getDocument(token: string, id: number, signal: AbortSignal) {
  return authorizedJson(`/documents/${id}`, token, parseDocument, signal);
}

export function getDocumentText(
  token: string,
  id: number,
  signal: AbortSignal,
) {
  return authorizedJson(
    `/documents/${id}/text`,
    token,
    parseDocumentText,
    signal,
  );
}

export function processDocument(
  token: string,
  id: number,
  signal: AbortSignal,
) {
  return authorizedJson(
    `/documents/${id}/process`,
    token,
    parseDocumentText,
    signal,
    "POST",
    undefined,
    PROCESSING_TIMEOUT,
  );
}

export async function getPdfPreview(
  token: string,
  id: number,
  page: number,
  signal: AbortSignal,
) {
  const response = await request(`/documents/${id}/preview/${page}`, {
    headers: { Authorization: `Bearer ${token}` },
    signal,
  });
  if (response.headers.get("content-type")?.split(";")[0] !== "image/png")
    throw new Error("Invalid PDF preview response");
  return response.blob();
}

export async function downloadDocument(
  token: string,
  id: number,
  signal: AbortSignal,
) {
  const response = await request(`/documents/${id}/content`, {
    headers: { Authorization: `Bearer ${token}` },
    signal,
  });
  return response.blob();
}

export async function downloadReportPdf(
  token: string,
  id: number,
  signal: AbortSignal,
) {
  const response = await request(
    `/reports/${id}/pdf`,
    {
      headers: { Authorization: `Bearer ${token}` },
      signal,
    },
    30_000,
  );
  if (response.headers.get("Content-Type") !== "application/pdf")
    throw new Error("Invalid report PDF");
  return response.blob();
}

export function validateUpload(
  file: Pick<File, "name" | "size">,
): string | null {
  if (!/^[A-Za-z0-9][A-Za-z0-9_. -]{0,254}$/.test(file.name))
    return "Le nom du fichier doit utiliser des lettres ASCII, chiffres, espaces, points, tirets ou soulignements.";
  if (!/\.(pdf|txt)$/i.test(file.name))
    return "Choisissez un fichier PDF ou TXT.";
  if (file.size === 0) return "Le fichier est vide.";
  if (file.size > MAX_UPLOAD_BYTES) return "La taille maximale est de 20 Mio.";
  return null;
}

export type UploadProgress =
  { stage: "transfer"; percent: number | null } | { stage: "processing" };

export function uploadDocument(
  token: string,
  examinationId: number,
  file: File,
  signal: AbortSignal,
  onProgress: (progress: UploadProgress) => void,
): Promise<DocumentRecord> {
  const problem = validateUpload(file);
  if (problem) return Promise.reject(new Error(problem));
  if (signal.aborted)
    return Promise.reject(new DOMException("Aborted", "AbortError"));
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const abort = () => xhr.abort();
    const cleanup = () => signal.removeEventListener("abort", abort);
    xhr.open("POST", `/api/v1/examinations/${examinationId}/documents`);
    xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    xhr.setRequestHeader("X-Filename", file.name);
    xhr.setRequestHeader(
      "Content-Type",
      /\.pdf$/i.test(file.name) ? "application/pdf" : "text/plain",
    );
    xhr.timeout = PROCESSING_TIMEOUT;
    xhr.responseType = "json";
    xhr.upload.onprogress = (event) => {
      if (!signal.aborted)
        onProgress({
          stage: "transfer",
          percent:
            event.lengthComputable && event.total > 0
              ? Math.min(100, Math.round((event.loaded / event.total) * 100))
              : null,
        });
    };
    xhr.upload.onload = () => {
      if (!signal.aborted) onProgress({ stage: "processing" });
    };
    xhr.onload = () => {
      cleanup();
      if (xhr.status < 200 || xhr.status >= 300) {
        reject(new ApiError(xhr.status));
        return;
      }
      try {
        resolve(parseDocument(xhr.response));
      } catch (error) {
        reject(error);
      }
    };
    xhr.onerror = xhr.ontimeout = () => {
      cleanup();
      reject(new Error("Document transfer interrupted"));
    };
    xhr.onabort = () => {
      cleanup();
      reject(new DOMException("Aborted", "AbortError"));
    };
    signal.addEventListener("abort", abort, { once: true });
    onProgress({ stage: "transfer", percent: 0 });
    try {
      xhr.send(file);
    } catch (error) {
      cleanup();
      reject(error);
    }
  });
}
