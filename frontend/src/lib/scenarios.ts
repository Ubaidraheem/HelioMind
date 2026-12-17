export interface ScenarioOption {
  id: string;
  name: string;
  date: string | null;
  mode: string | null;
}

export async function getRecentScenarios(signal: AbortSignal): Promise<ScenarioOption[]> {
  const response = await fetch('/api/scenarios?limit=20', { signal, cache: 'no-store' });
  if (!response.ok)
    throw new Error(`Scenarios could not be loaded (HTTP ${String(response.status)}).`);
  const body: unknown = await response.json();
  if (
    typeof body !== 'object' ||
    body === null ||
    !('scenarios' in body) ||
    !Array.isArray(body.scenarios)
  )
    throw new Error('The API returned an unexpected scenarios response.');
  return body.scenarios.map((item: unknown) => {
    if (
      typeof item !== 'object' ||
      item === null ||
      !('id' in item) ||
      typeof item.id !== 'string' ||
      !('name' in item) ||
      typeof item.name !== 'string' ||
      !('metadata' in item) ||
      typeof item.metadata !== 'object' ||
      item.metadata === null
    )
      throw new Error('The API returned an invalid saved scenario.');
    const meta = item.metadata;
    return {
      id: item.id,
      name: item.name,
      date: 'date' in meta && typeof meta.date === 'string' ? meta.date : null,
      mode: 'mode' in meta && typeof meta.mode === 'string' ? meta.mode : null,
    };
  });
}
