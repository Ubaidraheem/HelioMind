import { useEffect, useState } from 'react';
import { z } from 'zod';
import { advisorSchema } from './explore-api';

type Result = z.infer<typeof advisorSchema>;
const failureSchema = z.object({ stream_error: z.string() });

export function useAdvisorStream(body: string | null) {
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<{
    key: string;
    value: Result | null;
    done: boolean;
    error: string | null;
  }>();
  const key = String(attempt) + '|' + (body ?? '');
  const current = state?.key === key;
  const loading = body !== null && (!current || !state.done);
  useEffect(() => {
    if (body === null) return;
    const controller = new AbortController();
    const active = () => !controller.signal.aborted;
    async function read() {
      let value: Result | null = null;
      let reader: ReadableStreamDefaultReader<Uint8Array> | undefined;
      try {
        const response = await fetch('/api/advisor/stream', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body,
          signal: controller.signal,
        });
        if (!response.ok || !response.body)
          throw new Error('Advisor stream unavailable (HTTP ' + String(response.status) + ').');
        reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        for (;;) {
          const item = await reader.read();
          if (!active()) return;
          buffer += decoder.decode(item.value, { stream: !item.done });
          const lines = buffer.split('\n');
          buffer = lines.pop() ?? '';
          for (const line of lines) {
            if (!line.trim()) continue;
            const event: unknown = JSON.parse(line);
            const failure = failureSchema.safeParse(event);
            if (failure.success) throw new Error(failure.data.stream_error);
            value = advisorSchema.parse(event);
            setState({
              key,
              value,
              done: value.options.length === value.total_options,
              error: null,
            });
          }
          if (item.done) break;
        }
        if (!value || value.options.length !== value.total_options)
          throw new Error('The advisor stream ended before all options completed.');
      } catch (error) {
        if (active())
          setState({
            key,
            value,
            done: true,
            error: error instanceof Error ? error.message : 'The advisor did not finish.',
          });
      } finally {
        reader?.releaseLock();
      }
    }
    void read();
    return () => {
      controller.abort();
    };
  }, [body, key]);
  return {
    data: state?.value ?? undefined,
    loading,
    stale: !current,
    error: current ? state.error : null,
    retry: () => {
      setAttempt((value) => value + 1);
    },
  };
}
