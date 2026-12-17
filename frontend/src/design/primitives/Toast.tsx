import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react';
import { Check, X } from 'lucide-react';
import { ToastContext, type ToastItem } from './toast-context';

export function Toast({ message, onDismiss }: { message: string; onDismiss: () => void }) {
  const [paused, setPaused] = useState(false);
  useEffect(() => {
    if (paused) return;
    const timer = window.setTimeout(onDismiss, 8000);
    return () => {
      window.clearTimeout(timer);
    };
  }, [onDismiss, paused]);
  return (
    <div
      className="toast"
      onMouseEnter={() => {
        setPaused(true);
      }}
      onMouseLeave={() => {
        setPaused(false);
      }}
      onFocus={() => {
        setPaused(true);
      }}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) setPaused(false);
      }}
    >
      <Check size={18} aria-hidden="true" />
      <span>{message}</span>
      <button type="button" aria-label="Dismiss notification" onClick={onDismiss}>
        <X size={16} aria-hidden="true" />
      </button>
    </div>
  );
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const nextId = useRef(0);
  const notify = useCallback((message: string) => {
    nextId.current += 1;
    const id = nextId.current;
    setItems((previous) => [...previous, { id, message }].slice(-3));
  }, []);
  return (
    <ToastContext.Provider value={{ notify }}>
      {children}
      <div className="toast-region" role="status" aria-live="polite" aria-label="Notifications">
        {items.map((item) => (
          <Toast
            key={item.id}
            message={item.message}
            onDismiss={() => {
              setItems((previous) => previous.filter((value) => value.id !== item.id));
            }}
          />
        ))}
      </div>
    </ToastContext.Provider>
  );
}
