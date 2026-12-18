import { createContext, useContext } from 'react';
import type { FieldError } from './validation';
export const FieldErrorsContext = createContext<readonly FieldError[]>([]);
export function useFieldError(path: string): string | undefined {
  return useContext(FieldErrorsContext).find((error) => error.path === path)?.message;
}
