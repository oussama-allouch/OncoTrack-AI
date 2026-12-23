import assert from "node:assert/strict";
import { test } from "node:test";
import {
  ApiError,
  createExamination,
  createPatient,
  getDocumentText,
  getPdfPreview,
  listPatients,
  MAX_UPLOAD_BYTES,
  PAGE_SIZE,
  updatePatient,
  uploadDocument,
  validateUpload,
} from "../src/api.ts";
import { documentPath, parseRoute } from "../src/navigation.ts";

const token = "a".repeat(43);
const signal = new globalThis.AbortController().signal;
const sha = "a".repeat(64);
const patient = {
  id: 1,
  code: "P001",
  cancer_context: null,
  is_synthetic: true,
  created_at: "2026-01-01T00:00:00Z",
};
const document = {
  id: 3,
  code: "D1",
  examination_id: 2,
  filename: "report.pdf",
  format: "digital_pdf",
  size_bytes: 10,
  sha256: sha,
  processing_status: "processed",
  created_at: "2026-01-01T00:00:00Z",
};
function json(data, status = 200) {
  return new globalThis.Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

test("record routes retain hierarchical IDs and reject invalid IDs", () => {
  assert.deepEqual(parseRoute(documentPath(1, 2, 3)), {
    page: "documents",
    patientId: 1,
    examinationId: 2,
    documentId: 3,
  });
  assert.deepEqual(parseRoute("#patients/0"), { page: "patients" });
  assert.deepEqual(parseRoute("#documents/1/2/9999999999999"), {
    page: "documents",
  });
  assert.deepEqual(parseRoute("#examinations/1/2"), { page: "examinations" });
  assert.deepEqual(parseRoute("#services"), { page: "services" });
});

test("patient pagination and search are encoded and authenticated", async (t) => {
  const fetch = t.mock.method(globalThis, "fetch", async () => json([patient]));
  assert.deepEqual(await listPatients(token, 12, "P001 %", signal), [patient]);
  const [path, options] = fetch.mock.calls[0].arguments;
  assert.equal(
    path,
    `/api/v1/patients?offset=12&limit=${PAGE_SIZE + 1}&q=P001+%25`,
  );
  assert.equal(options.headers.Authorization, `Bearer ${token}`);
  fetch.mock.mockImplementation(async () => json([{ ...patient, id: "1" }]));
  await assert.rejects(
    listPatients(token, 0, "", signal),
    /Invalid patient response/,
  );
});

test("patient writes use explicit nullable context and respect HTTP errors", async (t) => {
  const fetch = t.mock.method(globalThis, "fetch", async () =>
    json(patient, 201),
  );
  await createPatient(token, "P001", null, signal);
  assert.deepEqual(JSON.parse(fetch.mock.calls[0].arguments[1].body), {
    code: "P001",
    cancer_context: null,
  });
  fetch.mock.mockImplementation(async () =>
    json({ ...patient, cancer_context: "lung" }),
  );
  assert.equal(
    (await updatePatient(token, 1, "lung", signal)).cancer_context,
    "lung",
  );
  assert.equal(fetch.mock.calls[1].arguments[1].method, "PATCH");
  fetch.mock.mockImplementation(async () => json({}, 403));
  await assert.rejects(
    updatePatient(token, 1, null, signal),
    (error) => error instanceof ApiError && error.status === 403,
  );
});

test("examination submission retains ISO date and unknown slice thickness", async (t) => {
  const body = {
    code: "E001",
    exam_date: "2026-01-01",
    modality: "CT",
    slice_thickness_mm: null,
    is_baseline: false,
  };
  const fetch = t.mock.method(globalThis, "fetch", async () =>
    json(
      { ...body, id: 2, patient_id: 1, created_at: patient.created_at },
      201,
    ),
  );
  assert.equal(
    (await createExamination(token, 1, body, signal)).slice_thickness_mm,
    null,
  );
  assert.deepEqual(JSON.parse(fetch.mock.calls[0].arguments[1].body), body);
});

test("upload validation follows the backend file and size limits", () => {
  assert.equal(
    validateUpload({ name: "report.PDF", size: MAX_UPLOAD_BYTES }),
    null,
  );
  assert.equal(validateUpload({ name: "report.txt", size: 1 }), null);
  for (const value of [
    { name: "../report.pdf", size: 1 },
    { name: "report.exe", size: 1 },
    { name: "report.pdf", size: 0 },
    { name: "report.pdf", size: MAX_UPLOAD_BYTES + 1 },
  ])
    assert.ok(validateUpload(value));
});

test("document text and PNG previews preserve actual page coordinates", async (t) => {
  const fetch = t.mock.method(globalThis, "fetch", async () =>
    json({
      format: "pdf",
      sha256: sha,
      pages: [{ page: 1, source: "ocr", text: "Fictional report." }],
    }),
  );
  assert.equal(
    (await getDocumentText(token, 3, signal)).pages[0].source,
    "ocr",
  );
  fetch.mock.mockImplementation(async () =>
    json({
      format: "pdf",
      sha256: sha,
      pages: [{ page: 2, source: "ocr", text: "Invalid page." }],
    }),
  );
  await assert.rejects(
    getDocumentText(token, 3, signal),
    /Invalid document page/,
  );
  fetch.mock.mockImplementation(
    async () =>
      new globalThis.Response(new Uint8Array([1, 2, 3]), {
        headers: { "Content-Type": "image/png" },
      }),
  );
  assert.equal((await getPdfPreview(token, 3, 1, signal)).type, "image/png");
  assert.equal(
    fetch.mock.calls[2].arguments[0],
    "/api/v1/documents/3/preview/1",
  );
  fetch.mock.mockImplementation(
    async () =>
      new globalThis.Response("unexpected", {
        headers: { "Content-Type": "text/html" },
      }),
  );
  await assert.rejects(
    getPdfPreview(token, 3, 1, signal),
    /Invalid PDF preview response/,
  );
});

test("binary upload sends the source bytes and reports transfer then processing", async (t) => {
  const sent = { headers: {} };
  class FakeXHR {
    upload = {};
    open(method, path) {
      sent.method = method;
      sent.path = path;
    }
    setRequestHeader(name, value) {
      sent.headers[name] = value;
    }
    send(file) {
      sent.file = file;
      this.upload.onprogress({ lengthComputable: true, loaded: 5, total: 10 });
      this.upload.onload();
      this.response = document;
      this.status = 201;
      this.onload();
    }
    abort() {
      this.onabort();
    }
  }
  const original = globalThis.XMLHttpRequest;
  globalThis.XMLHttpRequest = FakeXHR;
  t.after(() => {
    if (original === undefined) delete globalThis.XMLHttpRequest;
    else globalThis.XMLHttpRequest = original;
  });
  const file = new globalThis.File(["0123456789"], "report.pdf");
  const progress = [];
  assert.deepEqual(
    await uploadDocument(token, 2, file, signal, (value) =>
      progress.push(value),
    ),
    document,
  );
  assert.equal(sent.path, "/api/v1/examinations/2/documents");
  assert.equal(sent.method, "POST");
  assert.equal(sent.headers["X-Filename"], "report.pdf");
  assert.equal(sent.headers["Content-Type"], "application/pdf");
  assert.equal(sent.headers.Authorization, `Bearer ${token}`);
  assert.equal(sent.file, file);
  assert.deepEqual(progress, [
    { stage: "transfer", percent: 0 },
    { stage: "transfer", percent: 50 },
    { stage: "processing" },
  ]);
});

test("aborting an upload stops the browser request", async (t) => {
  let aborted = false;
  class WaitingXHR {
    upload = {};
    open() {}
    setRequestHeader() {}
    send() {}
    abort() {
      aborted = true;
      this.onabort();
    }
  }
  const original = globalThis.XMLHttpRequest;
  globalThis.XMLHttpRequest = WaitingXHR;
  t.after(() => {
    if (original === undefined) delete globalThis.XMLHttpRequest;
    else globalThis.XMLHttpRequest = original;
  });
  const controller = new globalThis.AbortController();
  const result = uploadDocument(
    token,
    2,
    new globalThis.File(["report"], "report.txt"),
    controller.signal,
    () => {},
  );
  controller.abort();
  await assert.rejects(result, (error) => error.name === "AbortError");
  assert.equal(aborted, true);
});
