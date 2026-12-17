import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';

import { ConnectionStatus as App } from './ConnectionStatus';

function healthyResponse(): Response {
  return new Response(JSON.stringify({ status: 'ok', service: 'heliomind-api' }));
}

describe('workspace health connection', () => {
  it('shows the loading state until the actual request resolves', async () => {
    let finish: ((response: Response) => void) | undefined;
    const fetchMock = vi.fn<typeof fetch>(
      () =>
        new Promise<Response>((resolve) => {
          finish = resolve;
        }),
    );
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);

    expect(screen.getByRole('status')).toHaveTextContent('Checking API connection');
    expect(screen.getByRole('button')).toBeDisabled();

    await act(async () => {
      finish?.(healthyResponse());
      await Promise.resolve();
    });
    expect(await screen.findByRole('status')).toHaveTextContent('API connected');
    expect(fetchMock).toHaveBeenCalledOnce();
    const [request, options] = fetchMock.mock.calls[0] ?? [];
    expect(request).toBe('/api/health');
    expect(options?.cache).toBe('no-store');
    expect(options?.signal).toBeInstanceOf(AbortSignal);
  });

  it('reports a failed request and recovers when the user retries', async () => {
    const fetchMock = vi
      .fn()
      .mockRejectedValueOnce(new Error('Network unavailable.'))
      .mockResolvedValueOnce(healthyResponse());
    vi.stubGlobal('fetch', fetchMock);
    const user = userEvent.setup();
    render(<App />);

    expect(await screen.findByRole('alert')).toHaveTextContent('Network unavailable.');
    expect(screen.getByRole('status')).toHaveTextContent('API unavailable');
    await user.click(screen.getByRole('button', { name: 'Check connection' }));
    expect(await screen.findByText('API connected')).toBeVisible();
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it.each([
    [new Response('Unavailable', { status: 503 }), 'HTTP 503'],
    [
      new Response(JSON.stringify({ status: 'ok', service: 'another-service' })),
      'unexpected health response',
    ],
  ])('does not call an invalid API response connected', async (response, message) => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response));
    render(<App />);

    expect(await screen.findByRole('alert')).toHaveTextContent(message);
    expect(screen.getByRole('status')).toHaveTextContent('API unavailable');
  });

  it('aborts an in-flight request when the page unmounts', () => {
    const fetchMock = vi.fn<typeof fetch>(() => new Promise<Response>(() => {}));
    vi.stubGlobal('fetch', fetchMock);
    const { unmount } = render(<App />);
    const options = fetchMock.mock.calls[0]?.[1];

    unmount();
    expect(options?.signal?.aborted).toBe(true);
  });

  it('reports a timeout instead of checking indefinitely', async () => {
    vi.useFakeTimers();
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>(
        (_input, options) =>
          new Promise<Response>((_resolve, reject) => {
            options?.signal?.addEventListener('abort', () => {
              reject(new DOMException('Aborted', 'AbortError'));
            });
          }),
      ),
    );
    render(<App />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000);
    });

    expect(screen.getByRole('alert')).toHaveTextContent('The connection timed out.');
    expect(screen.getByRole('button', { name: 'Check connection' })).toBeEnabled();
  });
});
