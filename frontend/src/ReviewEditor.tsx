import { useEffect, useRef, useState } from "react";
import { Button, Panel } from "./components";
import {
  FieldError,
  RecordLink,
  useMutation,
  type RecordsAccess,
} from "./records";
import {
  decisions,
  displayNumber,
  highlight,
  lesionLabel,
  methods,
  organLabels,
  sourceSelection,
  type Decision,
  type Evidence,
  type Extraction,
  type History,
  type Lesion,
  type Result,
  type Run,
  type Revision,
  type Span,
} from "./analysis";
import { submitReview } from "./analysisApi";
import { ReportDraftButton } from "./Reports";
import type { DocumentText } from "./api";

const axis = { long: "Grand axe", short: "Petit axe", unknown: "Inconnu" };
const fields: Record<string, string> = {
  patient_id: "Patient",
  exam_date: "Date d’examen",
  new_lesions: "Nouvelles lésions",
  mention: "Mention",
  reported_lesion_id: "Repère",
  organ: "Organe",
  location: "Localisation",
  lesion_type: "Type",
  presence: "Présence",
  current_size_mm: "Mesure actuelle",
  previous_size_mm: "Mesure antérieure",
  current_axis: "Axe actuel",
  previous_axis: "Axe antérieur",
};
type Focus = { index: number | null; field: string };
type Props = {
  patientId: number;
  run: Run;
  original: Result;
  detail: History;
  text: DocumentText;
  access: RecordsAccess;
  revision?: number;
  onRevision: (version?: number) => void;
  onSave: (revision: Revision) => void;
  onDirty: (dirty: boolean) => void;
};

function firstFocus(report: Extraction): Focus {
  const index = report.lesions.length ? 0 : null;
  return { index, field: index === null ? "patient_id" : "mention" };
}

function SourceReader({
  source,
  span,
  label,
  readOnly,
  onAssign,
}: {
  source: DocumentText;
  span?: Span;
  label: string;
  readOnly: boolean;
  onAssign: (span: Span | null) => void;
}) {
  const [pageIndex, setPage] = useState(() =>
    Math.max(
      0,
      source.pages.findIndex((item) => item.page === span?.page),
    ),
  );
  const [selection, setSelection] = useState<Span | null>(null);
  const marked = useRef<HTMLElement>(null);
  const container = useRef<HTMLPreElement>(null);
  const page = source.pages[pageIndex];
  const match = span && highlight(source, span);
  const show = span && span.page === page.page && match;
  useEffect(() => {
    const mark = marked.current;
    const box = container.current;
    if (mark && box) box.scrollTop = mark.offsetTop - box.clientHeight / 3;
  }, [show]);

  function capture() {
    const range = window.getSelection();
    const box = container.current;
    if (
      !range?.rangeCount ||
      !box ||
      !box.contains(range.anchorNode) ||
      !box.contains(range.focusNode)
    )
      return;
    const selected = range.getRangeAt(0);
    const before = selected.cloneRange();
    before.selectNodeContents(box);
    before.setEnd(selected.startContainer, selected.startOffset);
    const offset = before.toString().length;
    setSelection(
      sourceSelection(page, offset, offset + selected.toString().length),
    );
  }
  return (
    <Panel className="ai-source">
      <div className="panel-heading">
        <div>
          <h2>Texte source</h2>
          <p>
            {page.page === null ? "Fichier texte" : "Page " + page.page} ·{" "}
            {page.source === "ocr"
              ? "OCR à vérifier"
              : page.source === "pdf_text"
                ? "Texte du PDF"
                : page.source === "empty"
                  ? "Page vide"
                  : "TXT"}
          </p>
        </div>
        {source.pages.length > 1 && (
          <select
            aria-label="Page source"
            value={pageIndex}
            onChange={(e) => {
              setPage(Number(e.target.value));
              setSelection(null);
            }}
          >
            {source.pages.map((p, i) => (
              <option value={i} key={i}>
                Page {p.page}
              </option>
            ))}
          </select>
        )}
      </div>
      <div className="ai-evidence-label">
        <b>{label}</b> {span ? `· ${span.start}–${span.end}` : "· Sans preuve"}
      </div>
      {span && !match && (
        <p className="ai-warning">Extrait différent de la source normalisée.</p>
      )}
      <pre
        ref={container}
        className="ai-text"
        tabIndex={0}
        onMouseUp={capture}
        onTouchEnd={capture}
        onKeyUp={capture}
      >
        {show ? (
          <>
            {show.before}
            <mark ref={marked}>{show.quote}</mark>
            {show.after}
          </>
        ) : (
          page.text || "Aucun texte sur cette page."
        )}
      </pre>
      {!readOnly && (
        <>
          <p className="ai-hint">
            Sélectionnez le passage exact pour corriger la preuve du champ
            actif.
          </p>
          <div className="analysis-actions">
            <Button
              disabled={!selection}
              onClick={() => {
                onAssign(selection);
                setSelection(null);
              }}
            >
              Associer la sélection
            </Button>
            {span && (
              <Button onClick={() => onAssign(null)}>Détacher la preuve</Button>
            )}
          </div>
        </>
      )}
    </Panel>
  );
}

function EvidenceButtons({
  evidence,
  keys,
  active,
  onFocus,
}: {
  evidence: Evidence;
  keys: string[];
  active: string | null;
  onFocus: (name: string) => void;
}) {
  return (
    <div className="ai-chips">
      {keys.map((name) => (
        <button
          type="button"
          key={name}
          aria-pressed={active === name}
          onClick={() => onFocus(name)}
        >
          {fields[name]} {evidence[name] ? "✓" : "·"}
        </button>
      ))}
    </div>
  );
}

function ValidationPanel({
  result,
  dirty,
}: {
  result: Result;
  dirty: boolean;
}) {
  const { validation, document_context: context } = result;
  const errors = validation.issues.filter(
    (issue) => issue.severity === "error",
  );
  const identity =
    context.patient_id_match === true && context.exam_date_match === true;
  return (
    <div className="ai-validation">
      <div className="analysis-actions">
        <h3>Contrôles de la version enregistrée</h3>
        <span
          className={
            errors.length || !identity ? "ai-tag ai-danger" : "ai-tag ai-warn"
          }
        >
          {errors.length} erreur(s) · {validation.issues.length - errors.length}{" "}
          point(s) à relire
        </span>
      </div>
      {dirty && (
        <p className="ai-warning">
          Modifications locales. Enregistrez un brouillon pour relancer les
          contrôles.
        </p>
      )}
      {!identity && (
        <p className="ai-warning">
          Vérifiez la concordance du patient et de la date avec l’examen. La
          validation est bloquée.
        </p>
      )}
      {validation.issues.length > 0 && (
        <details open={errors.length > 0}>
          <summary>Consulter les alertes et incohérences</summary>
          <ul>
            {validation.issues.map((issue, i) => (
              <li key={i}>
                <strong>
                  {issue.severity === "error" ? "Erreur" : "À relire"} ·{" "}
                  {issue.path}
                </strong>{" "}
                — {issue.message} <code>{issue.code}</code>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

function MeasureFields({
  lesion,
  change,
}: {
  lesion: Lesion;
  change: (patch: Partial<Lesion>) => void;
}) {
  return (
    <div className="ai-fields">
      <label>
        Organe
        <select
          value={lesion.organ}
          onChange={(e) => change({ organ: e.target.value })}
        >
          {Object.entries(organLabels).map(([key, title]) => (
            <option value={key} key={key}>
              {title}
            </option>
          ))}
        </select>
      </label>
      <label>
        Localisation
        <input
          value={lesion.location ?? ""}
          onChange={(e) => change({ location: e.target.value || null })}
        />
      </label>
      <label>
        Type de lésion
        <select
          value={lesion.lesion_type}
          onChange={(e) => change({ lesion_type: e.target.value })}
        >
          <option value="unknown">Inconnu</option>
          <option value="target">Cible</option>
          <option value="non_target">Non cible</option>
        </select>
      </label>
      <label>
        Présence
        <select
          value={lesion.presence}
          onChange={(e) => change({ presence: e.target.value })}
        >
          <option value="unknown">Inconnue</option>
          <option value="present">Présente</option>
          <option value="absent">Absente</option>
          <option value="uncertain">Incertaine</option>
        </select>
      </label>
      {(["current", "previous"] as const).map((period) => {
        const size = `${period}_size_mm` as const;
        const direction = `${period}_axis` as const;
        return (
          <div key={period} className="ai-pair">
            <label>
              {period === "current"
                ? "Mesure actuelle (mm)"
                : "Mesure antérieure (mm)"}
              <input
                type="number"
                min={0}
                step="any"
                placeholder="Inconnue"
                value={lesion[size] ?? ""}
                onChange={(e) =>
                  change({
                    [size]:
                      e.target.value === "" ? null : e.target.valueAsNumber,
                  })
                }
              />
            </label>
            <label>
              {period === "current" ? "Axe actuel" : "Axe antérieur"}
              <select
                value={lesion[direction]}
                onChange={(e) => change({ [direction]: e.target.value })}
              >
                {Object.entries(axis).map(([key, title]) => (
                  <option key={key} value={key}>
                    {title}
                  </option>
                ))}
              </select>
            </label>
          </div>
        );
      })}
      <label>
        Repère du compte rendu
        <input
          value={lesion.reported_lesion_id ?? ""}
          onChange={(e) =>
            change({ reported_lesion_id: e.target.value || null })
          }
        />
      </label>
    </div>
  );
}

export function ReviewEditor({
  access,
  run,
  original,
  detail,
  text,
  revision,
  onRevision,
  onDirty,
  onSave,
  patientId,
}: Props) {
  const current = detail.review;
  const result = current?.result ?? original;
  const [draft, setDraft] = useState(result.extraction);
  const [focus, setFocus] = useState(() => firstFocus(draft));
  const [reason, setReason] = useState("");
  const [decision, setDecision] = useState<Decision>("draft");
  const [ack, setAck] = useState(false);
  const save = useMutation(access);
  const dirty = draft !== result.extraction || !!reason || decision !== "draft";
  useEffect(() => {
    onDirty(dirty);
    return () => onDirty(false);
  }, [dirty, onDirty]);
  const readOnly = revision !== undefined || save.busy;
  const lesion = focus.index === null ? undefined : draft.lesions[focus.index];
  const evidence = lesion?.source_evidence ?? draft.source_evidence;
  const span = evidence[focus.field];
  const first = detail.history[0];
  const invalid =
    save.busy || !reason.trim() || (decision === "validated" && !ack);
  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => {
      event.preventDefault();
      event.returnValue = true;
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  function update(report: Extraction) {
    setDraft(report);
    setAck(false);
    save.clearError();
  }
  function change(patch: Partial<Lesion>) {
    update({
      ...draft,
      lesions: draft.lesions.map((item, i) =>
        i === focus.index ? { ...item, ...patch } : item,
      ),
    });
  }
  function assign(next: Span | null) {
    const spans = { ...evidence };
    if (next) spans[focus.field] = next;
    else delete spans[focus.field];
    if (lesion) change({ source_evidence: spans });
    else update({ ...draft, source_evidence: spans });
  }
  function add() {
    let id = 1;
    while (draft.lesions.some((item) => item.lesion_id === `H${id}`)) id++;
    const item: Lesion = {
      lesion_id: `H${id}`,
      reported_lesion_id: null,
      organ: "unknown",
      location: null,
      lesion_type: "unknown",
      presence: "unknown",
      current_size_mm: null,
      previous_size_mm: null,
      current_axis: "unknown",
      previous_axis: "unknown",
      requires_review: false,
      review_reasons: [],
      source_evidence: {},
    };
    setFocus({ index: draft.lesions.length, field: "mention" });
    update({ ...draft, lesions: [...draft.lesions, item] });
  }
  const originalLesion = original.extraction.lesions.find(
    (item) => item.lesion_id === lesion?.lesion_id,
  );
  return (
    <>
      <Panel>
        <div className="panel-heading">
          <div>
            <h2>Résultat de l’extraction #{run.id}</h2>
            <p>
              {methods[run.method]} · {run.model_name ?? "Méthode locale"} ·{" "}
              {draft.lesions.length} lésion(s)
            </p>
          </div>
          <span className="ai-tag">
            {current ? decisions[current.status] : "En attente de relecture"}
          </span>
        </div>
        {first && (
          <div className="ai-row">
            <label className="ai-field">
              Historique de relecture
              <select
                value={revision ?? ""}
                onChange={(e) => {
                  if (
                    !dirty ||
                    window.confirm("Abandonner les corrections locales ?")
                  )
                    onRevision(
                      e.target.value ? Number(e.target.value) : undefined,
                    );
                }}
              >
                <option value="">Dernière version · #{first.id}</option>
                {detail.history.slice(1).map((row) => (
                  <option key={row.id} value={row.id}>
                    #{row.id} · {decisions[row.status]} ·{" "}
                    {new Date(row.created_at).toLocaleString("fr-FR")}
                  </option>
                ))}
              </select>
            </label>
            {current && (
              <p>
                Relecture #{current.id} · Compte {current.reviewer_id} ·{" "}
                {current.reason}
              </p>
            )}
          </div>
        )}
        <ValidationPanel result={result} dirty={dirty} />
        <details className="ai-audit">
          <summary>Extraction originale et traçabilité</summary>
          <p>
            SHA-256 du document ·{" "}
            <code>{original.validation.document_sha256}</code>
          </p>
          <p>
            SHA-256 du texte normalisé ·{" "}
            <code>{original.validation.normalized_text_sha256}</code>
          </p>
          <p>
            SHA-256 de la version ·{" "}
            <code>{result.validation.extraction_sha256}</code>
          </p>
          {original.knowledge_citations?.map((item) => (
            <p key={item.chunk_id}>
              {item.title} · {item.chunk_id} · {item.url}
            </p>
          ))}
          <pre>{JSON.stringify(original.extraction, null, 2)}</pre>
        </details>
      </Panel>
      <div className="ai-grid">
        <Panel>
          <div className="panel-heading">
            <div>
              <h2>Observations</h2>
              <p>Vérifiez les valeurs et leurs extraits justificatifs.</p>
            </div>
          </div>
          <fieldset disabled={readOnly} className="ai-fields">
            <label>
              Identifiant patient
              <input
                value={draft.patient_id ?? ""}
                onChange={(e) =>
                  update({ ...draft, patient_id: e.target.value || null })
                }
              />
            </label>
            <label>
              Date d’examen
              <input
                type="date"
                value={draft.exam_date ?? ""}
                onChange={(e) =>
                  update({ ...draft, exam_date: e.target.value || null })
                }
              />
            </label>
            <label>
              Nouvelles lésions
              <select
                value={String(draft.new_lesions)}
                onChange={(e) =>
                  update({
                    ...draft,
                    new_lesions:
                      e.target.value === "null"
                        ? null
                        : e.target.value === "true",
                  })
                }
              >
                <option value="null">Inconnu</option>
                <option value="true">Oui</option>
                <option value="false">Non</option>
              </select>
            </label>
          </fieldset>
          <EvidenceButtons
            evidence={draft.source_evidence}
            keys={["patient_id", "exam_date", "new_lesions"]}
            active={lesion ? null : focus.field}
            onFocus={(field) => setFocus({ index: null, field })}
          />
          <div className="ai-list">
            {draft.lesions.map((item, i) => (
              <button
                type="button"
                key={item.lesion_id}
                aria-pressed={focus.index === i}
                onClick={() => setFocus({ index: i, field: "mention" })}
              >
                <span>
                  <strong>
                    {item.lesion_id} · {lesionLabel(item)}
                  </strong>
                  <small>
                    {item.requires_review
                      ? "Relecture signalée"
                      : "Observation extraite"}
                  </small>
                </span>
                <strong>{displayNumber(item.current_size_mm)}</strong>
              </button>
            ))}
          </div>
          {!draft.lesions.length && (
            <p className="ai-warning">
              Aucune lésion extraite. Vérifiez le compte rendu avant de
              conclure.
            </p>
          )}
          {lesion && (
            <>
              <h3>Détail · {lesion.lesion_id}</h3>
              {originalLesion && (
                <p className="ai-hint">
                  Mesure d’origine ·{" "}
                  {displayNumber(originalLesion.current_size_mm)} ·{" "}
                  {axis[originalLesion.current_axis as keyof typeof axis]}
                </p>
              )}
              <fieldset disabled={readOnly}>
                <MeasureFields lesion={lesion} change={change} />
              </fieldset>
              <h3>Passages justificatifs</h3>
              <EvidenceButtons
                keys={Object.keys(fields).slice(3)}
                evidence={evidence}
                active={focus.field}
                onFocus={(field) => setFocus({ ...focus, field })}
              />
              {lesion.review_reasons.length > 0 && (
                <p className="ai-hint">
                  Signaux d’origine · {lesion.review_reasons.join(", ")}
                </p>
              )}
            </>
          )}
          {!readOnly && (
            <div className="analysis-actions">
              <Button onClick={add}>Ajouter une lésion</Button>
              {lesion && (
                <Button
                  onClick={() => {
                    const report = {
                      ...draft,
                      lesions: draft.lesions.filter((item) => item !== lesion),
                    };
                    update(report);
                    setFocus(firstFocus(report));
                  }}
                >
                  Retirer cette lésion
                </Button>
              )}
            </div>
          )}
        </Panel>
        <SourceReader
          key={`${focus.index}-${focus.field}-${span?.start}-${span?.page}`}
          label={fields[focus.field]}
          span={span}
          source={text}
          onAssign={assign}
          readOnly={readOnly}
        />
      </div>
      {revision === undefined ? (
        <Panel>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (invalid) return;
              void save.run(
                (signal) =>
                  submitReview(
                    access.session.token,
                    run.id,
                    first?.id ?? null,
                    draft,
                    decision,
                    reason,
                    signal,
                  ),
                onSave,
                "La version a changé. Rechargez l’historique avant de la corriger.",
                "Vérifiez les valeurs, la date, le patient et les passages cités. Enregistrez un brouillon pour consulter les erreurs.",
              );
            }}
          >
            <div className="panel-heading">
              <div>
                <h2>Décision humaine</h2>
                <p>
                  Chaque enregistrement conserve la version précédente et
                  relance les contrôles.
                </p>
              </div>
            </div>
            <div className="ai-row">
              <label className="ai-field">
                Décision
                <select
                  value={decision}
                  disabled={save.busy}
                  onChange={(e) => {
                    setDecision(e.target.value as Decision);
                    setAck(false);
                  }}
                >
                  {Object.entries(decisions).map(([key, title]) => (
                    <option key={key} value={key}>
                      {title}
                    </option>
                  ))}
                </select>
              </label>
              <label className="ai-field">
                Motif de relecture
                <input
                  required
                  disabled={save.busy}
                  value={reason}
                  maxLength={1000}
                  placeholder="Correction ou justification"
                  onChange={(e) => setReason(e.target.value)}
                />
              </label>
              <Button variant="primary" type="submit" disabled={invalid}>
                {save.busy ? "Enregistrement…" : "Enregistrer la relecture"}
              </Button>
            </div>
            {decision === "validated" && (
              <label className="ai-check">
                <input
                  type="checkbox"
                  checked={ack}
                  disabled={save.busy}
                  onChange={(e) => setAck(e.target.checked)}
                />
                J’ai vérifié les valeurs, leur chronologie, les sources et les
                alertes de ce document synthétique.
              </label>
            )}
            <FieldError message={save.error} />
            {current?.status === "validated" && !dirty && (
              <>
                <RecordLink href={`#recist/${patientId}`}>
                  Ouvrir le suivi RECIST
                </RecordLink>
                <ReportDraftButton
                  access={access}
                  patientId={patientId}
                  selection={{ review_id: current.id }}
                />
              </>
            )}
          </form>
        </Panel>
      ) : (
        <p className="ai-warning">
          Version historique en lecture seule. Revenez à la dernière version
          pour apporter une correction.
        </p>
      )}
    </>
  );
}
