import { useEffect, useState } from 'react';

import { getHealth } from './lib/api';

type Connection =
  { status: 'checking' } | { status: 'connected' } | { status: 'error'; message: string };

export default function App() {
  const [attempt, setAttempt] = useState(0);
  const [connection, setConnection] = useState<Connection>({ status: 'checking' });

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    const timeout = window.setTimeout(() => {
      controller.abort();
    }, 5000);

    void getHealth(controller.signal)
      .then(() => {
        if (active) setConnection({ status: 'connected' });
      })
      .catch((error: unknown) => {
        if (active) {
          setConnection({
            status: 'error',
            message: controller.signal.aborted
              ? 'The connection timed out. Check that the API is running and try again.'
              : error instanceof Error
                ? error.message
                : 'Unable to reach the API. Please try again.',
          });
        }
      })
      .finally(() => {
        window.clearTimeout(timeout);
      });

    return () => {
      active = false;
      controller.abort();
      window.clearTimeout(timeout);
    };
  }, [attempt]);

  const label =
    connection.status === 'connected'
      ? 'API connected'
      : connection.status === 'checking'
        ? 'Checking API connection'
        : 'API unavailable';

  return (
    <main className="mx-auto flex min-h-screen max-w-5xl flex-col justify-center px-6 py-16 sm:px-12">
      <header className="mb-10">
        <p className="mb-4 text-sm font-semibold uppercase tracking-[0.2em] text-primary">
          HelioMind
        </p>
        <h1 className="max-w-2xl text-4xl font-semibold leading-tight sm:text-5xl">
          A clearer view of your energy.
        </h1>
        <p className="mt-5 max-w-xl text-lg leading-relaxed">
          Solar, storage, and comfort, planned together. This foundation connects your workspace to
          the HelioMind API.
        </p>
      </header>

      <section
        aria-labelledby="connection-heading"
        className="rounded-2xl border border-border bg-surface p-8"
      >
        <div className="flex flex-wrap items-start justify-between gap-6">
          <div>
            <h2 id="connection-heading" className="text-xl font-semibold">
              Workspace connection
            </h2>
            <p role="status" aria-live="polite" className="mt-3 font-medium text-heading">
              {label}
            </p>
          </div>
          <button
            type="button"
            disabled={connection.status === 'checking'}
            onClick={() => {
              setConnection({ status: 'checking' });
              setAttempt((value) => value + 1);
            }}
            className="rounded-lg bg-primary px-5 py-3 text-sm font-semibold text-surface transition-opacity hover:opacity-90 disabled:cursor-wait disabled:opacity-60 motion-reduce:transition-none"
          >
            {connection.status === 'checking' ? 'Checking…' : 'Check connection'}
          </button>
        </div>
        {connection.status === 'error' ? (
          <p role="alert" className="mt-5 max-w-xl text-sm leading-relaxed">
            {connection.message}
          </p>
        ) : (
          <p className="mt-5 max-w-xl text-sm leading-relaxed text-muted">
            {connection.status === 'connected'
              ? 'The API is responding. Your workspace connection is ready.'
              : 'Contacting the API to check your workspace connection.'}
          </p>
        )}
      </section>

      <footer className="mt-8 text-sm text-muted">Foundation · React 18 + FastAPI</footer>
    </main>
  );
}
