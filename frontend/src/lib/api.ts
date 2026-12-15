export interface HealthResponse {
  status: 'ok';
  service: 'heliomind-api';
}

export async function getHealth(signal: AbortSignal): Promise<HealthResponse> {
  const response = await fetch('/api/health', { signal, cache: 'no-store' });

  if (!response.ok) {
    throw new Error(`The API returned HTTP ${String(response.status)}.`);
  }

  const payload: unknown = await response.json();

  if (
    typeof payload !== 'object' ||
    payload === null ||
    !('status' in payload) ||
    payload.status !== 'ok' ||
    !('service' in payload) ||
    payload.service !== 'heliomind-api'
  ) {
    throw new Error('The API returned an unexpected health response.');
  }

  return { status: payload.status, service: payload.service };
}
