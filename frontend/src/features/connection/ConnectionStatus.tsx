import { useEffect, useState } from 'react';
import { RotateCw } from 'lucide-react';
import { getHealth } from '../../lib/api';
import { Button } from '../../design/primitives/Button';

type Connection =
  { status: 'checking' } | { status: 'connected' } | { status: 'error'; message: string };
export function ConnectionStatus() {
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
        if (active)
          setConnection({
            status: 'error',
            message: controller.signal.aborted
              ? 'The connection timed out. Check that the API is running and try again.'
              : error instanceof Error
                ? error.message
                : 'Unable to reach the API. Please try again.',
          });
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
    <div className="connection-status">
      <div className="connection-line">
        <span className={`connection-dot connection-${connection.status}`} aria-hidden="true" />
        <span role="status">{label}</span>
        <Button
          variant="ghost"
          aria-label="Check connection"
          title="Check connection"
          disabled={connection.status === 'checking'}
          onClick={() => {
            setConnection({ status: 'checking' });
            setAttempt((value) => value + 1);
          }}
        >
          <RotateCw size={14} aria-hidden="true" />
        </Button>
      </div>
      {connection.status === 'error' && <p role="alert">{connection.message}</p>}
    </div>
  );
}
