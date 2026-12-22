import type { Statistics } from "./api";
import {
  Button,
  formatTime,
  Icon,
  LoginForm,
  Panel,
  ServicePanel,
  StateMessage,
  type IconName,
} from "./components";
import {
  useStatistics,
  type StatisticsState,
  type useAuth,
  type useHealth,
} from "./hooks";
import { PageHeading } from "./Shell";

const metrics: {
  key: keyof Statistics;
  label: string;
  description: string;
  icon: IconName;
  color: string;
}[] = [
  {
    key: "patients",
    label: "Patients",
    description: "Dossiers enregistrés",
    icon: "patients",
    color: "teal",
  },
  {
    key: "examinations",
    label: "Examens",
    description: "Examens enregistrés",
    icon: "calendar",
    color: "blue",
  },
  {
    key: "documents",
    label: "Documents",
    description: "Sources PDF et TXT",
    icon: "documents",
    color: "amber",
  },
  {
    key: "extractions",
    label: "Extractions",
    description: "Exécutions enregistrées",
    icon: "scan",
    color: "violet",
  },
];

const formatNumber = new Intl.NumberFormat("fr-FR");

function MetricCards({ state }: { state: StatisticsState }) {
  return (
    <div
      className="metrics-grid"
      aria-label="Statistiques du corpus"
      aria-busy={state.status === "loading"}
    >
      {metrics.map((metric) => (
        <article
          className="metric-card"
          key={metric.key}
          data-metric={metric.key}
        >
          <div className="metric-top">
            <span className={`metric-icon accent-${metric.color}`}>
              <Icon name={metric.icon} size={22} />
            </span>
            <h2>{metric.label}</h2>
          </div>
          <div className="metric-value">
            {state.status === "loading" ? (
              <span
                className="skeleton skeleton-number"
                aria-label="Chargement"
              />
            ) : state.status === "ready" ? (
              <span data-testid={`metric-${metric.key}`}>
                {formatNumber.format(state.data[metric.key])}
              </span>
            ) : (
              <span aria-label="Valeur indisponible">—</span>
            )}
          </div>
          <p>{metric.description}</p>
        </article>
      ))}
    </div>
  );
}

function VolumeChart({ data }: { data: Statistics }) {
  const max = Math.max(...metrics.map(({ key }) => data[key]), 1);
  return (
    <div
      className="volume-chart"
      aria-label="Volumes actuels par type de données"
    >
      {metrics.map(({ key, label, color, icon }) => (
        <div className="volume-row" key={key}>
          <div className="volume-label">
            <span>
              <Icon name={icon} size={17} />
              {label}
            </span>
            <strong>{formatNumber.format(data[key])}</strong>
          </div>
          <div className="volume-track" aria-hidden="true">
            <span
              className={`volume-fill fill-${color}`}
              style={{ width: `${(data[key] / max) * 100}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

function VolumePanel({
  state,
  onRetry,
}: {
  state: StatisticsState;
  onRetry: () => void;
}) {
  const empty =
    state.status === "ready" &&
    Object.values(state.data).every((count) => count === 0);
  return (
    <Panel className="volume-panel" aria-labelledby="volume-title">
      <div className="panel-heading">
        <div>
          <h2 id="volume-title">Volume du corpus</h2>
          <p>Décomptes actuels de la base de données</p>
        </div>
        <Icon name="chart" size={23} className="heading-icon" />
      </div>
      {state.status === "loading" ? (
        <div className="loading-state" role="status">
          <span className="spinner" />
          Chargement des statistiques…
          <div className="chart-skeleton" aria-hidden="true">
            <span />
            <span />
            <span />
            <span />
          </div>
        </div>
      ) : state.status === "error" ? (
        <StateMessage
          icon="alert"
          title="Statistiques indisponibles"
          tone="error"
          action={
            <Button icon="refresh" onClick={onRetry}>
              Réessayer
            </Button>
          }
        >
          La base ou l’API ne répond pas correctement. Vous pouvez relancer le
          chargement.
        </StateMessage>
      ) : empty ? (
        <StateMessage
          icon="empty"
          title="Aucune donnée enregistrée"
          action={
            <Button icon="refresh" onClick={onRetry}>
              Actualiser les statistiques
            </Button>
          }
        >
          Les compteurs sont à zéro. Chargez le corpus de démonstration depuis
          le backend pour peupler cet espace.
        </StateMessage>
      ) : state.status === "ready" ? (
        <>
          <VolumeChart data={state.data} />
          <div className="chart-footer">
            <Icon name="clock" size={15} />
            Actualisé à {formatTime(state.checkedAt)} · Source PostgreSQL
          </div>
        </>
      ) : null}
    </Panel>
  );
}

export function Dashboard({
  auth,
  services,
}: {
  auth: ReturnType<typeof useAuth>;
  services: ReturnType<typeof useHealth>;
}) {
  const statistics = useStatistics(auth.session, auth.expire);
  const { state } = statistics;

  function refresh() {
    services.retry();
    statistics.retry();
  }

  return (
    <>
      <PageHeading
        title="Tableau de bord"
        description="Vue d’ensemble de votre espace de recherche oncologique."
      >
        <Button
          icon="refresh"
          onClick={refresh}
          disabled={
            state.status === "loading" || services.health.api === "checking"
          }
        >
          Actualiser
        </Button>
      </PageHeading>
      <div className="research-banner">
        <span className="research-mark">
          <Icon name="shield" size={22} />
        </span>
        <div>
          <strong>Environnement de recherche</strong>
          <p>
            Données synthétiques. Les résultats nécessitent une validation
            humaine.
          </p>
        </div>
      </div>
      <div className="section-heading">
        <h2>Indicateurs clés</h2>
        <span aria-live="polite">
          {state.status === "locked"
            ? "Connexion requise"
            : state.status === "ready"
              ? `Actualisé à ${formatTime(state.checkedAt)}`
              : state.status === "loading"
                ? "Chargement…"
                : "Données indisponibles"}
        </span>
      </div>
      <MetricCards state={state} />
      <div className="dashboard-grid">
        {state.status === "locked" ? (
          <LoginForm
            onLogin={auth.signIn}
            phase={auth.phase}
            notice={auth.notice}
          />
        ) : (
          <VolumePanel state={state} onRetry={statistics.retry} />
        )}
        <ServicePanel
          health={services.health}
          checkedAt={services.checkedAt}
          onRetry={services.retry}
        />
      </div>
    </>
  );
}
