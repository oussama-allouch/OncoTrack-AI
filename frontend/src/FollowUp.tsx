import { useCallback, useState } from "react";
import { Button, Panel } from "./components";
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
  chartSegments,
  displayNumber,
  hasDuplicateLinks,
  lesionLabel,
  methods,
  targetLinks,
  type Assessment,
  type Links,
  type Observation,
  type Timeline,
  type Visit,
  type Workspace,
} from "./analysis";
import { evaluateTargets, reviewedTimeline } from "./analysisApi";
import { ReportDraftButton } from "./Reports";

function optionsFor(visit: Visit) {
  return visit.documents.flatMap((doc) =>
    doc.runs.flatMap((run) =>
      run.review?.status === "validated"
        ? [
            {
              id: run.review.id,
              label: `${doc.filename} · ${methods[run.method]} · #${run.review.id}`,
            },
          ]
        : [],
    ),
  );
}
type Selection = { exam: Visit; id: number };
export function FollowUp({
  data,
  access,
  refresh,
}: {
  data: Workspace;
  access: RecordsAccess;
  refresh: () => void;
}) {
  const [chosen, setChosen] = useState<Record<number, number>>({});
  const [selection, setSelection] = useState<Selection[]>();
  const visits = data.examinations;
  const selected = visits.flatMap((exam) =>
    chosen[exam.id] ? [{ exam, id: chosen[exam.id] }] : [],
  );
  const eligible = visits.filter((visit) => optionsFor(visit).length > 0);
  const duplicates =
    new Set(selected.map((row) => row.exam.exam_date)).size !== selected.length;
  return (
    <>
      <Panel>
        <div className="panel-heading">
          <div>
            <h2>Chronologie des examens</h2>
            <p>
              {eligible.length} sur {visits.length} avec une extraction validée
              · Une version par date
            </p>
          </div>
          <Button icon="refresh" onClick={refresh}>
            Actualiser
          </Button>
        </div>
        {visits.map((exam) => {
          const options = optionsFor(exam);
          return (
            <div className="ai-row ai-visit" key={exam.id}>
              <div>
                <strong>
                  {formatDate(exam.exam_date)} · {exam.modality}
                </strong>{" "}
                {exam.is_baseline && <span className="ai-tag">Référence</span>}
                <p>
                  {exam.code} · Coupe {displayNumber(exam.slice_thickness_mm)}
                </p>
              </div>
              {options.length ? (
                <select
                  aria-label={`Version du ${exam.exam_date}`}
                  value={chosen[exam.id] ?? ""}
                  onChange={(e) => {
                    setSelection(undefined);
                    setChosen({ ...chosen, [exam.id]: Number(e.target.value) });
                  }}
                >
                  <option value="">Choisir une relecture</option>
                  {options.map((option) => (
                    <option key={option.id} value={option.id}>
                      {option.label}
                    </option>
                  ))}
                </select>
              ) : (
                <span className="ai-tag ai-warn">Validation requise</span>
              )}
              <RecordLink href={`#analysis/${data.patient_id}/${exam.id}`}>
                Revoir les sources
              </RecordLink>
            </div>
          );
        })}
        {!visits.length && (
          <p>
            Commencez par enregistrer un examen de référence et ses documents.
          </p>
        )}
        {!eligible.length && (
          <p className="ai-warning">
            Pour afficher les courbes, relisez et validez une extraction dans
            Analyses IA.
          </p>
        )}
        {duplicates && (
          <p className="ai-warning">
            Plusieurs examens le même jour nécessitent une réconciliation.
          </p>
        )}
        <div className="analysis-actions">
          <RecordLink href={`#analysis/${data.patient_id}`}>
            Analyses IA
          </RecordLink>
          <Button
            variant="primary"
            icon="chart"
            disabled={!selected.length || duplicates || selected.length > 100}
            onClick={() => setSelection(selected)}
          >
            Afficher le suivi
          </Button>
        </div>
      </Panel>
      {selection && (
        <TimelineLoader
          key={selection.map((row) => row.id).join("-")}
          patientId={data.patient_id}
          selection={selection}
          access={access}
        />
      )}
    </>
  );
}

function TimelineLoader({
  patientId,
  selection,
  access,
}: {
  patientId: number;
  selection: Selection[];
  access: RecordsAccess;
}) {
  const token = access.session.token;
  const load = useCallback(
    (signal: AbortSignal) =>
      reviewedTimeline(
        token,
        patientId,
        selection.map((row) => row.id),
        signal,
      ),
    [token, patientId, selection],
  );
  const timeline = useResource(
    access,
    load,
    "Une relecture a changé. Actualisez le dossier et vérifiez les dates et le patient.",
  );
  return (
    <ResourceContent state={timeline.state} onRetry={timeline.refresh}>
      {(data) => (
        <TargetReview
          access={access}
          patientId={patientId}
          selection={selection}
          data={data}
        />
      )}
    </ResourceContent>
  );
}

const palette = [
  "var(--primary)",
  "var(--blue-ink)",
  "var(--violet-ink)",
  "var(--amber-ink)",
  "var(--danger)",
];
type Series = { label: string; values: (number | null)[] };
function MeasurementChart({
  series,
  dates,
  title,
}: {
  series: Series[];
  dates: string[];
  title: string;
}) {
  const max = series.reduce(
    (high, row) =>
      row.values.reduce<number>((m, v) => Math.max(m, v ?? 0), high),
    1,
  );
  const upper = Math.ceil(max / 5) * 5;
  const x = (i: number) =>
    dates.length < 2 ? 280 : 47 + (i * 476) / (dates.length - 1);
  const y = (n: number) => 176 - (n / upper) * 152;
  return (
    <div className="ai-plot">
      <h3>{title}</h3>
      <div
        className="ai-overflow"
        role="region"
        aria-label={title}
        tabIndex={0}
      >
        <svg
          className="ai-chart"
          role="img"
          aria-label={title + " en millimètres, valeurs dans le tableau"}
          viewBox="0 0 570 220"
          style={{ minWidth: Math.max(420, dates.length * 102) }}
        >
          {[0, 0.25, 0.5, 0.75, 1].map((n) => (
            <g key={n}>
              <line
                x1={44}
                x2={538}
                y1={y(n * upper)}
                y2={y(n * upper)}
                stroke="var(--line)"
              />
              <text textAnchor="end" x={37} y={y(n * upper) + 4}>
                {n * upper}
              </text>
            </g>
          ))}
          {dates.map((date, index) => (
            <text key={date} x={x(index)} y="204" textAnchor="middle">
              {date.split("-").reverse().join("/")}
            </text>
          ))}
          {series.map((row, index) => (
            <g key={row.label} stroke={palette[index % palette.length]}>
              {chartSegments(row.values).map((segment, k) => (
                <g key={k}>
                  <polyline
                    points={segment
                      .map((p) => [x(p.index), y(p.value)].join(","))
                      .join(" ")}
                    fill="none"
                    strokeWidth="2.7"
                    strokeDasharray={index % 2 ? "6 3" : undefined}
                  />
                  {segment.map((p) => (
                    <circle
                      key={p.index}
                      cx={x(p.index)}
                      cy={y(p.value)}
                      r={4}
                      strokeWidth={2.6}
                      fill="var(--surface)"
                    >
                      <title>
                        {row.label} · {dates[p.index]} ·{" "}
                        {displayNumber(p.value)}
                      </title>
                    </circle>
                  ))}
                </g>
              ))}
            </g>
          ))}
        </svg>
        <table className="ai-table">
          <thead>
            <tr>
              <th>Mesure</th>
              {dates.map((date) => (
                <th key={date}>{formatDate(date)}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {series.map((row, i) => (
              <tr key={row.label}>
                <th scope="row">
                  <i style={{ background: palette[i % palette.length] }} />
                  {row.label}
                </th>
                {row.values.map((value, j) => (
                  <td key={j}>{displayNumber(value)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="ai-hint">
        — Mesure indisponible · Les interruptions de courbe conservent les
        lacunes.
      </p>
    </div>
  );
}

function ProposedTracks({ data }: { data: Timeline }) {
  const series = data.tracks.map((track) => ({
    label: track.track_id,
    values: data.timeline.map(
      (visit) =>
        visit.observations.find((item) => item.track_id === track.track_id)
          ?.lesion.current_size_mm ?? null,
    ),
  }));
  return (
    <Panel>
      <div className="panel-heading">
        <div>
          <h2>Évolution des lésions</h2>
          <p>Associations proposées par le suivi longitudinal · À confirmer</p>
        </div>
        <span className="ai-tag">{series.length} trajectoire(s)</span>
      </div>
      {series.length ? (
        <MeasurementChart
          title="Diamètres observés · mm"
          series={series}
          dates={data.timeline.map((visit) => visit.exam_date)}
        />
      ) : (
        <p className="ai-warning">Aucune trajectoire exploitable.</p>
      )}
      <details open>
        <summary>Correspondances et incertitudes</summary>
        {data.timeline.map((visit) => (
          <div className="ai-visit" key={visit.document_id}>
            <h3>
              {formatDate(visit.exam_date)} · {visit.document_id}
            </h3>
            {visit.observations.map((item) => (
              <div className="ai-row" key={item.lesion.lesion_id}>
                <strong>
                  {item.track_id ?? "Ambiguë"} · {lesionLabel(item.lesion)}
                </strong>
                <span>
                  {displayNumber(item.lesion.current_size_mm)} ·{" "}
                  {item.status === "matched"
                    ? "Association proposée"
                    : item.status === "first_observation"
                      ? "Première observation"
                      : "À résoudre"}
                </span>
                {item.candidate_track_ids.length > 0 && !item.track_id && (
                  <span className="ai-warning">
                    Possibilités · {item.candidate_track_ids.join(", ")}
                  </span>
                )}
              </div>
            ))}
            {visit.unresolved_track_ids.length > 0 && (
              <p className="ai-warning">
                Liens ambigus · {visit.unresolved_track_ids.join(", ")}
              </p>
            )}
            {visit.not_observed_track_ids.length > 0 && (
              <p className="ai-warning">
                Sans observation · {visit.not_observed_track_ids.join(", ")}
              </p>
            )}
            {visit.new_lesions !== false && (
              <p className="ai-warning">
                {visit.new_lesions
                  ? "Nouvelles lésions signalées"
                  : "Nouvelles lésions indéterminées"}{" "}
                · Relecture distincte requise
              </p>
            )}
          </div>
        ))}
      </details>
    </Panel>
  );
}

function TargetReview({
  data,
  selection,
  access,
  patientId,
}: {
  data: Timeline;
  selection: Selection[];
  access: RecordsAccess;
  patientId: number;
}) {
  const [links, setLinks] = useState<Links>({});
  const [confirmed, setConfirmed] = useState(false);
  const [assessment, setAssessment] = useState<Assessment>();
  const evaluation = useMutation(access);
  const baseline = data.timeline[0];
  const count = Object.keys(links).length;
  const duplicate = hasDuplicateLinks(links);
  const eligible = selection[0].exam.is_baseline && selection.length >= 2;
  function revise(next: Links) {
    setLinks(next);
    setConfirmed(false);
    setAssessment(undefined);
    evaluation.clearError();
  }
  function toggle(item: Observation) {
    const key = item.lesion.lesion_id;
    const next = { ...links };
    if (Object.hasOwn(next, key)) delete next[key];
    else next[key] = targetLinks(data, item);
    revise(next);
  }
  return (
    <>
      <ProposedTracks data={data} />
      <Panel>
        <div className="panel-heading">
          <div>
            <h2>Cibles et correspondances</h2>
            <p>
              Confirmez les associations proposées ou choisissez manuellement
              une observation par examen.
            </p>
          </div>
          <span className="ai-tag">{count} / 5 cibles</span>
        </div>
        <p className="ai-hint">
          Pour inclure une observation signalée comme non cible, réconciliez son
          type avec le texte source dans Analyses IA.
        </p>
        {!eligible ? (
          <p className="ai-warning">
            Incluez l’examen de référence du dossier et au moins un contrôle
            ultérieur pour calculer RECIST.
          </p>
        ) : (
          <>
            <fieldset disabled={evaluation.busy}>
              {baseline.observations.map((item) => {
                const lesion = item.lesion;
                const key = lesion.lesion_id;
                const chosen = Object.hasOwn(links, key);
                return (
                  <div className="ai-target" key={key}>
                    <label className="ai-check">
                      <input
                        type="checkbox"
                        checked={chosen}
                        disabled={
                          !chosen &&
                          (count >= 5 || lesion.lesion_type === "non_target")
                        }
                        onChange={() => toggle(item)}
                      />
                      <strong>
                        {key} · {lesionLabel(lesion)} ·{" "}
                        {displayNumber(lesion.current_size_mm)}
                      </strong>
                    </label>
                    {chosen && (
                      <div className="ai-fields">
                        {data.timeline.slice(1).map((visit, i) => (
                          <label key={visit.document_id}>
                            {formatDate(visit.exam_date)}
                            <select
                              value={links[key][i + 1] ?? ""}
                              onChange={(e) =>
                                revise({
                                  ...links,
                                  [key]: links[key].map((value, j) =>
                                    j === i + 1
                                      ? e.target.value || null
                                      : value,
                                  ),
                                })
                              }
                            >
                              <option value="">Sans correspondance</option>
                              {visit.observations
                                .filter(
                                  (obs) => obs.lesion.organ === lesion.organ,
                                )
                                .map((obs) => (
                                  <option
                                    key={obs.lesion.lesion_id}
                                    value={obs.lesion.lesion_id}
                                  >
                                    {obs.lesion.lesion_id} ·{" "}
                                    {lesionLabel(obs.lesion)} ·{" "}
                                    {displayNumber(obs.lesion.current_size_mm)}
                                  </option>
                                ))}
                            </select>
                          </label>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
              {duplicate && (
                <p className="ai-warning">
                  Une observation est associée à plusieurs cibles.
                </p>
              )}
              <label className="ai-check">
                <input
                  type="checkbox"
                  checked={confirmed}
                  disabled={duplicate || !count}
                  onChange={(e) => {
                    setConfirmed(e.target.checked);
                    setAssessment(undefined);
                  }}
                />
                Je confirme la sélection des cibles, les correspondances, la
                comparabilité des acquisitions et la prise en compte de tous les
                examens intermédiaires.
              </label>
            </fieldset>
            <Button
              variant="primary"
              disabled={!count || !confirmed || duplicate || evaluation.busy}
              onClick={() => {
                setAssessment(undefined);
                void evaluation.run(
                  (signal) =>
                    evaluateTargets(
                      access.session.token,
                      patientId,
                      selection.map((row) => row.id),
                      links,
                      confirmed,
                      signal,
                    ),
                  setAssessment,
                  "Vérifiez que toutes les visites intermédiaires sont incluses et que les relectures sont encore valides.",
                  "Vérifiez la référence, la précision des mesures et les correspondances sélectionnées.",
                );
              }}
            >
              {evaluation.busy ? "Calcul en cours…" : "Calculer RECIST"}
            </Button>
            <FieldError message={evaluation.error} />
          </>
        )}
      </Panel>
      {assessment && (
        <>
          <TargetResult
            result={assessment}
            visits={selection.map((row) => row.exam)}
          />
          <ReportDraftButton
            access={access}
            patientId={patientId}
            selection={{
              review_ids: selection.map((row) => row.id),
              targets: links,
              confirmed: true,
            }}
          />
        </>
      )}
    </>
  );
}

const rules: Record<string, string> = {
  not_evaluable: "Données insuffisantes ou non comparables",
  all_targets_normal_or_absent:
    "Toutes les cibles sont normalisées ou absentes",
  nadir_increase_at_least_20_percent_and_5_mm:
    "Hausse d’au moins 20 % et 5 mm depuis le nadir",
  baseline_decrease_at_least_30_percent:
    "Baisse d’au moins 30 % depuis la référence",
  evaluable_without_cr_pd_pr:
    "Mesures exploitables sans critère de CR, PD ou PR",
};
const categories = {
  CR: "Réponse complète",
  PR: "Réponse partielle",
  SD: "Stabilité",
  PD: "Progression",
  NE: "Non évaluable",
};
function TargetResult({
  result,
  visits,
}: {
  result: Assessment;
  visits: Visit[];
}) {
  const values = visits.map((exam) => {
    const value = result.comparison_sums.find(
      (row) => row.examination_id === exam.code,
    )?.sum_mm;
    return value == null ? null : Number(value);
  });
  return (
    <Panel className="ai-outcome" aria-live="polite">
      <div className="panel-heading">
        <div>
          <h2>RECIST 1.1 · Lésions cibles</h2>
          <p>
            Calcul expérimental sur données synthétiques · Relecture humaine en
            attente
          </p>
        </div>
        <span className="ai-tag ai-warn">
          {result.category} · {categories[result.category]}
        </span>
      </div>
      <div className="ai-totals">
        {[
          ["Référence", displayNumber(result.baseline_sum_mm), visits[0].code],
          [
            "Nadir antérieur",
            displayNumber(result.nadir_sum_mm),
            result.nadir_examination_id ?? "Inconnu",
          ],
          [
            "Examen actuel",
            displayNumber(result.current_sum_mm),
            visits.at(-1)?.code,
          ],
          [
            "Depuis la référence",
            displayNumber(result.baseline_change_pct, "%"),
            "Variation relative",
          ],
          [
            "Depuis le nadir",
            displayNumber(result.nadir_change_pct, "%"),
            displayNumber(result.nadir_change_mm),
          ],
        ].map(([label, value, detail]) => (
          <div key={label}>
            <span>{label}</span>
            <strong>{value}</strong>
            <small>{detail}</small>
          </div>
        ))}
      </div>
      <p>Règle appliquée · {rules[result.rule] ?? result.rule}</p>
      <p>
        Nouvelles lésions ·{" "}
        {result.new_lesions === null
          ? "Statut inconnu"
          : result.new_lesions
            ? "Signalées"
            : "Aucune signalée"}
      </p>
      {[...result.blocking_reasons, ...result.warnings].map((issue, i) => (
        <div key={i} className="ai-warning">
          <strong>
            {issue.examination_id} {issue.lesion_id} · {issue.code}
          </strong>
          <p>{issue.message}</p>
        </div>
      ))}
      {values.some((value) => value !== null) && (
        <MeasurementChart
          series={[{ label: "Somme", values }]}
          dates={visits.map((exam) => exam.exam_date)}
          title="Somme des diamètres cibles · mm"
        />
      )}
      <p className="ai-hint">
        L’évaluation porte uniquement sur les cibles. Les nouvelles lésions et
        les autres observations nécessitent une analyse distincte. Toute
        interprétation reste à vérifier.
      </p>
    </Panel>
  );
}
