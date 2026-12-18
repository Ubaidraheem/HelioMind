import { createContext, useContext } from 'react';
import type { ScenarioOption } from '../lib/scenarios';

export interface ScenarioContextValue {
  scenarios: ScenarioOption[];
  selected: ScenarioOption | undefined;
  selectedId: string;
  select: (id: string) => void;
  loading: boolean;
  error: string | null;
  retry: () => void;
}
export const ScenarioContext = createContext<ScenarioContextValue | null>(null);
export function useScenarios(): ScenarioContextValue {
  const context = useContext(ScenarioContext);
  if (!context) throw new Error('ScenarioProvider is required.');
  return context;
}
