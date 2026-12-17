import { describe, expect, it, vi } from 'vitest';
import { getRecentScenarios } from './scenarios';

describe('saved scenario selector contract', () => {
  it('uses actual saved names/metadata, abort signal and no-store requests', async () => {
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(
      new Response(
        JSON.stringify({
          scenarios: [
            {
              id: 'saved-id',
              name: 'Saved home',
              metadata: { date: '2026-06-15', mode: 'balanced' },
              results: {},
            },
          ],
        }),
      ),
    );
    vi.stubGlobal('fetch', fetchMock);
    const signal = new AbortController().signal;
    expect(await getRecentScenarios(signal)).toEqual([
      { id: 'saved-id', name: 'Saved home', date: '2026-06-15', mode: 'balanced' },
    ]);
    expect(fetchMock).toHaveBeenCalledWith('/api/scenarios?limit=20', {
      signal,
      cache: 'no-store',
    });
  });
  it('empty stores produce an empty selector rather than demo names', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response(JSON.stringify({ scenarios: [] }))),
    );
    expect(await getRecentScenarios(new AbortController().signal)).toEqual([]);
  });
  it.each([
    null,
    {},
    { scenarios: null },
    { scenarios: [null] },
    { scenarios: [{ id: 123, name: 'Invalid', metadata: {} }] },
  ])('rejects malformed API data: %j', async (body) => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(body))));
    await expect(getRecentScenarios(new AbortController().signal)).rejects.toThrow(
      /unexpected|invalid/,
    );
  });
  it('reports failed requests without inventing an available scenario', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('Unavailable', { status: 503 })));
    await expect(getRecentScenarios(new AbortController().signal)).rejects.toThrow('HTTP 503');
  });
});
