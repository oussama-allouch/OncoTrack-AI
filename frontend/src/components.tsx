import {
  useState,
  type ButtonHTMLAttributes,
  type FormEvent,
  type ReactNode,
} from "react";
import type { Health, ServiceState, User } from "./api";
import type { Notice } from "./hooks";

const paths = {
  dashboard: (
    <>
      <rect x="3" y="3" width="7" height="7" rx="1.4" />
      <rect x="14" y="3" width="7" height="7" rx="1.4" />
      <rect x="3" y="14" width="7" height="7" rx="1.4" />
      <rect x="14" y="14" width="7" height="7" rx="1.4" />
    </>
  ),
  patients: (
    <>
      <path d="M16 21v-2a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v2M16 4a4 4 0 0 1 0 8m5 9v-2a4 4 0 0 0-3-4" />
      <circle cx="9.5" cy="8" r="4" />
    </>
  ),
  calendar: (
    <>
      <rect x="3" y="5" width="18" height="16" rx="2" />
      <path d="M16 3v4M8 3v4M3 10h18m-13 5h2m4 0h2m-8 3h2" />
    </>
  ),
  documents: (
    <>
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8m-8 4h6" />
    </>
  ),
  scan: (
    <>
      <path d="M8 3H5a2 2 0 0 0-2 2v3m13-5h3a2 2 0 0 1 2 2v3M3 16v3a2 2 0 0 0 2 2h3m13-5v3a2 2 0 0 1-2 2h-3M7 12h10M9 8h6m-6 8h6" />
    </>
  ),
  chart: (
    <>
      <path d="M3 3v18h18M7 15l4-5 4 3 5-7" />
      <path d="M17 6h3v3" />
    </>
  ),
  report: (
    <>
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 17v-3m4 3v-5m4 5v-2" />
    </>
  ),
  activity: <path d="M3 12h4l3-7 4 14 3-7h4" />,
  database: (
    <>
      <ellipse cx="12" cy="5" rx="8" ry="3" />
      <path d="M4 5v14a8 3 0 0 0 16 0V5M4 12a8 3 0 0 0 16 0" />
    </>
  ),
  server: (
    <>
      <rect x="3" y="3" width="18" height="7" rx="2" />
      <rect x="3" y="14" width="18" height="7" rx="2" />
      <path d="M7 6.5h.01M7 17.5h.01M12 6.5h5m-5 11h5" />
    </>
  ),
  user: (
    <>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2" />
    </>
  ),
  lock: (
    <>
      <rect x="4" y="10" width="16" height="11" rx="2" />
      <path d="M8 10V7a4 4 0 0 1 8 0v3m-4 4v3" />
    </>
  ),
  shield: (
    <>
      <path d="M12 2 3 6v6c0 5 4 8 9 10 5-2 9-5 9-10V6z" />
      <path d="m8 12 3 3 5-6" />
    </>
  ),
  refresh: (
    <>
      <path d="M20 8a8 8 0 0 0-14-2L3 9m0-5v5h5m-4 7a8 8 0 0 0 14 2l3-3m0 5v-5h-5" />
    </>
  ),
  chevron: <path d="m9 18 6-6-6-6" />,
  chevronLeft: <path d="m15 18-6-6 6-6" />,
  plus: <path d="M12 4v16M4 12h16" />,
  search: (
    <>
      <circle cx="10.5" cy="10.5" r="6.5" />
      <path d="m16 16 5 5" />
    </>
  ),
  edit: (
    <>
      <path d="m13 5 6 6M4 20l4-1 13-13-5-5L3 14z" />
      <path d="M13 21h8" />
    </>
  ),
  upload: (
    <>
      <path d="M12 16V3m-5 5 5-5 5 5M3 15v5a1 1 0 0 0 1 1h16a1 1 0 0 0 1-1v-5" />
    </>
  ),
  download: (
    <>
      <path d="M12 3v13m-5-5 5 5 5-5M3 16v4a1 1 0 0 0 1 1h16a1 1 0 0 0 1-1v-4" />
    </>
  ),
  arrow: <path d="M4 12h16m-6-6 6 6-6 6" />,
  external: (
    <>
      <path d="M14 3h7v7m0-7-9 9" />
      <path d="M10 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-5" />
    </>
  ),
  sun: (
    <>
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4m11.2 11.2L19 19M5 19l1.4-1.4M17.6 6.4 19 5" />
    </>
  ),
  moon: <path d="M20.8 14.5A9 9 0 0 1 9.5 3.2 9 9 0 1 0 20.8 14.5Z" />,
  menu: <path d="M4 6h16M4 12h16M4 18h16" />,
  close: <path d="m6 6 12 12M18 6 6 18" />,
  logout: (
    <>
      <path d="M10 17l5-5-5-5m5 5H3M14 3h5a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-5" />
    </>
  ),
  alert: (
    <>
      <path d="M10.3 3.8 2.6 18a2 2 0 0 0 1.8 3h15.2a2 2 0 0 0 1.8-3L13.7 3.8a2 2 0 0 0-3.4 0Z" />
      <path d="M12 9v4m0 4h.01" />
    </>
  ),
  empty: (
    <>
      <path d="M4 5h16l2 10v4a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-4zM2 15h6l1 3h6l1-3h6" />
    </>
  ),
  clock: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </>
  ),
  eye: (
    <>
      <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7Z" />
      <circle cx="12" cy="12" r="3" />
    </>
  ),
  eyeOff: (
    <>
      <path d="m3 3 18 18M10.6 5.1 12 5c6.4 0 10 7 10 7a17 17 0 0 1-2.5 3.2M6.2 6.2C3.5 8.4 2 12 2 12s3.6 7 10 7a11 11 0 0 0 5.8-1.8M10 10a3 3 0 0 0 4 4" />
    </>
  ),
} satisfies Record<string, ReactNode>;

export type IconName = keyof typeof paths;

export function Icon({
  name,
  size = 20,
  className,
}: {
  name: IconName;
  size?: number;
  className?: string;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className={className}
    >
      {paths[name]}
    </svg>
  );
}

export function Button({
  children,
  variant = "secondary",
  icon,
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary";
  icon?: IconName;
}) {
  return (
    <button
      type="button"
      {...props}
      className={`button button-${variant} ${className}`}
    >
      {icon && <Icon name={icon} size={17} />}
      {children}
    </button>
  );
}

export function Panel({
  children,
  className = "",
  ...props
}: React.HTMLAttributes<HTMLElement>) {
  return (
    <section {...props} className={`panel ${className}`}>
      {children}
    </section>
  );
}

export const serviceLabels: Record<ServiceState, string> = {
  checking: "Vérification…",
  ready: "Opérationnel",
  unavailable: "Indisponible",
  unknown: "Non vérifié",
};

export function Status({ state }: { state: ServiceState }) {
  return (
    <span className={`status status-${state}`}>
      <span className="status-dot" />
      {serviceLabels[state]}
    </span>
  );
}

export function healthSummary(health: Health): {
  state: ServiceState;
  label: string;
} {
  if (health.api === "checking" || health.database === "checking")
    return { state: "checking", label: "Vérification des services" };
  if (health.api === "ready" && health.database === "ready")
    return { state: "ready", label: "Services opérationnels" };
  if (health.api === "unavailable" || health.database === "unavailable")
    return { state: "unavailable", label: "Service indisponible" };
  return { state: "unknown", label: "Vérification incomplète" };
}

export function ServicePanel({
  health,
  checkedAt,
  onRetry,
  detailed = false,
}: {
  health: Health;
  checkedAt: Date | null;
  onRetry: () => void;
  detailed?: boolean;
}) {
  const summary = healthSummary(health);
  return (
    <Panel className="service-panel" aria-labelledby="service-status-title">
      <div className="panel-heading">
        <div>
          <h2 id="service-status-title">État des services</h2>
          <p>Disponibilité de l’environnement local</p>
        </div>
        <Icon name="activity" className="heading-icon" size={22} />
      </div>
      <div className={`service-summary status-${summary.state}`} role="status">
        <span className="status-dot" />
        {summary.label}
      </div>
      <div className="service-list">
        <div className="service-row">
          <div className="service-icon">
            <Icon name="server" />
          </div>
          <div className="service-copy">
            <strong>API FastAPI</strong>
            <span>Serveur d’application</span>
          </div>
          <Status state={health.api} />
        </div>
        <div className="service-row">
          <div className="service-icon">
            <Icon name="database" />
          </div>
          <div className="service-copy">
            <strong>PostgreSQL</strong>
            <span>Base de données</span>
          </div>
          <Status state={health.database} />
        </div>
      </div>
      {detailed && (
        <p className="service-explanation">
          Le contrôle de l’API vérifie la réponse du serveur. Le contrôle
          PostgreSQL exécute une requête de disponibilité via l’API.
        </p>
      )}
      <div className="service-footer">
        <span>
          {checkedAt
            ? `Vérifié à ${formatTime(checkedAt)}`
            : "En attente de vérification"}
        </span>
        <Button
          icon="refresh"
          onClick={onRetry}
          disabled={summary.state === "checking"}
        >
          Vérifier
        </Button>
      </div>
      {!detailed && (
        <a className="text-link" href="#services">
          Détails des services <Icon name="arrow" size={15} />
        </a>
      )}
    </Panel>
  );
}

export function formatTime(date: Date) {
  return new Intl.DateTimeFormat("fr-FR", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  }).format(date);
}

export function roleLabel(user: User) {
  return user.role === "admin" ? "Administrateur" : "Réviseur";
}

export function StateMessage({
  icon,
  title,
  children,
  action,
  tone = "default",
}: {
  icon: IconName;
  title: string;
  children?: ReactNode;
  action?: ReactNode;
  tone?: "default" | "error";
}) {
  return (
    <div
      className={`state-message state-${tone}`}
      role={tone === "error" ? "alert" : "status"}
    >
      <span className="state-icon">
        <Icon name={icon} size={26} />
      </span>
      <h3>{title}</h3>
      {children && <p>{children}</p>}
      {action}
    </div>
  );
}

export function LoginForm({
  onLogin,
  phase,
  notice,
}: {
  onLogin: (username: string, password: string) => Promise<void>;
  phase: "idle" | "login" | "logout";
  notice: Notice | null;
}) {
  const [visible, setVisible] = useState(false);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);
    const password = String(fields.get("password") ?? "");
    void onLogin(String(fields.get("username") ?? ""), password);
    // Clear submitted passwords immediately; authentication keeps only the token.
    const passwordField = form.elements.namedItem("password");
    if (passwordField instanceof HTMLInputElement) passwordField.value = "";
    setVisible(false);
  }

  return (
    <Panel className="login-panel" aria-labelledby="login-title">
      <div className="login-heading">
        <span className="state-icon login-icon">
          <Icon name="lock" size={26} />
        </span>
        <div>
          <h2 id="login-title">Connexion à votre espace</h2>
          <p>
            Utilisez votre compte local pour consulter les statistiques du
            corpus.
          </p>
        </div>
      </div>
      <form onSubmit={submit}>
        <div className="field">
          <label htmlFor="username">Nom d’utilisateur</label>
          <input
            id="username"
            name="username"
            autoComplete="username"
            maxLength={100}
            pattern="[A-Za-z0-9_.\-]+"
            placeholder="Votre identifiant"
            required
            disabled={phase !== "idle"}
          />
        </div>
        <div className="field">
          <label htmlFor="password">Mot de passe</label>
          <div className="password-field">
            <input
              id="password"
              name="password"
              type={visible ? "text" : "password"}
              autoComplete="current-password"
              maxLength={128}
              placeholder="Votre mot de passe"
              required
              disabled={phase !== "idle"}
            />
            <button
              type="button"
              className="reveal-button"
              aria-label={
                visible ? "Masquer le mot de passe" : "Afficher le mot de passe"
              }
              aria-pressed={visible}
              onClick={() => setVisible(!visible)}
              disabled={phase !== "idle"}
            >
              <Icon name={visible ? "eyeOff" : "eye"} size={19} />
            </button>
          </div>
        </div>
        {notice && (
          <div
            className={`notice notice-${notice.tone}`}
            role={notice.tone === "error" ? "alert" : "status"}
          >
            {notice.message}
          </div>
        )}
        <Button
          variant="primary"
          type="submit"
          disabled={phase !== "idle"}
          className="login-submit"
          icon="lock"
        >
          {phase === "login"
            ? "Connexion en cours…"
            : phase === "logout"
              ? "Déconnexion en cours…"
              : "Se connecter"}
        </Button>
      </form>
      <p className="login-footnote">
        <Icon name="shield" size={16} /> Comptes provisionnés dans l’API locale.
        Session limitée à une heure.
      </p>
    </Panel>
  );
}
