import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { useLocation } from 'react-router-dom';
import { useScenarios } from '../../app/scenario-context';
import { useWizard } from '../wizard/store';
import {
  comparisonRequest,
  comparisonSchema,
  PlanningError,
  requestJSON,
} from '../../lib/planning-api';
import { modeSchema, type Mode } from '../../lib/domain';
import { AnalysisContext } from './analysis-context';
import { mapComparison, type Analysis, type Strategy } from './plan-data';

export function AnalysisProvider({ children }: { children: ReactNode }) {
  const { selected, selectedId, loading: scenariosLoading } = useScenarios();
  const { pathname } = useLocation();
  const { comparison, summary, site, run, phase } = useWizard();
  const [attempt, retry] = useState(0);
  const [strategy, changeStrategy] = useState<Strategy>('optimizer');
  const [snapshot, setSnapshot] = useState<{
    key: string;
    data: Analysis | null;
    error: string | null;
  }>();
  const [override, setOverride] = useState<{ key: string; mode: Mode; original: Analysis }>();
  const active = ['/', '/timeline', '/what-if', '/resilience', '/advisor', '/reports'].includes(
    pathname,
  );
  const source =
    selected?.id ?? (summary && selectedId !== 'demo' ? 'draft:' + summary.input_hash : 'demo');
  const requested = override?.key === source ? override : undefined;
  const key = source + '|' + (requested?.mode ?? 'original') + '|' + String(attempt);
  const current = snapshot?.key === key ? snapshot : null;
  const draft = useMemo(() => {
    if (!comparison) return null;
    try {
      return { data: mapComparison(comparison), error: null };
    } catch {
      return {
        data: null,
        error: 'The comparison did not include a complete set of interval data.',
      };
    }
  }, [comparison]);
  const local = source.startsWith('draft:') && !requested ? draft : null;
  const data = local?.data ?? current?.data ?? null;
  const error = local?.error ?? current?.error ?? null;
  const loading =
    active &&
    ((scenariosLoading && !summary) ||
      (phase !== 'idle' && !selected) ||
      Boolean(source && !local && !current));
  useEffect(() => {
    if (!active || local || current || (scenariosLoading && !summary)) return;
    const controller = new AbortController();
    async function load() {
      try {
        let response: unknown;
        if (requested) {
          const { scenario, weather, load_settings, metrics_settings, optimizer_settings } =
            requested.original.inputs;
          response = await requestJSON(
            '/api/compare',
            {
              method: 'POST',
              signal: controller.signal,
              body: JSON.stringify({
                scenario: { ...scenario, mode: requested.mode },
                weather,
                load_settings,
                metrics_settings,
                optimizer_settings,
              }),
            },
            120000,
          );
        } else if (selected) {
          response = await requestJSON('/api/scenarios/' + encodeURIComponent(selected.id), {
            signal: controller.signal,
          });
        } else if (source === 'demo') {
          response = await requestJSON('/api/demo', { signal: controller.signal }, 120000);
        } else if (site) {
          response = await requestJSON(
            '/api/compare',
            {
              method: 'POST',
              signal: controller.signal,
              body: JSON.stringify(comparisonRequest(site, run)),
            },
            120000,
          );
        } else throw new Error('The original site is unavailable. Run a new comparison in Setup.');
        const mapped = mapComparison(comparisonSchema.parse(response));
        if (!controller.signal.aborted) setSnapshot({ key, data: mapped, error: null });
      } catch (error) {
        if (
          source === 'demo' &&
          error instanceof PlanningError &&
          error.status === 404 &&
          !controller.signal.aborted
        ) {
          setSnapshot({ key, data: null, error: null });
          return;
        }
        if (!controller.signal.aborted)
          setSnapshot({
            key,
            data: null,
            error:
              error instanceof Error && error.name !== 'ZodError'
                ? error.message
                : 'The API did not return complete comparison data.',
          });
      }
    }
    void load();
    return () => {
      controller.abort();
    };
  }, [
    active,
    source,
    local,
    current,
    key,
    requested,
    selected,
    site,
    run,
    scenariosLoading,
    summary,
  ]);
  const mode = modeSchema.safeParse(requested?.mode ?? data?.comparison.metadata.mode);
  return (
    <AnalysisContext.Provider
      value={{
        data,
        loading,
        error,
        mode: mode.success ? mode.data : null,
        strategy,
        changeStrategy,
        name:
          selected?.name ??
          (data && source === 'demo'
            ? data.inputs.scenario.name + ' · Offline demo'
            : data?.inputs.scenario.name),
        retry: () => {
          retry((value) => value + 1);
        },
        changeMode: (next) => {
          const original = requested?.original ?? data;
          if (original && next !== mode.data) {
            setOverride(
              next === original.comparison.metadata.mode
                ? undefined
                : { key: source, mode: next, original },
            );
          }
        },
      }}
    >
      {children}
    </AnalysisContext.Provider>
  );
}
