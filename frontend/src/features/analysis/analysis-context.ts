import { createContext, useContext } from 'react';
import type { Mode } from '../../lib/domain';
import type { Analysis, Strategy } from './plan-data';
export interface AnalysisState {
  data: Analysis | null;
  loading: boolean;
  error: string | null;
  retry: () => void;
  mode: Mode | null;
  changeMode: (mode: Mode) => void;
  strategy: Strategy;
  changeStrategy: (strategy: Strategy) => void;
  name: string | undefined;
}
export const AnalysisContext = createContext<AnalysisState | null>(null);
export function useAnalysis() {
  const context = useContext(AnalysisContext);
  if (!context) throw new Error('Analysis provider is missing.');
  return context;
}
