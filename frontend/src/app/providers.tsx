import { useEffect, useState, type ReactNode } from 'react';
import { MotionConfig } from 'framer-motion';
import { getRecentScenarios, type ScenarioOption } from '../lib/scenarios';
import { ToastProvider } from '../design/primitives/Toast';
import { ScenarioContext } from './scenario-context';

function ScenarioProvider({ children }: { children: ReactNode }) {
  const [scenarios, setScenarios] = useState<ScenarioOption[]>([]);
  const [selectedId, setSelectedId] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    const timer = window.setTimeout(() => {
      controller.abort();
    }, 5000);
    void getRecentScenarios(controller.signal)
      .then((items) => {
        if (!active) return;
        setScenarios(items);
        setSelectedId((id) =>
          id === 'draft' || id === 'demo' || items.some((item) => item.id === id)
            ? id
            : (items[0]?.id ?? ''),
        );
      })
      .catch((reason: unknown) => {
        if (active)
          setError(
            controller.signal.aborted
              ? 'Scenario loading timed out. Please retry.'
              : reason instanceof Error
                ? reason.message
                : 'Scenarios could not be loaded.',
          );
      })
      .finally(() => {
        window.clearTimeout(timer);
        if (active) setLoading(false);
      });
    return () => {
      active = false;
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [attempt]);
  return (
    <ScenarioContext.Provider
      value={{
        scenarios,
        selected: scenarios.find((item) => item.id === selectedId),
        selectedId,
        select: setSelectedId,
        loading,
        error,
        retry: () => {
          setLoading(true);
          setError(null);
          setAttempt((value) => value + 1);
        },
      }}
    >
      {children}
    </ScenarioContext.Provider>
  );
}

export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <MotionConfig reducedMotion="user">
      <ToastProvider>
        <ScenarioProvider>{children}</ScenarioProvider>
      </ToastProvider>
    </MotionConfig>
  );
}
