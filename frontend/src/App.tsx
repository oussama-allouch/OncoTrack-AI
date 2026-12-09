import { useEffect, useState } from "react";

const readinessMessages = {
  checking: "Checking the API and database…",
  ready: "FastAPI and PostgreSQL are ready.",
  unavailable:
    "The API or database is unavailable. Check the services and retry.",
};

export default function App() {
  const [readiness, setReadiness] =
    useState<keyof typeof readinessMessages>("checking");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const signal = AbortSignal.any([
      controller.signal,
      AbortSignal.timeout(7000),
    ]);

    fetch("/api/v1/health/ready", { cache: "no-store", signal })
      .then((response) => {
        if (!controller.signal.aborted) {
          setReadiness(response.ok ? "ready" : "unavailable");
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setReadiness("unavailable");
        }
      });

    return () => controller.abort();
  }, [attempt]);

  function recheck() {
    setReadiness("checking");
    setAttempt((previous) => previous + 1);
  }

  return (
    <main className="min-h-screen bg-slate-50 px-6 py-16 text-slate-900 sm:py-24">
      <div className="mx-auto max-w-2xl">
        <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
          OncoTrack AI
        </h1>
        <p className="mt-3 text-lg text-slate-600">
          Academic research prototype for longitudinal analysis of oncology
          reports.
        </p>

        <section className="my-8 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold">Service status</h2>
          <p className="mt-2 text-slate-700" role="status">
            {readinessMessages[readiness]}
          </p>
          <button
            className="mt-4 rounded-md bg-teal-800 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-800 disabled:opacity-60"
            disabled={readiness === "checking"}
            onClick={recheck}
            type="button"
          >
            Check again
          </button>
        </section>

        <p className="text-sm leading-relaxed text-slate-600">
          Research and educational prototype. Not clinically validated. Not
          intended for diagnosis or treatment decisions.
        </p>
      </div>
    </main>
  );
}
