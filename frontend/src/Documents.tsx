import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  ApiError,
  downloadDocument,
  getDocument,
  getDocumentText,
  getExamination,
  getPatient,
  getPdfPreview,
  listDocuments,
  PAGE_SIZE,
  processDocument,
  uploadDocument,
  validateUpload,
  type DocumentRecord,
  type DocumentText,
  type Examination,
  type Patient,
  type UploadProgress,
} from "./api";
import { Button, Icon, Panel, StateMessage } from "./components";
import { documentPath } from "./navigation";
import {
  errorMessage,
  FieldError,
  formatDate,
  formatFileSize,
  Pagination,
  RecordLink,
  ResourceContent,
  useMutation,
  useResource,
  type RecordsAccess,
} from "./records";
import { PageHeading } from "./Shell";

const documentFormats: Record<DocumentRecord["format"], string> = {
  txt: "TXT",
  digital_pdf: "PDF texte",
  scanned_pdf: "PDF scanné",
};
const sourceLabels = {
  txt: "Texte TXT",
  pdf_text: "Couche texte PDF",
  ocr: "Texte OCR",
  empty: "Page vide",
};

function DocumentStatus({
  status,
}: {
  status: DocumentRecord["processing_status"];
}) {
  const label =
    status === "processed"
      ? "Traité"
      : status === "failed"
        ? "Échec"
        : "À traiter";
  return (
    <span
      className={`record-badge status-${status === "processed" ? "ready" : status === "failed" ? "unavailable" : "unknown"}`}
    >
      <span className="status-dot" />
      {label}
    </span>
  );
}

function UploadForm({
  access,
  examination,
  onUploaded,
  onRefresh,
}: {
  access: RecordsAccess;
  examination: Examination;
  onUploaded: (document: DocumentRecord) => void;
  onRefresh: () => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [progress, setProgress] = useState<UploadProgress | null>(null);
  const mutation = useMutation(access);

  function select(files: FileList | null) {
    mutation.clearError();
    if (!files?.length) {
      setFile(null);
      setProblem(null);
      return;
    }
    if (files.length !== 1) {
      setFile(null);
      setProblem("Importez un seul fichier à la fois.");
      return;
    }
    const chosen = files[0];
    setFile(chosen);
    setProblem(validateUpload(chosen));
    setProgress(null);
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || problem) return;
    void mutation.run(
      (signal) =>
        uploadDocument(
          access.session.token,
          examination.id,
          file,
          signal,
          setProgress,
        ),
      onUploaded,
      "Un conflit est survenu pendant l’import.",
      "Le fichier est invalide ou son traitement a échoué.",
    );
  }

  return (
    <Panel className="upload-panel">
      <div className="panel-heading">
        <div>
          <h2>Importer un document</h2>
          <p>PDF ou TXT · 20 Mio maximum</p>
        </div>
        <Icon name="upload" className="heading-icon" size={23} />
      </div>
      <form onSubmit={submit}>
        <div
          className="upload-dropzone"
          onDragOver={(event) => event.preventDefault()}
          onDrop={(event) => {
            event.preventDefault();
            if (!mutation.busy) select(event.dataTransfer.files);
          }}
        >
          <span className="upload-mark accent-teal">
            <Icon name="upload" size={24} />
          </span>
          <label
            className={`button button-secondary file-picker ${mutation.busy ? "file-picker-disabled" : ""}`}
            htmlFor="document-file"
          >
            Choisir un fichier PDF ou TXT
          </label>
          <p>Déposez un fichier ici ou parcourez vos fichiers.</p>
          <input
            id="document-file"
            className="sr-only"
            type="file"
            accept=".pdf,.txt,application/pdf,text/plain"
            disabled={mutation.busy}
            onChange={(event) => {
              select(event.currentTarget.files);
              event.currentTarget.value = "";
            }}
          />
        </div>
        {file && (
          <div className="selected-file">
            <Icon name="documents" size={20} />
            <div>
              <strong>{file.name}</strong>
              <span>{formatFileSize(file.size)}</span>
            </div>
            <button
              type="button"
              className="icon-button"
              aria-label="Retirer le fichier"
              disabled={mutation.busy}
              onClick={() => {
                setFile(null);
                setProblem(null);
                mutation.clearError();
              }}
            >
              <Icon name="close" size={17} />
            </button>
          </div>
        )}
        <FieldError message={problem ?? mutation.error} />
        {mutation.busy && progress && (
          <div className="upload-progress" role="status">
            <strong>
              {progress.stage === "processing"
                ? "Traitement et normalisation en cours…"
                : progress.percent === null
                  ? "Transfert en cours…"
                  : `Transfert · ${progress.percent} %`}
            </strong>
            <progress
              max={100}
              value={
                progress.stage === "transfer"
                  ? (progress.percent ?? undefined)
                  : undefined
              }
              aria-label={
                progress.stage === "processing"
                  ? "Traitement du document"
                  : "Transfert du fichier"
              }
            />
            <p>
              {progress.stage === "processing"
                ? "Le serveur vérifie le fichier et extrait le texte (OCR si nécessaire)."
                : "Le fichier est transmis au serveur."}
            </p>
          </div>
        )}
        <Button
          className="upload-submit"
          type="submit"
          variant="primary"
          icon="upload"
          disabled={!file || Boolean(problem) || mutation.busy}
        >
          {mutation.busy ? "Import en cours…" : "Importer le document"}
        </Button>
        {mutation.busy && (
          <Button
            className="upload-submit"
            onClick={() => {
              mutation.cancel(
                "Attente annulée. Le serveur peut avoir terminé l’import. Actualisez la liste avant de réessayer.",
              );
              onRefresh();
            }}
          >
            Annuler l’attente
          </Button>
        )}
        {!mutation.busy && mutation.error && (
          <p className="field-hint">
            Actualisez la liste avant de recommencer si la connexion a été
            interrompue.
          </p>
        )}
        <p className="upload-footnote">
          <Icon name="shield" size={16} /> Uniquement des comptes rendus
          synthétiques.
        </p>
      </form>
    </Panel>
  );
}

function DocumentsList({
  access,
  patient,
  examination,
}: {
  access: RecordsAccess;
  patient: Patient;
  examination: Examination;
}) {
  const [offset, setOffset] = useState(0);
  const token = access.session.token;
  const load = useCallback(
    (signal: AbortSignal) =>
      listDocuments(token, examination.id, offset, signal),
    [token, examination.id, offset],
  );
  const documents = useResource(access, load);
  return (
    <div className="documents-grid">
      <Panel className="record-list-panel">
        <div className="records-toolbar">
          <div>
            <h2>Comptes rendus</h2>
            <p>Documents rattachés à cet examen</p>
          </div>
          <Button icon="refresh" onClick={documents.refresh}>
            Actualiser
          </Button>
        </div>
        <ResourceContent state={documents.state} onRetry={documents.refresh}>
          {(rows) => (
            <>
              {rows.length === 0 ? (
                <StateMessage
                  icon="documents"
                  title="Aucun document enregistré"
                >
                  Importez le premier compte rendu de cet examen.
                </StateMessage>
              ) : (
                <ul className="document-list">
                  {rows.slice(0, PAGE_SIZE).map((record) => (
                    <li key={record.id}>
                      <span
                        className={`record-icon ${record.format === "txt" ? "accent-blue" : "accent-amber"}`}
                      >
                        <Icon name="documents" size={21} />
                      </span>
                      <div className="document-list-copy">
                        <strong>{record.filename}</strong>
                        <span>
                          {documentFormats[record.format]} ·{" "}
                          {formatFileSize(record.size_bytes)} ·{" "}
                          {formatDate(record.created_at)}
                        </span>
                      </div>
                      <div className="document-row-actions">
                        <DocumentStatus status={record.processing_status} />
                        <RecordLink
                          href={documentPath(
                            patient.id,
                            examination.id,
                            record.id,
                          )}
                        >
                          Aperçu
                        </RecordLink>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
              <Pagination
                offset={offset}
                length={rows.length}
                onChange={setOffset}
              />
            </>
          )}
        </ResourceContent>
      </Panel>
      <UploadForm
        access={access}
        examination={examination}
        onRefresh={documents.refresh}
        onUploaded={(record) => {
          window.location.hash = documentPath(
            patient.id,
            examination.id,
            record.id,
          );
        }}
      />
    </div>
  );
}

function PdfImage({
  access,
  documentId,
  page,
}: {
  access: RecordsAccess;
  documentId: number;
  page: number;
}) {
  const token = access.session.token;
  const [url, setUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);
  const expire = access.onExpired;

  useEffect(() => {
    const controller = new AbortController();
    let objectUrl: string | null = null;
    setUrl(null);
    setError(null);
    void getPdfPreview(token, documentId, page, controller.signal)
      .then((blob) => {
        if (controller.signal.aborted) return;
        objectUrl = URL.createObjectURL(blob);
        setUrl(objectUrl);
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError && error.status === 401) expire(token);
        else
          setError(
            errorMessage(
              error,
              "La source du document est indisponible ou son empreinte ne correspond pas.",
            ),
          );
      });
    return () => {
      controller.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [token, documentId, page, revision, expire]);

  if (error)
    return (
      <StateMessage
        icon="alert"
        title="Aperçu visuel indisponible"
        tone="error"
        action={
          <Button
            icon="refresh"
            onClick={() => setRevision((value) => value + 1)}
          >
            Réessayer
          </Button>
        }
      >
        {error}
      </StateMessage>
    );
  if (!url)
    return (
      <div className="record-loading" role="status">
        <span className="spinner" /> Chargement de la page PDF…
      </div>
    );
  return (
    <div className="pdf-canvas">
      <img src={url} alt={`Aperçu du document, page ${page}`} />
    </div>
  );
}

function PageViewer({
  access,
  record,
  text,
}: {
  access: RecordsAccess;
  record: DocumentRecord;
  text: DocumentText;
}) {
  const [index, setIndex] = useState(0);
  const [view, setView] = useState<"visual" | "text">(
    text.format === "pdf" ? "visual" : "text",
  );
  const page = text.pages[index];

  return (
    <>
      <div className="preview-toolbar">
        <div className="preview-tabs" aria-label="Mode d’aperçu">
          {text.format === "pdf" && (
            <Button
              variant={view === "visual" ? "primary" : "secondary"}
              aria-pressed={view === "visual"}
              onClick={() => setView("visual")}
            >
              Page PDF
            </Button>
          )}
          <Button
            variant={view === "text" ? "primary" : "secondary"}
            aria-pressed={view === "text"}
            onClick={() => setView("text")}
          >
            Texte normalisé
          </Button>
        </div>
        {text.format === "pdf" && (
          <div className="page-controls">
            <button
              className="icon-button"
              aria-label="Page précédente"
              type="button"
              disabled={index === 0}
              onClick={() => setIndex(index - 1)}
            >
              <Icon name="chevronLeft" size={19} />
            </button>
            <label className="sr-only" htmlFor="pdf-page">
              Page du document
            </label>
            <select
              id="pdf-page"
              value={index}
              onChange={(event) => setIndex(Number(event.target.value))}
            >
              {text.pages.map((item, number) => (
                <option value={number} key={number}>
                  Page {item.page} / {text.pages.length}
                </option>
              ))}
            </select>
            <button
              className="icon-button"
              aria-label="Page suivante"
              type="button"
              disabled={index === text.pages.length - 1}
              onClick={() => setIndex(index + 1)}
            >
              <Icon name="chevron" size={19} />
            </button>
          </div>
        )}
      </div>
      <div className="preview-caption">
        <span className="record-badge">{sourceLabels[page.source]}</span>
        {page.page !== null && (
          <span>
            Page {page.page} sur {text.pages.length}
          </span>
        )}
      </div>
      {view === "visual" && page.page !== null ? (
        <PdfImage
          key={`${record.id}-${page.page}`}
          access={access}
          documentId={record.id}
          page={page.page}
        />
      ) : (
        <pre
          className="document-text"
          aria-label="Texte normalisé du compte rendu"
        >
          {page.text || "Aucun texte disponible sur cette page."}
        </pre>
      )}
    </>
  );
}

function ProcessedPreview({
  access,
  record,
}: {
  access: RecordsAccess;
  record: DocumentRecord;
}) {
  const token = access.session.token;
  const load = useCallback(
    async (signal: AbortSignal) => {
      const text = await getDocumentText(token, record.id, signal);
      if (
        text.sha256 !== record.sha256 ||
        (text.format === "txt") !== (record.format === "txt")
      )
        throw new ApiError(409);
      return text;
    },
    [token, record.id, record.sha256, record.format],
  );
  const preview = useResource(
    access,
    load,
    "Les coordonnées du texte et la source du document ne correspondent pas.",
  );
  return (
    <ResourceContent state={preview.state} onRetry={preview.refresh}>
      {(text) => <PageViewer access={access} record={record} text={text} />}
    </ResourceContent>
  );
}

function DocumentDetail({
  access,
  patient,
  examination,
  documentId,
}: {
  access: RecordsAccess;
  patient: Patient;
  examination: Examination;
  documentId: number;
}) {
  const token = access.session.token;
  const load = useCallback(
    async (signal: AbortSignal) => {
      const record = await getDocument(token, documentId, signal);
      if (record.examination_id !== examination.id) throw new ApiError(404);
      return record;
    },
    [token, documentId, examination.id],
  );
  const document = useResource(access, load);
  const processing = useMutation(access);
  const download = useMutation(access);

  function downloadOriginal(record: DocumentRecord) {
    void download.run(
      (signal) => downloadDocument(token, record.id, signal),
      (blob) => {
        const url = URL.createObjectURL(blob);
        const link = window.document.createElement("a");
        link.href = url;
        link.download = record.filename;
        window.document.body.append(link);
        link.click();
        link.remove();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      },
      "La source du document est indisponible ou son empreinte ne correspond pas.",
    );
  }

  return (
    <>
      <div className="record-back">
        <a
          className="button button-secondary"
          href={documentPath(patient.id, examination.id)}
        >
          <Icon name="chevronLeft" size={17} />
          Tous les documents
        </a>
        {document.state.status === "ready" &&
          document.state.data.processing_status === "processed" && (
            <RecordLink
              primary
              href={`#analysis/${patient.id}/${examination.id}/${documentId}`}
            >
              Analyser le document
            </RecordLink>
          )}
      </div>
      <ResourceContent state={document.state} onRetry={document.refresh}>
        {(record) => (
          <div className="document-detail-grid">
            <Panel
              className="document-preview-panel"
              aria-labelledby="preview-title"
            >
              <div className="panel-heading">
                <div>
                  <h2 id="preview-title">Aperçu du compte rendu</h2>
                  <p>{record.filename}</p>
                </div>
                <Icon name="documents" size={23} className="heading-icon" />
              </div>
              {record.processing_status === "processed" ? (
                <ProcessedPreview access={access} record={record} />
              ) : (
                <>
                  <StateMessage
                    icon="documents"
                    title={
                      record.processing_status === "failed"
                        ? "Traitement à relancer"
                        : "Document à traiter"
                    }
                    action={
                      <Button
                        variant="primary"
                        icon="refresh"
                        disabled={processing.busy}
                        onClick={() =>
                          void processing
                            .run(
                              (signal) =>
                                processDocument(token, record.id, signal),
                              document.refresh,
                              "La source du document est indisponible ou son empreinte ne correspond pas.",
                              "Le document n’a pas pu être traité.",
                            )
                            .then((ok) => {
                              if (!ok) document.refresh();
                            })
                        }
                      >
                        {processing.busy
                          ? "Traitement en cours…"
                          : "Traiter le document"}
                      </Button>
                    }
                  >
                    Le traitement prépare les pages et le texte du compte rendu.
                  </StateMessage>
                  {processing.busy && (
                    <div className="upload-progress" role="status">
                      <strong>Traitement et normalisation en cours…</strong>
                      <progress max={100} aria-label="Traitement du document" />
                    </div>
                  )}
                  <FieldError message={processing.error} />
                </>
              )}
            </Panel>
            <Panel className="document-properties">
              <div className="panel-heading">
                <div>
                  <h2>Informations du document</h2>
                  <p>Source et traitement</p>
                </div>
                <DocumentStatus status={record.processing_status} />
              </div>
              <dl className="record-properties">
                <div>
                  <dt>Fichier</dt>
                  <dd>{record.filename}</dd>
                </div>
                <div>
                  <dt>Type</dt>
                  <dd>{documentFormats[record.format]}</dd>
                </div>
                <div>
                  <dt>Taille</dt>
                  <dd>{formatFileSize(record.size_bytes)}</dd>
                </div>
                <div>
                  <dt>Enregistré le</dt>
                  <dd>{formatDate(record.created_at)}</dd>
                </div>
                <div>
                  <dt>Empreinte SHA-256</dt>
                  <dd className="hash-value">{record.sha256}</dd>
                </div>
              </dl>
              <Button
                icon="download"
                onClick={() => downloadOriginal(record)}
                disabled={download.busy}
              >
                {download.busy ? "Téléchargement…" : "Télécharger l’original"}
              </Button>
              <FieldError message={download.error} />
            </Panel>
          </div>
        )}
      </ResourceContent>
    </>
  );
}

export function DocumentWorkspace({
  access,
  patientId,
  examinationId,
  documentId,
}: {
  access: RecordsAccess;
  patientId: number;
  examinationId: number;
  documentId?: number;
}) {
  const token = access.session.token;
  const load = useCallback(
    async (signal: AbortSignal) => {
      const [patient, examination] = await Promise.all([
        getPatient(token, patientId, signal),
        getExamination(token, examinationId, signal),
      ]);
      if (examination.patient_id !== patient.id) throw new ApiError(404);
      return { patient, examination };
    },
    [token, patientId, examinationId],
  );
  const context = useResource(access, load);
  const details = context.state.status === "ready" ? context.state.data : null;

  return (
    <>
      <PageHeading
        title="Documents de l’examen"
        description={
          details
            ? `${details.patient.code} · ${details.examination.code} · ${formatDate(details.examination.exam_date)}`
            : "Importation et aperçu des comptes rendus."
        }
      >
        <a
          className="button button-secondary"
          href={`#examinations/${patientId}`}
        >
          <Icon name="chevronLeft" size={17} />
          Historique des examens
        </a>
      </PageHeading>
      <ResourceContent state={context.state} onRetry={context.refresh}>
        {({ patient, examination }) => (
          <>
            <Panel className="exam-context-panel">
              <span className="record-icon accent-blue">
                <Icon name="calendar" size={23} />
              </span>
              <div>
                <strong>{examination.code}</strong>
                <span>
                  {formatDate(examination.exam_date)} · {examination.modality}
                  {examination.slice_thickness_mm === null
                    ? ""
                    : ` · ${examination.slice_thickness_mm} mm`}
                </span>
              </div>
              <RecordLink href={`#patients/${patient.id}`}>
                Dossier {patient.code}
              </RecordLink>
            </Panel>
            {documentId === undefined ? (
              <DocumentsList
                access={access}
                patient={patient}
                examination={examination}
              />
            ) : (
              <DocumentDetail
                access={access}
                patient={patient}
                examination={examination}
                documentId={documentId}
              />
            )}
          </>
        )}
      </ResourceContent>
    </>
  );
}
