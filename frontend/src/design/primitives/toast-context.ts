import { createContext, useContext } from 'react';

export interface ToastItem {
  id: number;
  message: string;
}
export interface ToastContextValue {
  notify: (message: string) => void;
}
export const ToastContext = createContext<ToastContextValue | null>(null);
export function useToast(): ToastContextValue {
  const context = useContext(ToastContext);
  if (!context) throw new Error('ToastProvider is required.');
  return context;
}
