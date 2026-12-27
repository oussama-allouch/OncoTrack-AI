import { useEffect, useState } from "react";
import { AnalysisWorkspace } from "./AnalysisWorkspace";
import { Dashboard } from "./Dashboard";
import { Benchmark } from "./Benchmark";
import { DocumentWorkspace } from "./Documents";
import { PatientDirectory, PatientWorkspace } from "./Patients";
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
import { BackToDashboard, PageHeading, Shell, pageTitles } from "./Shell";
import { parseRoute, type Route } from "./navigation";
import { ReportWorkspace } from "./Reports";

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
  const [route, setRoute] = useState<Route>(() =>
    parseRoute(window.location.hash),
  );
  const { page, patientId, examinationId, documentId, reportId } = route;
  const auth = useAuth();
  const services = useHealth();
  const { theme, toggle } = useTheme();

  useEffect(() => {
    const navigate = () => {
      // The skip link targets the current page's main landmark.
      if (window.location.hash === "#main-content") return;
      setRoute(parseRoute(window.location.hash));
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
      {page === "benchmark" && <Benchmark />}
      {(page === "patients" ||
        page === "examinations" ||
        page === "documents" ||
        page === "analysis" ||
        page === "recist" ||
        page === "reports") &&
        (auth.session ? (
          <ClinicalPage
            key={`${auth.session.token}-${page}-${patientId ?? "list"}-${examinationId ?? ""}-${documentId ?? ""}-${reportId ?? ""}`}
            route={route}
            session={auth.session}
            onExpired={auth.expire}
          />
        ) : (
          <>
            <PageHeading
              title={pageTitles[page]}
              description="Connectez-vous pour accéder aux dossiers de recherche."
            />
            <div className="detail-grid">
              <LoginForm
                onLogin={auth.signIn}
                phase={auth.phase}
                notice={auth.notice}
              />
            </div>
          </>
        ))}
    </Shell>
  );
}

function ClinicalPage({
  route,
  session,
  onExpired,
}: {
  route: Route;
  session: NonNullable<ReturnType<typeof useAuth>["session"]>;
  onExpired: (token: string) => void;
}) {
  const { page, patientId, examinationId, documentId } = route;
  if (
    page !== "patients" &&
    page !== "examinations" &&
    page !== "documents" &&
    page !== "analysis" &&
    page !== "recist" &&
    page !== "reports"
  )
    return null;
  const access = { session, onExpired };
  if (patientId === undefined)
    return <PatientDirectory access={access} section={page} />;
  if (page === "reports")
    return (
      <ReportWorkspace
        access={access}
        patientId={patientId}
        reportId={route.reportId}
      />
    );
  if (page === "analysis" || page === "recist")
    return (
      <AnalysisWorkspace
        access={access}
        patientId={patientId}
        page={page}
        examId={examinationId}
        documentId={documentId}
      />
    );
  if (page === "documents" && examinationId !== undefined)
    return (
      <DocumentWorkspace
        access={access}
        patientId={patientId}
        examinationId={examinationId}
        documentId={documentId}
      />
    );
  return (
    <PatientWorkspace access={access} patientId={patientId} section={page} />
  );
}
