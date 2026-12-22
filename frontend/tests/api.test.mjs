import assert from "node:assert/strict";
import { test } from "node:test";
import {
  ApiError,
  checkHealth,
  fetchStatistics,
  login,
  logout,
} from "../src/api.ts";

const token = "a".repeat(43);
const signal = new globalThis.AbortController().signal;
const counts = {
  patients: 60,
  examinations: 246,
  documents: 246,
  extractions: 0,
};

function json(data, status = 200) {
  return new globalThis.Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

test("statistics are authenticated, fetched without caching, and preserve zero", async (t) => {
  const fetch = t.mock.method(globalThis, "fetch", async () => json(counts));
  assert.deepEqual(await fetchStatistics(token, signal), counts);
  const [path, options] = fetch.mock.calls[0].arguments;
  assert.equal(path, "/api/v1/stats");
  assert.equal(options.headers.Authorization, `Bearer ${token}`);
  assert.equal(options.cache, "no-store");
});

test("statistics reject missing, negative, string and non-integral counts", async (t) => {
  const fetch = t.mock.method(globalThis, "fetch");
  for (const response of [
    { patients: 1 },
    { ...counts, patients: -1 },
    { ...counts, documents: "2" },
    { ...counts, extractions: 1.5 },
  ]) {
    fetch.mock.mockImplementation(async () => json(response));
    await assert.rejects(
      fetchStatistics(token, signal),
      /Invalid statistics response/,
    );
  }
});

test("a rejected session remains distinguishable from a service outage", async (t) => {
  const fetch = t.mock.method(globalThis, "fetch", async () => json({}, 401));
  await assert.rejects(
    fetchStatistics(token, signal),
    (error) => error instanceof ApiError && error.status === 401,
  );
  fetch.mock.mockImplementation(async () => json({}, 503));
  await assert.rejects(
    fetchStatistics(token, signal),
    (error) => error instanceof ApiError && error.status === 503,
  );
});

test("health distinguishes the API from the database on a readiness outage", async (t) => {
  t.mock.method(globalThis, "fetch", async (path) =>
    path.endsWith("/ready")
      ? json({ status: "unavailable", database: "unavailable" }, 503)
      : json({ status: "ok" }),
  );
  assert.deepEqual(await checkHealth(signal), {
    api: "ready",
    database: "unavailable",
  });
});

test("failed or malformed health responses do not report healthy services", async (t) => {
  const fetch = t.mock.method(globalThis, "fetch", async () => {
    throw new Error("offline");
  });
  assert.deepEqual(await checkHealth(signal), {
    api: "unavailable",
    database: "unknown",
  });
  fetch.mock.mockImplementation(async () => json({ status: "unexpected" }));
  assert.deepEqual(await checkHealth(signal), {
    api: "unavailable",
    database: "unknown",
  });
});

test("login validates the token, user and session expiration", async (t) => {
  const response = {
    access_token: token,
    token_type: "bearer",
    expires_in: 3600,
    user: { id: 1, username: "local-reviewer", role: "reviewer" },
  };
  const fetch = t.mock.method(globalThis, "fetch", async () => json(response));
  const before = Date.now();
  const session = await login("local-reviewer", "synthetic-password");
  assert.equal(session.token, token);
  assert.equal(session.user.role, "reviewer");
  assert.ok(session.expiresAt >= before + 3600000);
  assert.deepEqual(JSON.parse(fetch.mock.calls[0].arguments[1].body), {
    username: "local-reviewer",
    password: "synthetic-password",
  });
  fetch.mock.mockImplementation(async () =>
    json({ ...response, user: { ...response.user, role: "unexpected" } }),
  );
  await assert.rejects(
    login("local-reviewer", "synthetic-password"),
    /Invalid login response/,
  );
});

test("logout accepts a revoked session and reports a failed remote revocation", async (t) => {
  const fetch = t.mock.method(globalThis, "fetch", async () => json({}, 401));
  await logout(token);
  assert.equal(fetch.mock.calls[0].arguments[1].method, "POST");
  fetch.mock.mockImplementation(async () => json({}, 503));
  await assert.rejects(
    logout(token),
    (error) => error instanceof ApiError && error.status === 503,
  );
});
