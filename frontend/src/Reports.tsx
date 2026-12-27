import { useCallback, useState } from "react";
import { downloadReportPdf, getPatient, PAGE_SIZE } from "./api";
import { Button, Panel, StateMessage } from "./components";
import { documentPath } from "./navigation";
import {
  FieldError,
  formatDate,
  Pagination,
  RecordLink,
  ResourceContent,
  useMutation,
  useResource,
  type RecordsAccess,
} from "./records";
import {
  decideReport,
  generateReport,
  getReport,
  listReports,
  type Report,
  type ReportSelection,
} from "./reportApi";
import { PageHeading } from "./Shell";
import "./reports.css";

const statuses = {
  pending: "À relire",
  approved: "Approuvée",
  rejected: "Rejetée",
};

export function ReportDraftButton({
  access,
  patientId,
  selection,
}: {
  access: RecordsAccess;
  patientId: number;
  selection: ReportSelection;
}) {
  const mutation = useMutation(access);
  return (
    <div className="report-draft-action">
      <Button
        variant="primary"
        icon="report"
        disabled={mutation.busy}
        onClick={() =>
          void mutation.run(
            (signal) =>
              generateReport(
                access.session.token,
                patientId,
                selection,
                signal,
              ),
            (report) => {
              window.location.hash = `reports/${patientId}/${report.id}`;
            },
            "Une relecture a changé ou l’historique est incomplet. Actualisez les sources.",
            "Vérifiez les sources, la sélection et la longueur de la synthèse.",
          )
        }
      >
        {mutation.busy ? "Génération en cours…" : "Créer un pré-compte rendu"}
      </Button>
      <FieldError message={mutation.error} />
    </div>
  );
}

export function ReportWorkspace({
  access,
  patientId,
  reportId,
}: {
  access: RecordsAccess;
  patientId: number;
  reportId?: number;
}) {
  const token = access.session.token;
  const load = useCallback(
    (signal: AbortSignal) => getPatient(token, patientId, signal),
    [token, patientId],
  );
  const patient = useResource(access, load);
  return (
    <ResourceContent state={patient.state} onRetry={patient.refresh}>
      {(record) => (
        <div className="reports-area">
          <PageHeading
            title={reportId ? `Synthèse #${reportId}` : "Synthèses"}
            description={record.code}
          >
            <RecordLink href={reportId ? `#reports/${patientId}` : "#reports"}>
              {reportId ? "Toutes les synthèses" : "Changer de dossier"}
            </RecordLink>
          </PageHeading>
          {reportId ? (
            <ReportLoader
              access={access}
              patientId={patientId}
              reportId={reportId}
            />
          ) : (
            <ReportDirectory access={access} patientId={patientId} />
          )}
        </div>
      )}
    </ResourceContent>
  );
}

function ReportDirectory({
  access,
  patientId,
}: {
  access: RecordsAccess;
  patientId: number;
}) {
  const [offset, setOffset] = useState(0);
  const token = access.session.token;
  const load = useCallback(
    (signal: AbortSignal) => listReports(token, patientId, offset, signal),
    [token, patientId, offset],
  );
  const directory = useResource(access, load);
  return (
    <Panel>
      <div className="panel-heading">
        <div>
          <h2>Pré-comptes rendus</h2>
          <p>
            Préparez une synthèse à partir d’une extraction relue ou d’un suivi
            RECIST.
          </p>
        </div>
        <div className="report-actions">
          <RecordLink href={`#analysis/${patientId}`}>Analyses IA</RecordLink>
          <RecordLink href={`#recist/${patientId}`}>Suivi RECIST</RecordLink>
        </div>
      </div>
      <ResourceContent state={directory.state} onRetry={directory.refresh}>
        {(items) => (
          <>
            {items.length === 0 && offset === 0 && (
              <StateMessage icon="report" title="Aucune synthèse enregistrée">
                Créez un pré-compte rendu après avoir vérifié les sources.
              </StateMessage>
            )}
            {items.slice(0, PAGE_SIZE).map((item) => (
              <div className="report-row" key={item.id}>
                <div>
                  <strong>
                    Synthèse #{item.id} · {item.examination_code}
                  </strong>
                  <p>
                    Examen du {formatDate(item.exam_date)} · Créée le{" "}
                    {formatDate(item.created_at)}
                  </p>
                </div>
                <span className={`report-status report-${item.review_status}`}>
                  {statuses[item.review_status]}
                </span>
                <RecordLink href={`#reports/${patientId}/${item.id}`}>
                  Ouvrir la synthèse
                </RecordLink>
              </div>
            ))}
            <Pagination
              length={items.length}
              offset={offset}
              onChange={setOffset}
            />
          </>
        )}
      </ResourceContent>
    </Panel>
  );
}

function ReportLoader({
  access,
  patientId,
  reportId,
}: {
  access: RecordsAccess;
  patientId: number;
  reportId: number;
}) {
  const token = access.session.token;
  const load = useCallback(
    async (signal: AbortSignal) => {
      const report = await getReport(token, reportId, signal);
      return report.id === reportId && report.patient_id === patientId
        ? report
        : null;
    },
    [token, patientId, reportId],
  );
  const entry = useResource(access, load);
  return (
    <ResourceContent state={entry.state} onRetry={entry.refresh}>
      {(report) =>
        report ? (
          <ReportDetail
            access={access}
            report={report}
            refresh={entry.refresh}
          />
        ) : (
          <Panel>
            <StateMessage
              icon="alert"
              title="Synthèse introuvable dans ce dossier"
              tone="error"
            />
          </Panel>
        )
      }
    </ResourceContent>
  );
}

function ReportDetail({
  access,
  report,
  refresh,
}: {
  access: RecordsAccess;
  report: Report;
  refresh: () => void;
}) {
  const [reason, setReason] = useState("");
  const decision = useMutation(access);
  const download = useMutation(access);
  const { token } = access.session;
  const approve = (status: "approved" | "rejected") => {
    if (!reason.trim()) return;
    void decision.run(
      (signal) => decideReport(token, report.id, status, reason, signal),
      refresh,
      "La décision a déjà été enregistrée ou une source a été modifiée. Actualisez la synthèse.",
    );
  };
  function exportPdf() {
    void download.run(
      (signal) => downloadReportPdf(token, report.id, signal),
      (blob) => {
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `oncotrack-synthese-${report.id}.pdf`;
        document.body.append(link);
        link.click();
        link.remove();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      },
      "Une synthèse sourcée doit être approuvée avant l’export.",
    );
  }
  return (
    <>
      <Panel>
        <div className="panel-heading">
          <div>
            <h2>
              {report.examination_code} · {formatDate(report.exam_date)}
            </h2>
            <p>Synthèse de recherche · Données synthétiques</p>
          </div>
          <span className={`report-status report-${report.review_status}`}>
            {statuses[report.review_status]}
          </span>
        </div>
        {report.reviewed_at && (
          <p>
            Décision du {formatDate(report.reviewed_at)} · Compte{" "}
            {report.reviewed_by_id}
          </p>
        )}
        {report.review_reason && (
          <p className="report-reason">{report.review_reason}</p>
        )}
        {report.sources.length === 0 && (
          <p>
            La provenance structurée est indisponible pour cette synthèse
            archivée.
          </p>
        )}
        {report.review_status === "approved" && report.sources.length > 0 && (
          <div className="report-actions">
            <Button
              variant="primary"
              icon="download"
              onClick={exportPdf}
              disabled={download.busy}
            >
              {download.busy ? "Préparation du PDF…" : "Télécharger le PDF"}
            </Button>
          </div>
        )}
        <FieldError message={download.error} />
      </Panel>
      <div className="report-grid">
        <Panel aria-label="Contenu de la synthèse">
          <pre className="report-content">{report.content}</pre>
        </Panel>
        <Panel>
          <div className="panel-heading">
            <h2>Sources du dossier</h2>
          </div>
          {report.sources.map((source) => (
            <div className="report-source" key={source.reference}>
              <p>
                <strong>
                  [{source.reference}] {source.filename}
                </strong>
              </p>
              <p>
                {formatDate(source.exam_date)} · Extraction #{source.run_id} ·
                Relecture #{source.review_id}
              </p>
              <RecordLink
                href={documentPath(
                  report.patient_id,
                  source.examination_id,
                  source.document_id,
                )}
              >
                Ouvrir le document
              </RecordLink>
            </div>
          ))}
        </Panel>
      </div>
      {report.review_status === "pending" && report.sources.length > 0 && (
        <Panel>
          <div className="panel-heading">
            <div>
              <h2>Relecture de la synthèse</h2>
              <p>
                Comparez le texte aux extraits cités, puis consignez votre
                décision.
              </p>
            </div>
            <Button
              icon="refresh"
              type="button"
              disabled={decision.busy}
              onClick={refresh}
            >
              Actualiser
            </Button>
          </div>
          <form
            onSubmit={(event) => {
              event.preventDefault();
              approve("approved");
            }}
          >
            <label className="report-field">
              Motif de la décision
              <textarea
                value={reason}
                onChange={(event) => setReason(event.target.value)}
                maxLength={1000}
                required
                disabled={decision.busy}
                rows={3}
              />
            </label>
            <div className="report-actions">
              <Button
                type="submit"
                variant="primary"
                disabled={decision.busy || !reason.trim()}
              >
                Approuver la synthèse
              </Button>
              <Button
                onClick={() => approve("rejected")}
                disabled={decision.busy || !reason.trim()}
              >
                Rejeter la synthèse
              </Button>
            </div>
            <FieldError message={decision.error} />
          </form>
        </Panel>
      )}
    </>
  );
}
