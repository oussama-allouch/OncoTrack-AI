import { useEffect, useState } from "react";
import { Dashboard } from "./Dashboard";
import {
  Button,
  LoginForm,
  Panel,
  Icon,
  roleLabel,
  ServicePanel,
  formatTime,
} from "./components";
import { useAuth, useHealth, useTheme } from "./hooks";
import { BackToDashboard, PageHeading, Shell, type Page } from "./Shell";

function currentPage(): Page {
  const hash = window.location.hash.slice(1);
  return hash === "services" || hash === "account" ? hash : "dashboard";
}

function Account({ auth }: { auth: ReturnType<typeof useAuth> }) {
  return (
    <>
      <PageHeading
        title="Mon compte"
        description="Gestion de votre session locale."
      >
        <BackToDashboard />
      </PageHeading>
      <div className="detail-grid">
        {auth.session ? (
          <Panel className="account-panel">
            <div className="account-profile">
              <span className="avatar avatar-large">
                {auth.session.user.username.slice(0, 2).toUpperCase()}
              </span>
              <div>
                <h2>{auth.session.user.username}</h2>
                <p>{roleLabel(auth.session.user)}</p>
              </div>
            </div>
            <dl className="account-details">
              <div>
                <dt>Rôle</dt>
                <dd>{roleLabel(auth.session.user)}</dd>
              </div>
              <div>
                <dt>Expiration de la session</dt>
                <dd>{formatTime(new Date(auth.session.expiresAt))}</dd>
              </div>
            </dl>
            <Button icon="logout" onClick={() => void auth.signOut()}>
              Se déconnecter
            </Button>
          </Panel>
        ) : (
          <LoginForm
            onLogin={auth.signIn}
            phase={auth.phase}
            notice={auth.notice}
          />
        )}
        <Panel className="info-panel">
          <Icon name="shield" size={26} className="info-icon" />
          <h2>Accès local</h2>
          <p>
            Les comptes sont créés par l’administrateur du backend. Les
            statistiques et analyses nécessitent une session active.
          </p>
          <p>
            Le jeton de session est conservé uniquement en mémoire dans cette
            page.
          </p>
        </Panel>
      </div>
    </>
  );
}

function Services({ services }: { services: ReturnType<typeof useHealth> }) {
  return (
    <>
      <PageHeading
        title="État des services"
        description="Contrôlez la disponibilité du serveur et de la base PostgreSQL."
      >
        <BackToDashboard />
      </PageHeading>
      <div className="detail-grid">
        <ServicePanel
          health={services.health}
          checkedAt={services.checkedAt}
          onRetry={services.retry}
          detailed
        />
        <Panel className="info-panel">
          <Icon name="server" size={26} className="info-icon" />
          <h2>Interface de l’API</h2>
          <p>
            Consultez les contrats HTTP et les opérations disponibles dans
            Swagger.
          </p>
          <a
            className="button button-secondary"
            href="/docs"
            target="_blank"
            rel="noreferrer"
          >
            Documentation API <Icon name="external" size={16} />
          </a>
        </Panel>
      </div>
    </>
  );
}

export default function App() {
  const [page, setPage] = useState<Page>(currentPage);
  const auth = useAuth();
  const services = useHealth();
  const { theme, toggle } = useTheme();

  useEffect(() => {
    const navigate = () => {
      // The skip link targets the current page's main landmark.
      if (window.location.hash === "#main-content") return;
      setPage(currentPage());
      window.scrollTo({ top: 0 });
    };
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, []);

  return (
    <Shell
      page={page}
      session={auth.session}
      health={services.health}
      theme={theme}
      onTheme={toggle}
      onLogout={() => void auth.signOut()}
    >
      {page === "dashboard" && (
        <Dashboard
          key={auth.session?.token ?? "guest"}
          auth={auth}
          services={services}
        />
      )}
      {page === "services" && <Services services={services} />}
      {page === "account" && <Account auth={auth} />}
    </Shell>
  );
}
