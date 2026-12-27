import { useEffect, useRef, type ReactNode } from "react";
import type { Health, Session } from "./api";
import { healthSummary, Icon, roleLabel, type IconName } from "./components";
import type { Theme } from "./hooks";
import type { Page } from "./navigation";

export const pageTitles: Record<Page, string> = {
  dashboard: "Tableau de bord",
  patients: "Patients",
  examinations: "Examens",
  documents: "Documents",
  analysis: "Analyses IA",
  recist: "Suivi RECIST",
  services: "État des services",
  account: "Mon compte",
};

const navigation: { page: Page; icon: IconName }[] = [
  { page: "dashboard", icon: "dashboard" },
  { page: "patients", icon: "patients" },
  { page: "examinations", icon: "calendar" },
  { page: "documents", icon: "documents" },
  { page: "analysis", icon: "scan" },
  { page: "recist", icon: "chart" },
  { page: "services", icon: "activity" },
  { page: "account", icon: "user" },
];

const upcoming: { label: string; icon: IconName }[] = [
  { label: "Rapports", icon: "report" },
];

function Brand({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <a
      className="brand"
      href="#dashboard"
      onClick={onNavigate}
      aria-label="OncoTrack AI, tableau de bord"
    >
      <span className="brand-mark" aria-hidden="true">
        <Icon name="activity" size={27} />
      </span>
      <span>
        <strong>
          OncoTrack <em>AI</em>
        </strong>
        <small>Recherche en oncologie</small>
      </span>
    </a>
  );
}

function Sidebar({
  page,
  onNavigate,
  mobile = false,
  onClose,
}: {
  page: Page;
  onNavigate?: () => void;
  mobile?: boolean;
  onClose?: () => void;
}) {
  return (
    <div className="sidebar-inner">
      <div className="sidebar-brand">
        <Brand onNavigate={onNavigate} />
        {mobile && (
          <button
            type="button"
            className="icon-button sidebar-close"
            aria-label="Fermer la navigation"
            onClick={onClose}
          >
            <Icon name="close" />
          </button>
        )}
      </div>
      <nav className="sidebar-nav" aria-label="Navigation principale">
        <div className="nav-heading">Espace de travail</div>
        {navigation.map(({ page: item, icon }) => (
          <a
            key={item}
            href={`#${item}`}
            className={`nav-item ${page === item ? "nav-active" : ""}`}
            aria-current={page === item ? "page" : undefined}
            onClick={onNavigate}
          >
            <Icon name={icon} size={19} />
            <span>{pageTitles[item]}</span>
            {page === item && (
              <Icon name="chevron" size={15} className="nav-chevron" />
            )}
          </a>
        ))}
        <div
          className="nav-heading nav-heading-upcoming"
          id={mobile ? "mobile-upcoming" : "desktop-upcoming"}
        >
          Modules à venir
        </div>
        <ul
          className="nav-upcoming"
          aria-labelledby={mobile ? "mobile-upcoming" : "desktop-upcoming"}
        >
          {upcoming.map(({ label, icon }) => (
            <li key={label}>
              <span className="nav-item nav-disabled" aria-disabled="true">
                <Icon name={icon} size={19} />
                <span>{label}</span>
              </span>
            </li>
          ))}
        </ul>
        <div className="nav-divider" />
        <a
          href="/docs"
          className="nav-item"
          target="_blank"
          rel="noreferrer"
          onClick={onNavigate}
        >
          <Icon name="documents" size={19} />
          <span>Documentation API</span>
          <Icon name="external" size={14} className="nav-external" />
        </a>
      </nav>
      <div className="sidebar-bottom">
        <span className="local-icon">
          <Icon name="shield" size={20} />
        </span>
        <div>
          <strong>Espace de recherche</strong>
          <small>Données synthétiques · local</small>
        </div>
      </div>
    </div>
  );
}

export function Shell({
  page,
  children,
  session,
  health,
  theme,
  onTheme,
  onLogout,
}: {
  page: Page;
  children: ReactNode;
  session: Session | null;
  health: Health;
  theme: Theme;
  onTheme: () => void;
  onLogout: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const summary = healthSummary(health);

  function closeMenu() {
    dialog.current?.close();
  }

  useEffect(() => {
    const wide = window.matchMedia("(min-width: 960px)");
    const closeOnDesktop = () => {
      if (wide.matches) dialog.current?.close();
    };
    wide.addEventListener("change", closeOnDesktop);
    return () => wide.removeEventListener("change", closeOnDesktop);
  }, []);

  return (
    <div className="app-shell">
      <a
        className="skip-link"
        href="#main-content"
        onClick={(event) => {
          event.preventDefault();
          document.getElementById("main-content")?.focus();
        }}
      >
        Aller au contenu
      </a>
      <aside className="desktop-sidebar">
        <Sidebar page={page} />
      </aside>
      <dialog
        ref={dialog}
        className="mobile-sidebar"
        id="mobile-navigation"
        aria-label="Menu de navigation"
        onClick={(event) => {
          if (event.target === event.currentTarget) closeMenu();
        }}
      >
        <Sidebar
          page={page}
          mobile
          onNavigate={closeMenu}
          onClose={closeMenu}
        />
      </dialog>
      <div className="workspace">
        <header className="topbar">
          <div className="header-start">
            <button
              className="icon-button menu-button"
              type="button"
              aria-label="Ouvrir la navigation"
              aria-haspopup="dialog"
              aria-controls="mobile-navigation"
              onClick={() => dialog.current?.showModal()}
            >
              <Icon name="menu" size={23} />
            </button>
            <div className="breadcrumb">
              <span>Espace de recherche</span>
              <Icon name="chevron" size={15} />
              <strong>{pageTitles[page]}</strong>
            </div>
            <div className="mobile-page-title">{pageTitles[page]}</div>
          </div>
          <div className="header-end">
            <a
              href="#services"
              className={`header-health status-${summary.state}`}
              aria-label={summary.label}
              title={summary.label}
            >
              <span className="status-dot" />
              <span>{summary.label}</span>
            </a>
            <span className="header-separator" />
            <button
              type="button"
              className="icon-button theme-button"
              onClick={onTheme}
              aria-label={
                theme === "light"
                  ? "Activer le thème sombre"
                  : "Activer le thème clair"
              }
              title={theme === "light" ? "Thème sombre" : "Thème clair"}
            >
              <Icon name={theme === "light" ? "moon" : "sun"} size={20} />
            </button>
            {session ? (
              <>
                <a
                  href="#account"
                  className="account-chip"
                  aria-label="Mon compte"
                >
                  <span className="avatar">
                    {session.user.username.slice(0, 2).toUpperCase()}
                  </span>
                  <span className="account-chip-copy">
                    <strong>{session.user.username}</strong>
                    <small>{roleLabel(session.user)}</small>
                  </span>
                </a>
                <button
                  className="icon-button logout-button"
                  type="button"
                  aria-label="Se déconnecter"
                  title="Se déconnecter"
                  onClick={onLogout}
                >
                  <Icon name="logout" size={19} />
                </button>
              </>
            ) : (
              <a
                href="#account"
                className="header-login"
                aria-label="Connexion"
              >
                <Icon name="user" size={18} />
                <span>Connexion</span>
              </a>
            )}
          </div>
        </header>
        <main className="main-content" id="main-content" tabIndex={-1}>
          {children}
          <footer className="workspace-footer">
            <span>OncoTrack AI · Prototype académique</span>
            <span>Usage de recherche uniquement · Non validé cliniquement</span>
          </footer>
        </main>
      </div>
    </div>
  );
}

export function PageHeading({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children?: ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {children && <div className="page-actions">{children}</div>}
    </div>
  );
}

export function BackToDashboard() {
  return (
    <a className="button button-secondary" href="#dashboard">
      <Icon name="dashboard" size={17} />
      Tableau de bord
    </a>
  );
}
