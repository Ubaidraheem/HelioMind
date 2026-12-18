import { useEffect, useState } from 'react';
import { getApplianceCatalog, getPresets } from '../../lib/planning-api';
import type { CatalogEntry, Site } from '../../lib/domain';

export function useWizardResources() {
  const [presets, setPresets] = useState<Site[]>([]);
  const [catalog, setCatalog] = useState<CatalogEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    void Promise.all([getPresets(controller.signal), getApplianceCatalog(controller.signal)])
      .then(([p, c]) => {
        if (active) {
          setPresets(p);
          setCatalog(c);
        }
      })
      .catch((reason: unknown) => {
        if (active)
          setError(
            reason instanceof Error ? reason.message : 'The site catalog could not be loaded.',
          );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [attempt]);
  return {
    presets,
    catalog,
    loading,
    error,
    retry: () => {
      setError(null);
      setLoading(true);
      setAttempt((value) => value + 1);
    },
  };
}
