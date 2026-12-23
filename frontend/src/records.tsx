import { useEffect, useRef, useState, type ReactNode } from "react";
import { ApiError, PAGE_SIZE, type Session } from "./api";
import { Button, Icon, StateMessage } from "./components";

export type RecordsAccess = {
  session: Session;
  onExpired: (token: string) => void;
};

export function errorMessage(
  error: unknown,
  conflict = "Conflit avec les données existantes.",
  invalid = "Vérifiez les informations saisies.",
) {
  if (error instanceof ApiError) {
    switch (error.status) {
      case 403:
        return "Votre rôle ne permet pas cette opération.";
      case 404:
        return "La ressource demandée est introuvable.";
      case 409:
        return conflict;
      case 413:
        return "La taille maximale de 20 Mio est dépassée.";
      case 415:
        return "Le format du fichier n’est pas pris en charge.";
      case 422:
        return invalid;
      case 503:
        return "Le service est indisponible ou occupé. Réessayez.";
    }
  }
  return "La requête n’a pas abouti. Vérifiez les services et réessayez.";
}

type Resource<T> =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; data: T };

export function useResource<T>(
  access: RecordsAccess,
  load: (signal: AbortSignal) => Promise<T>,
  conflict?: string,
) {
  const [revision, setRevision] = useState(0);
  const [snapshot, setSnapshot] = useState<{
    load: typeof load;
    revision: number;
    state: Resource<T>;
  }>({ load, revision, state: { status: "loading" } });
  const { session, onExpired } = access;
  const state: Resource<T> =
    snapshot.load === load && snapshot.revision === revision
      ? snapshot.state
      : { status: "loading" };

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal)
      .then((data) => {
        if (!controller.signal.aborted)
          setSnapshot({ load, revision, state: { status: "ready", data } });
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError && error.status === 401)
          onExpired(session.token);
        else
          setSnapshot({
            load,
            revision,
            state: { status: "error", message: errorMessage(error, conflict) },
          });
      });
    return () => controller.abort();
  }, [load, onExpired, session.token, revision, conflict]);

  function refresh() {
    setRevision((previous) => previous + 1);
  }

  return { state, refresh };
}

export function useMutation(access: RecordsAccess) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const controller = useRef<AbortController | null>(null);

  useEffect(() => () => controller.current?.abort(), []);

  async function run<T>(
    operation: (signal: AbortSignal) => Promise<T>,
    success: (data: T) => void,
    conflict?: string,
    invalid?: string,
  ) {
    if (controller.current) return false;
    const active = new AbortController();
    controller.current = active;
    setBusy(true);
    setError(null);
    try {
      const data = await operation(active.signal);
      if (active.signal.aborted) return false;
      success(data);
      return true;
    } catch (error) {
      if (active.signal.aborted) return false;
      if (error instanceof ApiError && error.status === 401)
        access.onExpired(access.session.token);
      else setError(errorMessage(error, conflict, invalid));
      return false;
    } finally {
      if (controller.current === active) {
        controller.current = null;
        if (!active.signal.aborted) setBusy(false);
      }
    }
  }

  function cancel(message: string) {
    controller.current?.abort();
    controller.current = null;
    setBusy(false);
    setError(message);
  }

  return { busy, error, run, cancel, clearError: () => setError(null) };
}

export function ResourceContent<T>({
  state,
  onRetry,
  children,
}: {
  state: Resource<T>;
  onRetry: () => void;
  children: (data: T) => ReactNode;
}) {
  if (state.status === "loading")
    return (
      <div className="record-loading" role="status">
        <span className="spinner" /> Chargement…
      </div>
    );
  if (state.status === "error")
    return (
      <StateMessage
        icon="alert"
        title="Chargement impossible"
        tone="error"
        action={
          <Button icon="refresh" onClick={onRetry}>
            Réessayer
          </Button>
        }
      >
        {state.message}
      </StateMessage>
    );
  return children(state.data);
}

export function Pagination({
  offset,
  length,
  onChange,
}: {
  offset: number;
  length: number;
  onChange: (offset: number) => void;
}) {
  const visible = Math.min(length, PAGE_SIZE);
  if (offset === 0 && length <= PAGE_SIZE) return null;
  return (
    <nav className="pagination" aria-label="Pagination">
      <span>
        {visible
          ? `Résultats ${offset + 1}–${offset + visible}`
          : "Aucun résultat sur cette page"}
      </span>
      <div>
        <Button
          icon="chevronLeft"
          disabled={offset === 0}
          onClick={() => onChange(Math.max(0, offset - PAGE_SIZE))}
        >
          Précédent
        </Button>
        <Button
          disabled={length <= PAGE_SIZE}
          onClick={() => onChange(offset + PAGE_SIZE)}
        >
          Suivant <Icon name="chevron" size={15} />
        </Button>
      </div>
    </nav>
  );
}

export function RecordLink({
  href,
  children,
  primary = false,
}: {
  href: string;
  children: ReactNode;
  primary?: boolean;
}) {
  return (
    <a
      href={href}
      className={`button button-${primary ? "primary" : "secondary"}`}
    >
      {children}
      <Icon name="chevron" size={15} />
    </a>
  );
}

export function FieldError({ message }: { message: string | null }) {
  return message ? (
    <div className="notice notice-error" role="alert">
      {message}
    </div>
  ) : null;
}

export function formatDate(value: string) {
  const isCalendarDate = /^\d{4}-\d{2}-\d{2}$/.test(value);
  const date = new Date(isCalendarDate ? `${value}T00:00:00Z` : value);
  return Number.isNaN(date.getTime())
    ? "Date inconnue"
    : new Intl.DateTimeFormat("fr-FR", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        timeZone: isCalendarDate ? "UTC" : undefined,
      }).format(date);
}

export function formatFileSize(bytes: number) {
  const formatter = new Intl.NumberFormat("fr-FR", {
    maximumFractionDigits: 1,
  });
  return bytes >= 1024 * 1024
    ? `${formatter.format(bytes / (1024 * 1024))} Mio`
    : bytes >= 1024
      ? `${formatter.format(bytes / 1024)} Kio`
      : `${bytes} o`;
}
