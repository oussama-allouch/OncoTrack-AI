export type Statistics = {
  patients: number;
  examinations: number;
  documents: number;
  extractions: number;
};

export type User = {
  id: number;
  username: string;
  role: "admin" | "reviewer";
};

export type Session = {
  token: string;
  user: User;
  expiresAt: number;
};

export class ApiError extends Error {
  status: number;

  constructor(status: number) {
    super(`HTTP ${status}`);
    this.status = status;
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isCount(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

function requestSignal(signal?: AbortSignal) {
  const timeout = AbortSignal.timeout(7000);
  return signal ? AbortSignal.any([signal, timeout]) : timeout;
}

async function request(path: string, options: RequestInit = {}) {
  const response = await fetch(`/api/v1${path}`, {
    ...options,
    cache: "no-store",
    signal: requestSignal(options.signal ?? undefined),
  });
  if (!response.ok) throw new ApiError(response.status);
  return response;
}

export async function fetchStatistics(
  token: string,
  signal: AbortSignal,
): Promise<Statistics> {
  const response = await request("/stats", {
    headers: { Authorization: `Bearer ${token}` },
    signal,
  });
  const data: unknown = await response.json();
  if (
    !isRecord(data) ||
    !isCount(data.patients) ||
    !isCount(data.examinations) ||
    !isCount(data.documents) ||
    !isCount(data.extractions)
  ) {
    throw new Error("Invalid statistics response");
  }
  return {
    patients: data.patients,
    examinations: data.examinations,
    documents: data.documents,
    extractions: data.extractions,
  };
}

export async function login(
  username: string,
  password: string,
): Promise<Session> {
  const response = await request("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data: unknown = await response.json();
  if (
    !isRecord(data) ||
    typeof data.access_token !== "string" ||
    !/^[A-Za-z0-9_-]{43}$/.test(data.access_token) ||
    data.token_type !== "bearer" ||
    !isCount(data.expires_in) ||
    data.expires_in === 0 ||
    data.expires_in > Math.floor(2_147_483_647 / 1000) ||
    !isRecord(data.user) ||
    !isCount(data.user.id) ||
    typeof data.user.username !== "string" ||
    (data.user.role !== "admin" && data.user.role !== "reviewer")
  ) {
    throw new Error("Invalid login response");
  }
  return {
    token: data.access_token,
    user: {
      id: data.user.id,
      username: data.user.username,
      role: data.user.role,
    },
    expiresAt: Date.now() + data.expires_in * 1000,
  };
}

export async function logout(token: string) {
  try {
    await request("/auth/logout", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    });
  } catch (error) {
    // An expired or revoked token already has no active session.
    if (!(error instanceof ApiError && error.status === 401)) throw error;
  }
}

export type ServiceState = "checking" | "ready" | "unavailable" | "unknown";
export type Health = { api: ServiceState; database: ServiceState };

export async function checkHealth(signal: AbortSignal): Promise<Health> {
  const options = { cache: "no-store" as const, signal: requestSignal(signal) };
  const [api, database] = await Promise.allSettled([
    fetch("/api/v1/health", options).then(async (response) => {
      const data: unknown = await response.json();
      return response.ok && isRecord(data) && data.status === "ok";
    }),
    fetch("/api/v1/health/ready", options).then(async (response) => {
      const data: unknown = await response.json();
      if (isRecord(data)) {
        if (response.ok && data.status === "ready" && data.database === "ok")
          return "ready" as const;
        if (
          response.status === 503 &&
          data.status === "unavailable" &&
          data.database === "unavailable"
        )
          return "unavailable" as const;
      }
      return "unknown" as const;
    }),
  ]);
  return {
    api: api.status === "fulfilled" && api.value ? "ready" : "unavailable",
    database: database.status === "fulfilled" ? database.value : "unknown",
  };
}
