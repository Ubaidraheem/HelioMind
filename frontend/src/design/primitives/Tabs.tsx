import { useId, useRef, type ReactNode } from 'react';

export interface TabItem {
  id: string;
  label: string;
  content: ReactNode;
  disabled?: boolean;
}
export function Tabs({
  label,
  items,
  value,
  onChange,
}: {
  label: string;
  items: readonly TabItem[];
  value: string;
  onChange: (value: string) => void;
}) {
  const prefix = useId();
  const buttons = useRef(new Map<string, HTMLButtonElement>());
  const active =
    items.find((item) => item.id === value && !item.disabled) ??
    items.find((item) => !item.disabled);
  return (
    <div className="tabs">
      <div className="tab-list" role="tablist" aria-label={label}>
        {items.map((item) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            id={`${prefix}-${item.id}`}
            aria-controls={`${prefix}-${item.id}-panel`}
            aria-selected={active?.id === item.id}
            tabIndex={active?.id === item.id ? 0 : -1}
            disabled={item.disabled}
            ref={(node) => {
              if (node) buttons.current.set(item.id, node);
              else buttons.current.delete(item.id);
            }}
            onClick={() => {
              onChange(item.id);
            }}
            onKeyDown={(event) => {
              if (!['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(event.key)) return;
              event.preventDefault();
              const enabled = items.filter((tab) => !tab.disabled);
              const index = enabled.findIndex((tab) => tab.id === item.id);
              const nextIndex =
                event.key === 'Home'
                  ? 0
                  : event.key === 'End'
                    ? enabled.length - 1
                    : (index + (event.key === 'ArrowRight' ? 1 : -1) + enabled.length) %
                      enabled.length;
              const next = enabled[nextIndex];
              if (next) {
                onChange(next.id);
                buttons.current.get(next.id)?.focus();
              }
            }}
          >
            {item.label}
          </button>
        ))}
      </div>
      {items.map((item) => (
        <div
          key={item.id}
          id={`${prefix}-${item.id}-panel`}
          role="tabpanel"
          aria-labelledby={`${prefix}-${item.id}`}
          tabIndex={0}
          hidden={active?.id !== item.id}
          className="tab-panel"
        >
          {item.content}
        </div>
      ))}
    </div>
  );
}
