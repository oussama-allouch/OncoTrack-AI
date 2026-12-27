import { useState } from "react";
import { Panel, StateMessage } from "./components";
import { PageHeading } from "./Shell";
import "./benchmark.css";

const methods = [
  ["regex", "Regex"],
  ["ner", "spaCy NER"],
  ["llm", "LLM"],
  ["llm_rag", "LLM + RAG"],
] as const;
type Method = (typeof methods)[number][0];
type Fraction = { count: number; total: number; rate: number | null };
type Measurements = {
  exact: Fraction;
  missing: Fraction;
  paired_count: number;
  mae_mm: number | null;
};
type MethodResult = {
  schema_valid: Fraction;
  lesion_mentions: { f1: number | null };
  measurements: {
    current_size_mm: Measurements;
    previous_size_mm: Measurements;
  };
  missing_facts: Fraction;
  unsupported_facts: Fraction;
  timing_seconds: { mean: number; median: number };
  failures: Record<string, number>;
};
type BenchmarkResults = {
  dataset: {
    patients: number;
    reports: number;
    dataset_seed: number;
    template_counts: Record<string, number>;
  };
  methods: Record<Method, MethodResult>;
  paired_rag_comparison: { improved: number; tied: number; worsened: number };
};

const fixtures = import.meta.glob<BenchmarkResults>(
  "./benchmark-results.json",
  { eager: true, import: "default" },
);
const results = fixtures["./benchmark-results.json"];

const metrics = [
  {
    label: "Mesures actuelles exactes",
    get: (row: MethodResult) => row.measurements.current_size_mm.exact.rate,
  },
  {
    label: "Mesures antérieures exactes",
    get: (row: MethodResult) => row.measurements.previous_size_mm.exact.rate,
  },
  {
    label: "F1 des mentions lésionnelles",
    get: (row: MethodResult) => row.lesion_mentions.f1,
  },
  {
    label: "Sorties conformes",
    get: (row: MethodResult) => row.schema_valid.rate,
  },
];
const fr = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 2 });
const percent = (value: number | null) =>
  value === null ? "—" : `${fr.format(value * 100)} %`;
const duration = (seconds: number) =>
  seconds < 1 ? `${fr.format(seconds * 1000)} ms` : `${fr.format(seconds)} s`;

const failures: Record<string, string> = {
  wrong_source_page: "Mauvaise page",
  unresolved_quote: "Citation introuvable ou ambiguë",
  measurement_quote_mismatch: "Mesure en désaccord avec la citation",
  invalid_llm_schema: "Schéma LLM invalide",
  timeout: "Délai dépassé",
  incomplete_llm_answer: "Réponse LLM incomplète",
  invalid_output_schema: "Sortie finale invalide",
  server_error: "Erreur du serveur local",
  llm_extraction_error: "Autre échec d’extraction",
};

function Value({ measure }: { measure: Fraction }) {
  return (
    <>
      {percent(measure.rate)}{" "}
      <span className="benchmark-count">
        ({measure.count}/{measure.total})
      </span>
    </>
  );
}

function Comparison({ data }: { data: BenchmarkResults }) {
  const [index, setIndex] = useState(0);
  const metric = metrics[index];
  return (
    <Panel>
      <div className="panel-heading benchmark-heading">
        <div>
          <h2>Comparaison des méthodes</h2>
          <p>
            Les dénominateurs incluent les rapports dont l’extraction a échoué.
          </p>
        </div>
        <label className="benchmark-picker">
          Indicateur
          <select
            value={index}
            onChange={(event) => setIndex(Number(event.target.value))}
          >
            {metrics.map((item, i) => (
              <option value={i} key={item.label}>
                {item.label}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="benchmark-chart" aria-label={metric.label}>
        {methods.map(([key, label]) => {
          const value = metric.get(data.methods[key]);
          return (
            <div className="benchmark-bar-row" key={key}>
              <strong>{label}</strong>
              <div className="benchmark-track" aria-hidden="true">
                <div
                  className={`benchmark-bar benchmark-${key}`}
                  style={{ width: `${(value ?? 0) * 100}%` }}
                />
              </div>
              <span>{percent(value)}</span>
            </div>
          );
        })}
      </div>
    </Panel>
  );
}

export function Benchmark() {
  return (
    <>
      <PageHeading
        title="Benchmark"
        description="Extraction sur la partition de test synthétique."
      />
      {results ? (
        <div className="benchmark-layout">
          <Panel className="benchmark-scope">
            <div>
              <span>Rapports testés</span>
              <strong>{results.dataset.reports}</strong>
            </div>
            <div>
              <span>Patients fictifs</span>
              <strong>{results.dataset.patients}</strong>
            </div>
            <div>
              <span>Gabarits réservés</span>
              <strong>
                {Object.keys(results.dataset.template_counts).length}
              </strong>
            </div>
            <p>
              Les quatre méthodes utilisent le même texte normalisé de
              référence. La mesure du temps porte sur l’extraction, avec deux
              requêtes simultanées pour le LLM.
            </p>
          </Panel>
          <Comparison data={results} />
          <Panel>
            <div className="panel-heading">
              <div>
                <h2>Résultats détaillés</h2>
                <p>
                  Les valeurs exactes sont appariées à la lésion et au rôle
                  temporel annotés.
                </p>
              </div>
            </div>
            <div
              className="benchmark-scroll"
              role="region"
              tabIndex={0}
              aria-label="Résultats détaillés"
            >
              <table className="benchmark-table">
                <thead>
                  <tr>
                    <th scope="col">Méthode</th>
                    <th scope="col">Sorties conformes</th>
                    <th scope="col">F1 mentions</th>
                    <th scope="col">Mesures actuelles</th>
                    <th scope="col">Mesures antérieures</th>
                    <th scope="col">Faits manquants</th>
                    <th scope="col">Faits signalés sans preuve</th>
                    <th scope="col">Temps médian</th>
                  </tr>
                </thead>
                <tbody>
                  {methods.map(([key, label]) => {
                    const row = results.methods[key];
                    return (
                      <tr key={key}>
                        <th scope="row">{label}</th>
                        <td>
                          <Value measure={row.schema_valid} />
                        </td>
                        <td>{percent(row.lesion_mentions.f1)}</td>
                        <td>
                          <Value
                            measure={row.measurements.current_size_mm.exact}
                          />
                        </td>
                        <td>
                          <Value
                            measure={row.measurements.previous_size_mm.exact}
                          />
                        </td>
                        <td>
                          <Value measure={row.missing_facts} />
                        </td>
                        <td>
                          <Value measure={row.unsupported_facts} />
                        </td>
                        <td>{duration(row.timing_seconds.median)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </Panel>
          <Panel>
            <div className="panel-heading">
              <div>
                <h2>Erreurs d’extraction</h2>
                <p>Rapports sans sortie exploitable, par cause observée.</p>
              </div>
            </div>
            <div className="benchmark-errors">
              {methods.map(([key, label]) => {
                const errors = Object.entries(results.methods[key].failures);
                return (
                  <div key={key}>
                    <h3>{label}</h3>
                    {errors.length ? (
                      <ul>
                        {errors.map(([code, count]) => (
                          <li key={code}>
                            <span>{failures[code] ?? code}</span>
                            <b>{count}</b>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p>Aucun échec de sortie.</p>
                    )}
                  </div>
                );
              })}
            </div>
            <p className="benchmark-note">
              <strong>LLM + RAG et LLM seul.</strong> Pour les mesures actuelles
              exactes, le RAG améliore {results.paired_rag_comparison.improved}{" "}
              rapport(s), dégrade {results.paired_rag_comparison.worsened}{" "}
              rapport(s) et obtient le même score sur{" "}
              {results.paired_rag_comparison.tied}.
            </p>
            <p className="benchmark-note">
              Résultats descriptifs sur des rapports synthétiques. La qualité de
              lecture OCR et la validité clinique demandent des évaluations
              distinctes.
            </p>
          </Panel>
        </div>
      ) : (
        <Panel>
          <StateMessage icon="chart" title="Résultats indisponibles">
            Le fichier produit par le benchmark est requis pour afficher les
            mesures.
          </StateMessage>
        </Panel>
      )}
    </>
  );
}
