import { render, screen, within, act, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import App from './App';
import { workspaceScreens } from './app/navigation';

function requestUrl(input: RequestInfo | URL): string {
  return typeof input === 'string' ? input : 'url' in input ? input.url : input.href;
}

function setup(scenarios: unknown[] = []) {
  window.history.replaceState({}, '', '/');
  vi.stubGlobal('scrollTo', vi.fn());
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof fetch>((input) =>
      requestUrl(input) === '/api/demo'
        ? Promise.resolve(new Response(null, { status: 404 }))
        : Promise.resolve(
            new Response(
              JSON.stringify(
                requestUrl(input).includes('/health')
                  ? { status: 'ok', service: 'heliomind-api' }
                  : { scenarios },
              ),
            ),
          ),
    ),
  );
}
const saved = [
  { id: 'one', name: 'Saved household', metadata: { date: '2026-06-15', mode: 'balanced' } },
  { id: 'two', name: 'Saved school', metadata: { date: '2026-06-16', mode: 'eco' } },
];

describe('workspace shell', () => {
  beforeAll(async () => {
    // Keep cold chart and route compilation outside the focus assertions.
    await Promise.all([
      import('./features/analysis/TimelineExplorer'),
      import('./features/explore/WhatIf'),
      import('./features/explore/Resilience'),
      import('./features/explore/Advisor'),
      import('./features/reports/Reports'),
    ]);
  }, 20000);
  it('does not offer a non-working scenario action when the saved list is empty', async () => {
    setup();
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText('API connected');
    await user.click(screen.getByRole('link', { name: 'Reports and Scenarios' }));
    expect(
      await screen.findByText('Save two scenarios to compare them side by side.'),
    ).toBeVisible();
    expect(screen.getByRole('button', { name: 'Save scenario' })).toBeDisabled();
  });
  it('has all nine named navigation destinations, real health and honest empty state', async () => {
    setup();
    render(<App />);
    for (const item of workspaceScreens)
      expect(
        within(screen.getByRole('navigation', { name: 'Main navigation' })).getByRole('link', {
          name: item.label,
        }),
      ).toHaveAttribute('href', item.path);
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Command Center');
    expect(await screen.findByText('API connected')).toBeVisible();
    expect(screen.getByRole('combobox', { name: 'Recent scenarios' })).toBeDisabled();
    expect(await screen.findByText('Run your first comparison')).toBeVisible();
    expect(
      screen.getByText(/All figures are simulated, with perfect-foresight weather/),
    ).toBeVisible();
    expect(screen.getByRole('link', { name: 'Skip to content' })).toHaveAttribute(
      'href',
      '#main-content',
    );
  });
  it.each(workspaceScreens)('navigates to $label and moves focus to its heading', async (item) => {
    setup();
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText('API connected');
    await user.click(screen.getByRole('link', { name: item.label }));
    const heading = await screen.findByRole('heading', { name: item.label, level: 1 });
    expect(heading).toBeVisible();
    expect(screen.getByRole('link', { name: item.label })).toHaveAttribute('aria-current', 'page');
    if (item.path !== '/')
      await waitFor(() => {
        expect(screen.getByRole('heading', { name: item.label, level: 1 })).toHaveFocus();
      });
  });
  it('switches actual saved scenario context and preserves it across routes', async () => {
    setup(saved);
    const user = userEvent.setup();
    render(<App />);
    await screen.findByRole('option', { name: 'Saved school' });
    expect(screen.getByRole('combobox')).toHaveValue('one');
    await user.selectOptions(screen.getByRole('combobox'), 'two');
    expect(await screen.findByRole('heading', { name: 'Saved school' })).toBeVisible();
    expect(screen.getByRole('status', { name: 'Notifications' })).toHaveTextContent(
      'Switched to Saved school.',
    );
    await user.click(screen.getByRole('link', { name: 'Timeline Explorer' }));
    expect(screen.getByRole('combobox')).toHaveValue('two');
    expect(await screen.findByRole('heading', { name: 'Saved school' })).toBeVisible();
  });
  it('shows every primitive on the design route and provides an assumptions summary', async () => {
    setup();
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole('link', { name: 'Design system' }));
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      'Quietly precise. Clearly human.',
    );
    expect(screen.getByRole('slider', { name: 'Preview setpoint' })).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Preview toast' }));
    expect(screen.getByRole('status', { name: 'Notifications' })).toHaveTextContent(
      'No scenario was changed.',
    );
    await user.click(
      within(screen.getByRole('contentinfo')).getByRole('link', { name: 'Assumptions summary' }),
    );
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      'A clearer view of the assumptions.',
    );
    expect(
      screen.getByRole('link', { name: 'Download the full assumptions specification' }),
    ).toHaveAttribute('download', 'ASSUMPTIONS.md');
  });
  it('handles unknown addresses without losing the shell', async () => {
    setup();
    window.history.replaceState({}, '', '/missing');
    render(<App />);
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Page not found');
    expect(screen.getByRole('link', { name: 'Return to Command Center' })).toHaveAttribute(
      'href',
      '/',
    );
    await screen.findByText('API connected');
  });
  it('recovers a failed scenarios request with a visible retry', async () => {
    setup();
    let attempts = 0;
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>((input) => {
        if (requestUrl(input).includes('/health'))
          return Promise.resolve(
            new Response(JSON.stringify({ status: 'ok', service: 'heliomind-api' })),
          );
        attempts += 1;
        return Promise.resolve(
          attempts === 1
            ? new Response('Unavailable', { status: 503 })
            : new Response(JSON.stringify({ scenarios: saved })),
        );
      }),
    );
    const user = userEvent.setup();
    render(<App />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Scenarios could not be loaded');
    await user.click(screen.getByRole('button', { name: 'Retry' }));
    expect(await screen.findByRole('option', { name: 'Saved household' })).toBeInTheDocument();
    expect(screen.getByRole('combobox')).toBeEnabled();
  });
  it('aborts both shell requests when unmounted', () => {
    setup();
    const mock = vi.fn<typeof fetch>(() => new Promise<Response>(() => {}));
    vi.stubGlobal('fetch', mock);
    const { unmount } = render(<App />);
    unmount();
    expect(mock.mock.calls).toHaveLength(2);
    expect(mock.mock.calls.every((call) => call[1]?.signal?.aborted)).toBe(true);
  });
  it('renders without route animation when reduced motion is requested', async () => {
    setup();
    vi.stubGlobal(
      'matchMedia',
      vi.fn((query: string) => ({
        matches: query.includes('prefers-reduced-motion'),
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
      })),
    );
    render(<App />);
    await act(async () => {
      await Promise.resolve();
    });
    // Live browser verification also checks the motion preference and computed CSS.
    expect(document.querySelector('[data-reduced-motion]')).toHaveAttribute(
      'data-reduced-motion',
      'true',
    );
  });
});
