import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiError,
  checkHealth,
  fetchStatistics,
  login,
  logout,
  type Health,
  type Session,
  type Statistics,
} from "./api";

const checking: Health = { api: "checking", database: "checking" };

export function useHealth() {
  const [health, setHealth] = useState<Health>(checking);
  const [attempt, setAttempt] = useState(0);
  const [checkedAt, setCheckedAt] = useState<Date | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    void checkHealth(controller.signal).then((result) => {
      if (!controller.signal.aborted) {
        setHealth(result);
        setCheckedAt(new Date());
      }
    });
    return () => controller.abort();
  }, [attempt]);

  function retry() {
    setHealth(checking);
    setAttempt((previous) => previous + 1);
  }

  return { health, checkedAt, retry };
}

export type Notice = { message: string; tone: "error" | "info" };

export function useAuth() {
  const [session, setSession] = useState<Session | null>(null);
  const [phase, setPhase] = useState<"idle" | "login" | "logout">("idle");
  const [notice, setNotice] = useState<Notice | null>(null);
  const transition = useRef(false);
  const current = useRef<Session | null>(null);

  const expire = useCallback((token: string) => {
    if (current.current?.token !== token) return;
    current.current = null;
    setSession(null);
    setNotice({
      tone: "info",
      message: "Votre session a expiré ou a été révoquée. Reconnectez-vous.",
    });
  }, []);

  useEffect(() => {
    if (!session) return;
    const timer = window.setTimeout(
      () => expire(session.token),
      Math.max(0, session.expiresAt - Date.now()),
    );
    return () => window.clearTimeout(timer);
  }, [session, expire]);

  async function signIn(username: string, password: string) {
    if (transition.current) return;
    transition.current = true;
    setPhase("login");
    setNotice(null);
    try {
      const authenticated = await login(username, password);
      current.current = authenticated;
      setSession(authenticated);
    } catch (error) {
      let message = "Connexion impossible. Vérifiez les services et réessayez.";
      if (error instanceof ApiError) {
        if (error.status === 401) message = "Identifiants invalides.";
        if (error.status === 422) message = "Vérifiez les champs de connexion.";
        if (error.status === 429)
          message = "Trop de tentatives. Réessayez dans une minute.";
      }
      setNotice({ tone: "error", message });
    } finally {
      transition.current = false;
      setPhase("idle");
    }
  }

  async function signOut() {
    const active = current.current;
    if (!active || transition.current) return;
    transition.current = true;
    setPhase("logout");
    current.current = null;
    setSession(null);
    setNotice(null);
    try {
      await logout(active.token);
      setNotice({ tone: "info", message: "Vous êtes déconnecté." });
    } catch {
      setNotice({
        tone: "error",
        message:
          "Session fermée dans le navigateur. La révocation côté serveur n’a pas pu être confirmée.",
      });
    } finally {
      transition.current = false;
      setPhase("idle");
    }
  }

  return { session, phase, notice, signIn, signOut, expire };
}

export type StatisticsState =
  | { status: "locked" | "loading" | "error" }
  | { status: "ready"; data: Statistics; checkedAt: Date };

export function useStatistics(
  session: Session | null,
  onExpired: (token: string) => void,
) {
  const [state, setState] = useState<StatisticsState>({
    status: session ? "loading" : "locked",
  });
  const [attempt, setAttempt] = useState(0);
  const token = session?.token;

  useEffect(() => {
    if (!token) return;
    const controller = new AbortController();
    void fetchStatistics(token, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          setState({ status: "ready", data, checkedAt: new Date() });
        }
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError && error.status === 401) {
          onExpired(token);
        } else {
          setState({ status: "error" });
        }
      });
    return () => controller.abort();
  }, [token, onExpired, attempt]);

  function retry() {
    if (!token) return;
    setState({ status: "loading" });
    setAttempt((previous) => previous + 1);
  }

  return { state, retry };
}

export type Theme = "light" | "dark";

function initialTheme(): Theme {
  try {
    const saved = localStorage.getItem("oncotrack-theme");
    if (saved === "light" || saved === "dark") return saved;
  } catch {
    // Storage may be disabled by browser settings.
  }
  return window.matchMedia("(prefers-color-scheme: dark)").matches
    ? "dark"
    : "light";
}

export function useTheme() {
  const [theme, setTheme] = useState<Theme>(initialTheme);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("oncotrack-theme", theme);
    } catch {
      // The chosen theme still applies in this tab.
    }
  }, [theme]);
  return { theme, toggle: () => setTheme(theme === "dark" ? "light" : "dark") };
}
