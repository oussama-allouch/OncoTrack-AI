import { useCallback, useState, type FormEvent } from "react";
import {
  createExamination,
  createPatient,
  getPatient,
  listExaminations,
  listPatients,
  PAGE_SIZE,
  updatePatient,
  type Examination,
  type ExamInput,
  type Patient,
} from "./api";
import { Button, Icon, Panel, StateMessage } from "./components";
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
import { PageHeading } from "./Shell";

export type PatientSection = "patients" | "examinations" | "documents";

function PatientForm({
  access,
  patient,
  onCancel,
  onSaved,
}: {
  access: RecordsAccess;
  patient?: Patient;
  onCancel: () => void;
  onSaved: (patient: Patient) => void;
}) {
  const mutation = useMutation(access);
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const context = String(fields.get("context") ?? "").trim() || null;
    const code = String(fields.get("code") ?? "").trim();
    void mutation.run(
      (signal) =>
        patient
          ? updatePatient(access.session.token, patient.id, context, signal)
          : createPatient(access.session.token, code, context, signal),
      onSaved,
      "Ce code patient est déjà utilisé.",
    );
  }
  return (
    <Panel className="record-form-panel">
      <div className="panel-heading">
        <div>
          <h2>
            {patient
              ? "Modifier le contexte oncologique"
              : "Nouveau dossier patient"}
          </h2>
          <p>
            {patient
              ? `Dossier ${patient.code}`
              : "Identifiant pseudonymisé pour un patient synthétique."}
          </p>
        </div>
        <Icon
          name={patient ? "edit" : "patients"}
          className="heading-icon"
          size={23}
        />
      </div>
      <form onSubmit={submit}>
        <div className="record-form-grid">
          {!patient && (
            <div className="field">
              <label htmlFor="patient-code">Code patient</label>
              <input
                id="patient-code"
                name="code"
                maxLength={80}
                pattern="[A-Za-z0-9_\-]+"
                placeholder="P001"
                required
                disabled={mutation.busy}
              />
              <p className="field-hint">
                Lettres, chiffres, tirets et soulignements.
              </p>
            </div>
          )}
          <div className="field">
            <label htmlFor="patient-context">
              Contexte oncologique (facultatif)
            </label>
            <input
              id="patient-context"
              name="context"
              maxLength={80}
              defaultValue={patient?.cancer_context ?? ""}
              placeholder="Ex. poumon"
              disabled={mutation.busy}
            />
          </div>
        </div>
        <FieldError message={mutation.error} />
        <div className="form-actions">
          <Button onClick={onCancel} disabled={mutation.busy}>
            Annuler
          </Button>
          <Button
            type="submit"
            variant="primary"
            icon={patient ? "edit" : "plus"}
            disabled={mutation.busy}
          >
            {mutation.busy
              ? "Enregistrement…"
              : patient
                ? "Enregistrer les modifications"
                : "Créer le patient"}
          </Button>
        </div>
      </form>
    </Panel>
  );
}

const directoryTitles: Record<
  PatientSection | "analysis" | "recist" | "reports",
  { title: string; description: string; action: string }
> = {
  analysis: {
    title: "Analyses IA",
    description:
      "Choisissez un dossier pour extraire et relire les observations.",
    action: "Analyser les documents",
  },
  recist: {
    title: "Suivi RECIST",
    description: "Sélectionnez un dossier pour comparer les examens relus.",
    action: "Étudier le suivi",
  },
  reports: {
    title: "Synthèses",
    description:
      "Choisissez le dossier dont vous souhaitez consulter les pré-comptes rendus.",
    action: "Voir les synthèses",
  },
  patients: {
    title: "Dossiers patients",
    description:
      "Consultez les dossiers synthétiques et leur historique d’examens.",
    action: "Ouvrir le dossier",
  },
  examinations: {
    title: "Examens",
    description:
      "Sélectionnez un patient pour consulter son historique d’examens.",
    action: "Voir les examens",
  },
  documents: {
    title: "Documents",
    description:
      "Sélectionnez le dossier auquel appartiennent les comptes rendus.",
    action: "Choisir le dossier",
  },
};

export function PatientDirectory({
  access,
  section,
}: {
  access: RecordsAccess;
  section: PatientSection | "analysis" | "recist" | "reports";
}) {
  const token = access.session.token;
  const [offset, setOffset] = useState(0);
  const [input, setInput] = useState("");
  const [search, setSearch] = useState("");
  const [creating, setCreating] = useState(false);
  const load = useCallback(
    (signal: AbortSignal) => listPatients(token, offset, search, signal),
    [token, offset, search],
  );
  const patients = useResource(access, load);
  const labels = directoryTitles[section];
  const canCreate =
    section === "patients" && access.session.user.role === "admin";

  function applySearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (offset === 0 && input.trim() === search) patients.refresh();
    setOffset(0);
    setSearch(input.trim());
  }

  return (
    <>
      <PageHeading title={labels.title} description={labels.description}>
        {canCreate && (
          <Button
            variant="primary"
            icon="plus"
            onClick={() => setCreating(!creating)}
          >
            {creating ? "Fermer le formulaire" : "Nouveau patient"}
          </Button>
        )}
      </PageHeading>
      {creating && canCreate && (
        <PatientForm
          access={access}
          onCancel={() => setCreating(false)}
          onSaved={(patient) => {
            window.location.hash = `patients/${patient.id}`;
          }}
        />
      )}
      <Panel className="record-list-panel">
        <div className="records-toolbar">
          <div>
            <h2>Patients enregistrés</h2>
            <p>
              {section === "patients"
                ? "Dossiers disponibles dans la base locale"
                : "Choisissez un dossier pour continuer"}
            </p>
          </div>
          <form className="search-form" onSubmit={applySearch}>
            <label className="sr-only" htmlFor="patient-search">
              Rechercher un patient par code ou contexte
            </label>
            <div className="search-input">
              <Icon name="search" size={18} />
              <input
                id="patient-search"
                type="search"
                value={input}
                maxLength={80}
                onChange={(event) => setInput(event.target.value)}
                placeholder="Code ou contexte"
              />
            </div>
            <Button type="submit">Rechercher</Button>
            {search && (
              <Button
                onClick={() => {
                  setInput("");
                  setSearch("");
                  setOffset(0);
                }}
              >
                Effacer
              </Button>
            )}
          </form>
        </div>
        <ResourceContent state={patients.state} onRetry={patients.refresh}>
          {(rows) => (
            <>
              {rows.length === 0 ? (
                <StateMessage
                  icon="patients"
                  title={
                    search
                      ? "Aucun dossier correspondant"
                      : "Aucun dossier patient"
                  }
                >
                  {search
                    ? "Modifiez votre recherche pour retrouver un dossier."
                    : canCreate
                      ? "Créez un dossier patient synthétique pour commencer."
                      : "Un administrateur peut créer les dossiers depuis son compte."}
                </StateMessage>
              ) : (
                <div className="table-scroll">
                  <table className="record-table patient-table">
                    <thead>
                      <tr>
                        <th scope="col">Patient</th>
                        <th scope="col">Contexte oncologique</th>
                        <th scope="col">Créé le</th>
                        <th scope="col">Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {rows.slice(0, PAGE_SIZE).map((patient) => (
                        <tr key={patient.id}>
                          <td>
                            <div className="record-identity">
                              <span className="record-icon accent-teal">
                                <Icon name="user" size={19} />
                              </span>
                              <div>
                                <strong>{patient.code}</strong>
                                <small>
                                  {patient.is_synthetic
                                    ? "Synthétique"
                                    : "Non synthétique"}
                                </small>
                              </div>
                            </div>
                          </td>
                          <td data-label="Contexte oncologique">
                            {patient.cancer_context ?? "Non renseigné"}
                          </td>
                          <td className="nowrap" data-label="Créé le">
                            {formatDate(patient.created_at)}
                          </td>
                          <td>
                            <RecordLink href={`#${section}/${patient.id}`}>
                              {labels.action}
                            </RecordLink>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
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
    </>
  );
}

function ExaminationForm({
  access,
  patient,
  onCancel,
  onSaved,
}: {
  access: RecordsAccess;
  patient: Patient;
  onCancel: () => void;
  onSaved: (exam: Examination) => void;
}) {
  const mutation = useMutation(access);
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const input: ExamInput = {
      code: String(fields.get("code") ?? "").trim(),
      exam_date: String(fields.get("date") ?? ""),
      modality: String(fields.get("modality") ?? "")
        .trim()
        .toUpperCase(),
      slice_thickness_mm: String(fields.get("thickness") ?? "").trim() || null,
      is_baseline: fields.get("baseline") === "on",
    };
    void mutation.run(
      (signal) =>
        createExamination(access.session.token, patient.id, input, signal),
      onSaved,
      "Le code existe déjà ou ce patient possède un examen de référence.",
    );
  }
  return (
    <Panel className="record-form-panel">
      <div className="panel-heading">
        <div>
          <h2>Nouvel examen</h2>
          <p>Dossier {patient.code}</p>
        </div>
        <Icon name="calendar" className="heading-icon" size={23} />
      </div>
      <form onSubmit={submit}>
        <div className="record-form-grid">
          <div className="field">
            <label htmlFor="exam-code">Code examen</label>
            <input
              id="exam-code"
              name="code"
              required
              maxLength={80}
              pattern="[A-Za-z0-9_\-]+"
              placeholder="P001-E01"
              disabled={mutation.busy}
            />
          </div>
          <div className="field">
            <label htmlFor="exam-date">Date de l’examen</label>
            <input
              id="exam-date"
              name="date"
              type="date"
              required
              disabled={mutation.busy}
            />
          </div>
          <div className="field">
            <label htmlFor="exam-modality">Modalité</label>
            <input
              id="exam-modality"
              name="modality"
              defaultValue="CT"
              maxLength={20}
              pattern="[A-Za-z0-9_\-]+"
              required
              disabled={mutation.busy}
            />
            <p className="field-hint">Ex. CT, MRI, PET-CT.</p>
          </div>
          <div className="field">
            <label htmlFor="exam-thickness">
              Épaisseur de coupe (mm, facultatif)
            </label>
            <input
              id="exam-thickness"
              name="thickness"
              type="number"
              min="0.01"
              max="9999.99"
              step="0.01"
              placeholder="Ex. 5"
              disabled={mutation.busy}
            />
          </div>
        </div>
        <label className="checkbox-field">
          <input type="checkbox" name="baseline" disabled={mutation.busy} />{" "}
          Examen de référence
        </label>
        <FieldError message={mutation.error} />
        <div className="form-actions">
          <Button onClick={onCancel} disabled={mutation.busy}>
            Annuler
          </Button>
          <Button
            type="submit"
            variant="primary"
            icon="plus"
            disabled={mutation.busy}
          >
            {mutation.busy ? "Enregistrement…" : "Créer l’examen"}
          </Button>
        </div>
      </form>
    </Panel>
  );
}

function ExaminationHistory({
  access,
  patient,
  section,
}: {
  access: RecordsAccess;
  patient: Patient;
  section: PatientSection;
}) {
  const token = access.session.token;
  const [offset, setOffset] = useState(0);
  const [creating, setCreating] = useState(false);
  const [created, setCreated] = useState<Examination | null>(null);
  const load = useCallback(
    (signal: AbortSignal) =>
      listExaminations(token, patient.id, offset, signal),
    [token, patient.id, offset],
  );
  const exams = useResource(access, load);
  const canCreate =
    access.session.user.role === "admin" && section !== "documents";

  return (
    <div className="record-section">
      {creating && canCreate && (
        <ExaminationForm
          access={access}
          patient={patient}
          onCancel={() => setCreating(false)}
          onSaved={(exam) => {
            setCreating(false);
            setCreated(exam);
            exams.refresh();
          }}
        />
      )}
      <Panel className="record-list-panel">
        <div className="records-toolbar">
          <div>
            <h2>
              {section === "documents"
                ? "Choisir un examen"
                : "Historique des examens"}
            </h2>
            <p>Chronologie du dossier {patient.code}</p>
          </div>
          {canCreate && (
            <Button
              variant="primary"
              icon="plus"
              onClick={() => setCreating(!creating)}
            >
              {creating ? "Fermer le formulaire" : "Nouvel examen"}
            </Button>
          )}
        </div>
        {created && (
          <div className="record-success" role="status">
            <span>Examen {created.code} enregistré.</span>
            <RecordLink href={documentPath(patient.id, created.id)}>
              Voir les documents
            </RecordLink>
          </div>
        )}
        <ResourceContent state={exams.state} onRetry={exams.refresh}>
          {(rows) => (
            <>
              {rows.length === 0 ? (
                <StateMessage
                  icon="calendar"
                  title="Aucun examen enregistré"
                  action={
                    section === "documents" &&
                    access.session.user.role === "admin" ? (
                      <RecordLink href={`#examinations/${patient.id}`}>
                        Gérer les examens
                      </RecordLink>
                    ) : undefined
                  }
                >
                  Ajoutez un examen au dossier pour y rattacher des comptes
                  rendus.
                </StateMessage>
              ) : (
                <div className="table-scroll">
                  <table className="record-table examination-table">
                    <thead>
                      <tr>
                        <th scope="col">Date et code</th>
                        <th scope="col">Modalité</th>
                        <th scope="col">Épaisseur</th>
                        <th scope="col">Référence</th>
                        <th scope="col">Documents</th>
                      </tr>
                    </thead>
                    <tbody>
                      {rows.slice(0, PAGE_SIZE).map((exam) => (
                        <tr key={exam.id}>
                          <td>
                            <div className="record-identity">
                              <span className="record-icon accent-blue">
                                <Icon name="calendar" size={18} />
                              </span>
                              <div>
                                <strong>{formatDate(exam.exam_date)}</strong>
                                <small>{exam.code}</small>
                              </div>
                            </div>
                          </td>
                          <td data-label="Modalité">{exam.modality}</td>
                          <td data-label="Épaisseur">
                            {exam.slice_thickness_mm === null
                              ? "Non renseignée"
                              : `${exam.slice_thickness_mm} mm`}
                          </td>
                          <td data-label="Référence">
                            {exam.is_baseline ? (
                              <span className="record-badge status-ready">
                                Référence
                              </span>
                            ) : (
                              <span className="record-badge">Suivi</span>
                            )}
                          </td>
                          <td>
                            <RecordLink
                              href={documentPath(patient.id, exam.id)}
                            >
                              Voir les documents
                            </RecordLink>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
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
    </div>
  );
}

export function PatientWorkspace({
  access,
  patientId,
  section,
}: {
  access: RecordsAccess;
  patientId: number;
  section: PatientSection;
}) {
  const token = access.session.token;
  const [editing, setEditing] = useState(false);
  const [saved, setSaved] = useState(false);
  const load = useCallback(
    (signal: AbortSignal) => getPatient(token, patientId, signal),
    [token, patientId],
  );
  const patient = useResource(access, load);
  const data = patient.state.status === "ready" ? patient.state.data : null;
  const title = data
    ? section === "patients"
      ? `Dossier ${data.code}`
      : `${section === "documents" ? "Documents" : "Examens"} · ${data.code}`
    : "Dossier patient";
  return (
    <>
      <PageHeading
        title={title}
        description="Informations du dossier et chronologie des examens."
      >
        <a className="button button-secondary" href={`#${section}`}>
          <Icon name="chevronLeft" size={17} />
          Tous les dossiers
        </a>
      </PageHeading>
      <ResourceContent state={patient.state} onRetry={patient.refresh}>
        {(record) => (
          <>
            <Panel className="patient-summary">
              <div className="patient-summary-main">
                <span className="patient-avatar accent-teal">
                  <Icon name="user" size={29} />
                </span>
                <div>
                  <h2>{record.code}</h2>
                  <span className="record-badge">
                    {record.is_synthetic
                      ? "Patient synthétique"
                      : "Patient non synthétique"}
                  </span>
                </div>
              </div>
              <div className="analysis-actions">
                <RecordLink href={`#analysis/${record.id}`}>
                  Analyses IA
                </RecordLink>
                <RecordLink href={`#recist/${record.id}`}>
                  Suivi RECIST
                </RecordLink>
                <RecordLink href={`#reports/${record.id}`}>
                  Synthèses
                </RecordLink>
              </div>
              <dl className="patient-facts">
                <div>
                  <dt>Contexte oncologique</dt>
                  <dd>{record.cancer_context ?? "Non renseigné"}</dd>
                </div>
                <div>
                  <dt>Dossier créé le</dt>
                  <dd>{formatDate(record.created_at)}</dd>
                </div>
              </dl>
              {section === "patients" &&
              access.session.user.role === "admin" ? (
                <Button
                  icon="edit"
                  onClick={() => {
                    setSaved(false);
                    setEditing(!editing);
                  }}
                >
                  Modifier le contexte
                </Button>
              ) : section !== "patients" ? (
                <RecordLink href={`#patients/${record.id}`}>
                  Dossier patient
                </RecordLink>
              ) : null}
            </Panel>
            {saved && (
              <div className="notice notice-info" role="status">
                Contexte oncologique actualisé.
              </div>
            )}
            {editing &&
              section === "patients" &&
              access.session.user.role === "admin" && (
                <PatientForm
                  patient={record}
                  access={access}
                  onCancel={() => setEditing(false)}
                  onSaved={() => {
                    setEditing(false);
                    setSaved(true);
                    patient.refresh();
                  }}
                />
              )}
            <ExaminationHistory
              access={access}
              patient={record}
              section={section}
            />
          </>
        )}
      </ResourceContent>
    </>
  );
}
