import { createStore } from 'zustand/vanilla';
import { useStore } from 'zustand';
import { createJSONStorage, persist, type StateStorage } from 'zustand/middleware';
import { produce, type Draft } from 'immer';
import { z } from 'zod';
import { siteStructure, type Site, type Run, type CatalogEntry } from '../../lib/domain';
import {
  compactComparison,
  summarySchema,
  type Comparison,
  type ComparisonSummary,
} from '../../lib/planning-api';
import { errorsFor, runStructure, type RunSettings } from './validation';

const storageKey = 'heliomind-wizard-v1';
function today(): string {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Karachi',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(new Date());
  return ['year', 'month', 'day']
    .map((type) => parts.find((part) => part.type === type)?.value ?? '')
    .join('-');
}
const newRun = (): RunSettings => ({
  name: 'My energy plan',
  date: today(),
  mode: 'balanced',
  seed: 42,
  offline: true,
  grid_outages: [],
});
interface RunBackup {
  count: number;
  runs: Run[];
}
interface PersistedDraft {
  step: number;
  presetId: string | null;
  site: Site | null;
  run: RunSettings;
  rawFields: Record<string, string>;
  savedSiteId: string | null;
  runBackups: Record<string, RunBackup>;
  summary: ComparisonSummary | null;
}
export interface WizardState extends PersistedDraft {
  revision: number;
  comparison: Comparison | null;
  phase: 'idle' | 'saving' | 'comparing';
  storageWarning: string | null;
  selectPreset: (site: Site) => void;
  editSite: (recipe: (site: Draft<Site>) => void) => void;
  editRun: (recipe: (run: Draft<RunSettings>) => void) => void;
  setNumber: (path: string, value: string) => void;
  resizeGroup: (index: number, count: number, template?: CatalogEntry) => void;
  removeItem: (path: string, index: number) => void;
  goTo: (step: number) => void;
  reset: () => void;
  setPhase: (phase: WizardState['phase']) => void;
  markSaved: (id: string) => void;
  complete: (comparison: Comparison) => void;
}
const persistedSchema = z.strictObject({
  step: z.number().int().min(0).max(5),
  presetId: z.string().nullable(),
  site: siteStructure.nullable(),
  run: runStructure,
  rawFields: z.record(z.string(), z.string()),
  savedSiteId: z.string().nullable(),
  runBackups: z.record(
    z.string(),
    z.object({ count: z.number().positive(), runs: z.array(z.unknown()) }),
  ),
  summary: summarySchema.nullable(),
});
function putNumber(target: unknown, path: string[], value: number): void {
  const key = path[0];
  if (
    key === undefined ||
    target === null ||
    typeof target !== 'object' ||
    !Object.hasOwn(target, key) ||
    key === '__proto__' ||
    key === 'constructor'
  )
    throw new Error('Unknown numeric field.');
  const record = target as Record<string, unknown>;
  if (path.length === 1) {
    if (typeof record[key] !== 'number') throw new Error('Not a numeric field.');
    record[key] = value;
  } else putNumber(record[key], path.slice(1), value);
}
export function createWizardStore(storage?: StateStorage) {
  let warning: string | null = null;
  const safe: StateStorage = {
    getItem: (key) => {
      try {
        return (storage ?? window.localStorage).getItem(key);
      } catch {
        warning = 'Browser storage is unavailable. Keep this tab open to preserve your draft.';
        return null;
      }
    },
    setItem: (key, value) => {
      try {
        return (storage ?? window.localStorage).setItem(key, value);
      } catch {
        warning = 'Your draft is kept in this tab, but could not be stored for refresh.';
      }
    },
    removeItem: (key) => {
      try {
        return (storage ?? window.localStorage).removeItem(key);
      } catch {
        warning = 'The saved draft could not be cleared from browser storage.';
      }
    },
  };
  const initial = (): PersistedDraft => ({
    step: 0,
    presetId: null,
    site: null,
    run: newRun(),
    rawFields: {},
    savedSiteId: null,
    runBackups: {},
    summary: null,
  });
  const store = createStore<WizardState>()(
    persist(
      (set, get) => ({
        ...initial(),
        revision: 0,
        comparison: null,
        phase: 'idle',
        storageWarning: null,
        selectPreset: (preset) => {
          if (get().phase !== 'idle') return;
          const id = `site-${crypto.randomUUID()}`;
          set({
            ...initial(),
            site: { ...structuredClone(preset), id },
            presetId: preset.id,
            run: { ...newRun(), name: `${preset.name} plan` },
            revision: get().revision + 1,
            comparison: null,
            storageWarning: warning,
          });
        },
        editSite: (recipe) => {
          const state = get();
          if (!state.site || state.phase !== 'idle') return;
          const site = produce(state.site, recipe);
          const backups = { ...state.runBackups };
          const replaced: string[] = [];
          state.site.appliances.forEach((before, index) => {
            const after = site.appliances[index];
            if (!after || before.kind !== after.kind || before.flexibility !== after.flexibility) {
              Reflect.deleteProperty(backups, before.id);
              if (before.kind !== after?.kind) replaced.push(`site.appliances.${String(index)}.`);
            } else if (before.id !== after.id) {
              const backup = backups[before.id];
              if (backup) backups[after.id] = backup;
              Reflect.deleteProperty(backups, before.id);
            }
          });
          set({
            site,
            rawFields: Object.fromEntries(
              Object.entries(state.rawFields).filter(([path]) => {
                if (replaced.some((prefix) => path.startsWith(prefix) && !path.endsWith('.count')))
                  return false;
                if (!path.startsWith('site.')) return true;
                let value: unknown = site;
                for (const key of path.slice(5).split('.')) {
                  if (value === null || typeof value !== 'object' || !Object.hasOwn(value, key))
                    return false;
                  value = (value as Record<string, unknown>)[key];
                }
                return typeof value === 'number';
              }),
            ),
            runBackups: backups,
            revision: state.revision + 1,
            summary: null,
            comparison: null,
            storageWarning: warning,
          });
        },
        editRun: (recipe) => {
          const state = get();
          if (state.phase !== 'idle') return;
          set({
            run: produce(state.run, recipe),
            revision: state.revision + 1,
            summary: null,
            comparison: null,
            storageWarning: warning,
          });
        },
        setNumber: (path, text) => {
          const state = get();
          if (state.phase !== 'idle') return;
          const value = Number(text);
          const raw = { ...state.rawFields };
          if (!text.trim() || !Number.isFinite(value)) {
            raw[path] = text;
            set({ rawFields: raw, revision: state.revision + 1, summary: null, comparison: null });
            return;
          }
          Reflect.deleteProperty(raw, path);
          const site = state.site ? structuredClone(state.site) : null;
          const run = structuredClone(state.run);
          if (path.startsWith('site.') && site) putNumber(site, path.slice(5).split('.'), value);
          else if (path.startsWith('run.')) putNumber(run, path.slice(4).split('.'), value);
          else throw new Error('Unknown field scope.');
          // Cooling capacity/COP and rated electrical watts remain the same editable physical identity.
          const match =
            /^site\.appliances\.(\d+)\.(?:rated_watts|ac\.(?:cooling_capacity_kw|cop))$/.exec(path);
          if (match && site) {
            const group = site.appliances[Number(match[1])];
            if (group?.ac) {
              if (path.endsWith('rated_watts')) {
                const cooling = (value * group.ac.cop) / 1000;
                if (Number.isFinite(cooling)) group.ac.cooling_capacity_kw = cooling;
              } else {
                const watts = (group.ac.cooling_capacity_kw / group.ac.cop) * 1000;
                if (Number.isFinite(watts)) group.rated_watts = watts;
              }
            }
          }
          set({
            site,
            run,
            rawFields: raw,
            revision: state.revision + 1,
            summary: null,
            comparison: null,
            storageWarning: warning,
          });
        },
        resizeGroup: (index, count, template) => {
          const state = get();
          if (!state.site || state.phase !== 'idle') return;
          const site = structuredClone(state.site);
          const group = site.appliances[index];
          if (!group) return;
          const backups = { ...state.runBackups };
          const old = group.count;
          if (group.flexibility === 'shiftable') {
            if (old > 0 && Number.isInteger(old))
              backups[group.id] = { count: old, runs: structuredClone(group.runs) };
            if (count === 0) group.runs = [];
            else if (count > 0 && Number.isInteger(count)) {
              const base =
                old > 0 && Number.isInteger(old)
                  ? { count: old, runs: group.runs }
                  : (backups[group.id] ??
                    (template ? { count: 1, runs: template.runs } : undefined));
              if (base)
                group.runs = base.runs.map((run) => ({
                  ...run,
                  energy_per_run_kwh: (run.energy_per_run_kwh * count) / base.count,
                  power_profile_kw:
                    run.power_profile_kw?.map((power) => (power * count) / base.count) ?? null,
                }));
            }
          }
          group.count = count;
          const raw = { ...state.rawFields };
          Reflect.deleteProperty(raw, `site.appliances.${String(index)}.count`);
          set({
            site,
            rawFields: raw,
            runBackups: backups,
            revision: state.revision + 1,
            summary: null,
            comparison: null,
          });
        },
        removeItem: (path, index) => {
          const state = get();
          if (state.phase !== 'idle') return;
          const root = {
            site: state.site ? structuredClone(state.site) : null,
            run: structuredClone(state.run),
          };
          let target: unknown = root;
          for (const key of path.split('.')) {
            if (target === null || typeof target !== 'object' || !Object.hasOwn(target, key))
              return;
            target = (target as Record<string, unknown>)[key];
          }
          if (!Array.isArray(target)) return;
          target.splice(index, 1);
          const raw: Record<string, string> = {};
          for (const [key, value] of Object.entries(state.rawFields)) {
            if (!key.startsWith(path + '.')) {
              raw[key] = value;
              continue;
            }
            const suffix = key.slice(path.length + 1).split('.');
            const oldIndex = Number(suffix[0]);
            if (oldIndex === index) continue;
            if (oldIndex > index) suffix[0] = String(oldIndex - 1);
            raw[path + '.' + suffix.join('.')] = value;
          }
          set({
            ...root,
            rawFields: raw,
            revision: state.revision + 1,
            summary: null,
            comparison: null,
          });
        },
        goTo: (step) => {
          const state = get();
          if (state.phase !== 'idle' || step < 0 || step > 5) return;
          const errors = errorsFor(state.site, state.run, state.rawFields);
          if (step <= state.step || !errors.some((error) => error.step < step)) set({ step });
        },
        reset: () => {
          if (get().phase === 'idle')
            set({ ...initial(), revision: get().revision + 1, comparison: null });
        },
        setPhase: (phase) => {
          set({ phase });
        },
        markSaved: (id) => {
          set({ savedSiteId: id });
        },
        complete: (comparison) => {
          set({ summary: compactComparison(comparison), comparison, phase: 'idle' });
        },
      }),
      {
        name: storageKey,
        version: 1,
        storage: createJSONStorage(() => safe),
        onRehydrateStorage: () => (_state, error) => {
          if (error)
            warning = 'The saved draft could not be read. Choose a preset to start a new draft.';
        },
        partialize: (state) => ({
          step: state.step,
          presetId: state.presetId,
          site: state.site,
          run: state.run,
          rawFields: state.rawFields,
          savedSiteId: state.savedSiteId,
          runBackups: state.runBackups,
          summary: state.summary,
        }),
        merge: (saved, current) => {
          const parsed = persistedSchema.safeParse(saved);
          if (!parsed.success) {
            if (saved !== undefined)
              warning = 'The saved draft could not be read. Choose a preset to start a new draft.';
            return { ...current, storageWarning: warning };
          }
          // Validate hidden run backups with the same structural schema as group runs before use.
          const backups: Record<string, RunBackup> = {};
          for (const [key, value] of Object.entries(parsed.data.runBackups)) {
            const template = siteStructure.shape.appliances.element.shape.runs.safeParse(
              value.runs,
            );
            if (template.success) backups[key] = { count: value.count, runs: template.data };
          }
          return {
            ...current,
            ...parsed.data,
            runBackups: backups,
            storageWarning: warning,
            phase: 'idle',
            comparison: null,
          };
        },
      },
    ),
  );
  return { store, getStorageWarning: () => warning };
}
const live = createWizardStore();
export const wizardStore = live.store;
export const getStorageWarning = live.getStorageWarning;
export function useWizard() {
  return useStore(wizardStore);
}
