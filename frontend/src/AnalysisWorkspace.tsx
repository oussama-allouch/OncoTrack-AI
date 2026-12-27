import { useCallback, useState } from "react";
import { getDocumentText } from "./api";
import { Button, Panel, StateMessage } from "./components";
import { PageHeading } from "./Shell";
import { documentPath } from "./navigation";
import {
  FieldError,
  formatDate,
  RecordLink,
  ResourceContent,
  useMutation,
  useResource,
  type RecordsAccess,
} from "./records";
import {
  decisions,
  methods,
  type Method,
  type ReportFile,
  type Run,
  type Revision,
  type Visit,
  type Workspace,
} from "./analysis";
import { extract, historyFor, originalResult, workspace } from "./analysisApi";
import { ReviewEditor } from "./ReviewEditor";
import { FollowUp } from "./FollowUp";
import "./analysis.css";

type Props = {
  access: RecordsAccess;
  patientId: number;
  page: "analysis" | "recist";
  examId?: number;
  documentId?: number;
};
export function AnalysisWorkspace({
  access,
  patientId,
  page,
  examId,
  documentId,
}: Props) {
  const token = access.session.token;
  const load = useCallback(
    (signal: AbortSignal) => workspace(token, patientId, signal),
    [patientId, token],
  );
  const resource = useResource(access, load);
  return (
    <ResourceContent state={resource.state} onRetry={resource.refresh}>
      {(data) => {
        const exam = data.examinations.find((entry) => entry.id === examId);
        const file = exam?.documents.find((entry) => entry.id === documentId);
        const following = page === "recist";
        return (
          <>
            <PageHeading
              title={following ? "Suivi RECIST" : "Analyses IA"}
              description={data.code + " · Dossier de recherche synthétique"}
            >
              <RecordLink href={`#${page}`}>Changer de dossier</RecordLink>
            </PageHeading>
            <div className="analysis-area">
              <nav className="analysis-tabs" aria-label="Étapes de l’analyse">
                <a
                  href={`#analysis/${patientId}`}
                  aria-current={!following ? "page" : undefined}
                >
                  Extraction et relecture
                </a>
                <a
                  href={`#recist/${patientId}`}
                  aria-current={following ? "page" : undefined}
                >
                  Suivi RECIST
                </a>
              </nav>
              {following ? (
                <FollowUp
                  access={access}
                  data={data}
                  refresh={resource.refresh}
                />
              ) : file && exam ? (
                <ExtractionPanel
                  access={access}
                  file={file}
                  visit={exam}
                  refresh={resource.refresh}
                />
              ) : (examId !== undefined && !exam) ||
                (documentId !== undefined && !file) ? (
                <StateMessage
                  title="Document introuvable dans ce dossier"
                  icon="alert"
                  tone="error"
                >
                  Vérifiez le patient et l’examen associés.
                </StateMessage>
              ) : (
                <DocumentsByVisit
                  data={data}
                  visits={exam ? [exam] : data.examinations}
                />
              )}
            </div>
          </>
        );
      }}
    </ResourceContent>
  );
}

function DocumentsByVisit({
  data,
  visits,
}: {
  data: Workspace;
  visits: Visit[];
}) {
  if (!visits.length)
    return (
      <Panel>
        <StateMessage
          icon="calendar"
          title="Aucun examen disponible"
          action={
            <RecordLink href={`#examinations/${data.patient_id}`}>
              Examens
            </RecordLink>
          }
        >
          Ajoutez un examen et son compte rendu pour lancer une extraction.
        </StateMessage>
      </Panel>
    );
  return (
    <Panel>
      <div className="panel-heading">
        <div>
          <h2>Comptes rendus</h2>
          <p>Choisissez le document à analyser ou reprenez une relecture.</p>
        </div>
        <RecordLink href={documentPath(data.patient_id)}>Documents</RecordLink>
      </div>
      {visits.map((visit) => (
        <div key={visit.id} className="ai-visit">
          <h3>
            {formatDate(visit.exam_date)} · {visit.modality}{" "}
            {visit.is_baseline && <span className="ai-tag">Référence</span>}
          </h3>
          {!visit.documents.length && (
            <RecordLink href={documentPath(data.patient_id, visit.id)}>
              Importer un document
            </RecordLink>
          )}
          {visit.documents.map((doc) => {
            const reviewed = doc.runs.filter(
              (r) => r.review?.status === "validated",
            );
            const ready = doc.processing_status === "processed";
            return (
              <div className="ai-row" key={doc.id}>
                <div>
                  <strong>{doc.filename}</strong>
                  <p>
                    {doc.runs.length} extraction(s) · {reviewed.length}{" "}
                    validée(s)
                  </p>
                </div>
                <RecordLink
                  href={
                    ready
                      ? `#analysis/${data.patient_id}/${visit.id}/${doc.id}`
                      : documentPath(data.patient_id, visit.id, doc.id)
                  }
                >
                  {ready ? "Ouvrir l’analyse" : "Préparer le document"}
                </RecordLink>
              </div>
            );
          })}
        </div>
      ))}
    </Panel>
  );
}

function ExtractionPanel({
  file,
  visit,
  access,
  refresh,
}: {
  file: ReportFile;
  visit: Visit;
  access: RecordsAccess;
  refresh: () => void;
}) {
  const [method, setMethod] = useState<Method>("regex");
  const [active, setActive] = useState<number>();
  const [saved, setSaved] = useState<Record<number, Revision>>({});
  const [dirty, setDirty] = useState(false);
  function canLeave() {
    return !dirty || window.confirm("Abandonner les modifications locales ?");
  }
  const mutation = useMutation(access);
  const run =
    file.runs.find((item) => item.id === active) ??
    file.runs.find((item) => item.status === "succeeded");
  const failed = file.runs[0]?.status === "failed" && !run;
  const token = access.session.token;
  const ready = file.processing_status === "processed";
  return (
    <>
      <Panel>
        <div className="panel-heading">
          <div>
            <h2>{file.filename}</h2>
            <p>
              {formatDate(visit.exam_date)} · {visit.modality} · {file.code}
            </p>
          </div>
          <RecordLink href={documentPath(visit.patient_id, visit.id, file.id)}>
            Document source
          </RecordLink>
        </div>
        {ready ? (
          <>
            <div className="ai-row">
              <div className="ai-field">
                <label htmlFor="method">Méthode d’extraction</label>
                <select
                  id="method"
                  value={method}
                  onChange={(e) => setMethod(e.target.value as Method)}
                  disabled={mutation.busy}
                >
                  {Object.entries(methods).map(([code, label]) => (
                    <option key={code} value={code}>
                      {label}
                    </option>
                  ))}
                </select>
              </div>
              <Button
                variant="primary"
                icon="scan"
                disabled={mutation.busy}
                onClick={() =>
                  canLeave() &&
                  void mutation.run(
                    (signal) => extract(token, file.id, method, signal),
                    () => {
                      setActive(undefined);
                      refresh();
                    },
                    "Traitez le document avant l’extraction.",
                  )
                }
              >
                {mutation.busy ? "Extraction en cours…" : "Lancer l’extraction"}
              </Button>
              {file.runs.length > 0 && (
                <div className="ai-field">
                  <label htmlFor="run">Historique des extractions</label>
                  <select
                    id="run"
                    value={run?.id ?? ""}
                    disabled={mutation.busy}
                    onChange={(e) => {
                      if (canLeave()) {
                        setDirty(false);
                        setActive(Number(e.target.value));
                      }
                    }}
                  >
                    {!run && (
                      <option value="">Aucun résultat disponible</option>
                    )}
                    {file.runs.map((item) => (
                      <option
                        key={item.id}
                        value={item.id}
                        disabled={item.status !== "succeeded"}
                      >
                        #{item.id} · {methods[item.method]} ·{" "}
                        {item.status === "failed"
                          ? "Échec"
                          : saved[item.id] || item.review
                            ? decisions[(saved[item.id] ?? item.review!).status]
                            : "À relire"}{" "}
                        · {new Date(item.created_at).toLocaleString("fr-FR")}
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </div>
            <p className="ai-hint">
              Regex fonctionne localement. Les autres méthodes nécessitent les
              modèles configurés sur le serveur.
            </p>
            {mutation.busy && <progress aria-label="Extraction en cours" />}
            <FieldError message={mutation.error} />
            {(failed || mutation.error) && (
              <p className="ai-warning">
                Vérifiez la configuration du modèle et actualisez l’historique
                avant de relancer.{" "}
                <button className="ai-link" onClick={refresh}>
                  Actualiser
                </button>
              </p>
            )}
          </>
        ) : (
          <RecordLink href={documentPath(visit.patient_id, visit.id, file.id)}>
            Traiter le document
          </RecordLink>
        )}
      </Panel>
      {run && ready ? (
        <ReviewLoader
          key={run.id}
          run={run}
          file={file}
          access={access}
          patientId={visit.patient_id}
          onSaved={(v) => setSaved((old) => ({ ...old, [run.id]: v }))}
          onDirty={setDirty}
        />
      ) : (
        !file.runs.length &&
        ready && (
          <Panel>
            <StateMessage icon="scan" title="Aucune extraction">
              Lancez une méthode pour comparer ses observations au texte source.
            </StateMessage>
          </Panel>
        )
      )}
    </>
  );
}

function ReviewLoader({
  onSaved,
  onDirty,
  run,
  file,
  access,
  patientId,
}: {
  run: Run;
  file: ReportFile;
  access: RecordsAccess;
  patientId: number;
  onSaved: (value: Revision) => void;
  onDirty: (dirty: boolean) => void;
}) {
  const [revision, setRevision] = useState<number>();
  const token = access.session.token;
  const load = useCallback(
    async (signal: AbortSignal) => {
      const [original, detail, text] = await Promise.all([
        originalResult(token, run, signal),
        historyFor(token, run.id, signal, revision),
        getDocumentText(token, file.id, signal),
      ]);
      if (
        original.extraction.document_id !== file.code ||
        text.sha256 !== file.sha256 ||
        original.validation.document_sha256 !== file.sha256
      )
        throw new Error("Source mismatch");
      return { original, detail, text };
    },
    [file.id, file.code, file.sha256, run, revision, token],
  );
  const resource = useResource(access, load);
  return (
    <ResourceContent state={resource.state} onRetry={resource.refresh}>
      {(data) => (
        <ReviewEditor
          key={`${run.id}-${data.detail.review?.id ?? 0}`}
          {...data}
          patientId={patientId}
          run={run}
          access={access}
          revision={revision}
          onRevision={setRevision}
          onDirty={onDirty}
          onSave={(version) => {
            onSaved(version);
            setRevision(undefined);
            resource.refresh();
          }}
        />
      )}
    </ResourceContent>
  );
}
