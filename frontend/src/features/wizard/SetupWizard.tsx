import { useEffect, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, Play, RotateCcw } from 'lucide-react';
import { Button } from '../../design/primitives/Button';
import { Card } from '../../design/primitives/Card';
import { Skeleton } from '../../design/primitives/Skeleton';
import { Stepper } from '../../design/primitives/Stepper';
import { compareSite, PlanningError, saveSite } from '../../lib/planning-api';
import { FieldErrorsContext } from './field-errors';
import { getStorageWarning, useWizard, wizardStore } from './store';
import { errorsFor, stepFor, stepNames, type FieldError } from './validation';
import { useWizardResources } from './resources';
import { SiteStep } from './SiteStep';
import { AppliancesStep } from './AppliancesStep';
import { AssetsStep } from './AssetsStep';
import { TariffStep } from './TariffStep';
import { ComfortStep } from './ComfortStep';
import { ReviewStep } from './ReviewStep';
import { ResultSummary } from './ResultSummary';
import './wizard.css';

const isCancelled = (request: AbortController): boolean => request.signal.aborted;
const titles = [
  'A plan shaped around your space.',
  'The loads that make your day.',
  'Make room for solar and storage.',
  'Find your tariff’s rhythm.',
  'Comfort, on your terms.',
  'Review your energy day.',
];
function serverPath(field: string): string {
  const normalized = field.replace(/^body\./, '');
  const scenario = normalized.startsWith('scenario.');
  let path = normalized.replace(/^scenario\./, '');
  if (path === 'site' || path.startsWith('site.')) return path;
  if (scenario) {
    path = path.replace(/^start_date$/, 'date').replace(/^random_seed$/, 'seed');
    return path === 'id' ? 'site.id' : 'run.' + path;
  }
  if (
    [
      'id',
      'name',
      'location',
      'zones',
      'appliances',
      'solar',
      'battery',
      'inverter_ac_limit_kw',
      'tariff',
    ].includes(path.split('.')[0] ?? '')
  )
    return 'site.' + path;
  path = path.replace(/^start_date$/, 'date').replace(/^random_seed$/, 'seed');
  return 'run.' + path;
}
export function SetupWizard() {
  const state = useWizard();
  const resources = useWizardResources();
  const [failure, setFailure] = useState<{
    revision: number;
    message: string;
    fields: FieldError[];
  } | null>(null);
  const [resetting, setResetting] = useState(false);
  const controller = useRef<AbortController | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const busy = state.phase !== 'idle';
  const errors = errorsFor(state.site, state.run, state.rawFields);
  const activeFailure = failure?.revision === state.revision ? failure : null;
  const allErrors = [...errors, ...(activeFailure?.fields ?? [])];
  const currentErrors = allErrors.filter((error) => error.step === state.step);
  const precedingErrors = allErrors.filter((error) => error.step < state.step);
  const warning = getStorageWarning() ?? state.storageWarning;
  useEffect(
    () => () => {
      controller.current?.abort();
      wizardStore.getState().setPhase('idle');
    },
    [],
  );
  useEffect(() => {
    if (state.summary) document.getElementById('result-heading')?.focus();
  }, [state.summary]);
  function navigate(index: number) {
    state.goTo(index);
    requestAnimationFrame(() => heading.current?.focus());
  }
  async function run() {
    if (errors.length || !state.site || busy) return;
    const request = new AbortController();
    controller.current = request;
    const site = structuredClone(state.site);
    const settings = structuredClone(state.run);
    const revision = state.revision;
    setFailure(null);
    state.setPhase('saving');
    try {
      const saved = await saveSite(site, state.savedSiteId, request.signal);
      if (isCancelled(request)) return;
      wizardStore.getState().markSaved(saved.id);
      wizardStore.getState().setPhase('comparing');
      const result = await compareSite(saved, settings, request.signal);
      if (!isCancelled(request) && wizardStore.getState().revision === revision)
        wizardStore.getState().complete(result);
    } catch (error) {
      if (!isCancelled(request)) {
        const fields =
          error instanceof PlanningError
            ? error.details.map((detail) => {
                const path = serverPath(detail.field);
                return { path, message: detail.message, step: stepFor(path) };
              })
            : [];
        setFailure({
          revision,
          message:
            error instanceof Error
              ? error.message
              : 'The request could not complete. Your draft is safe.',
          fields,
        });
      }
    } finally {
      if (controller.current === request) {
        controller.current = null;
        wizardStore.getState().setPhase('idle');
      }
    }
  }
  return (
    <div className="wizard-page">
      <div className="page-heading">
        <span className="eyebrow">CONFIGURE YOUR SPACE</span>
        <h1 tabIndex={-1}>Welcome and Setup Wizard</h1>
        <p>Six small steps. One transparent energy plan.</p>
      </div>
      {warning && (
        <p className="notice" role="status">
          {warning}
        </p>
      )}
      <Card className="wizard-progress">
        <Stepper
          steps={stepNames}
          current={state.step}
          onStepChange={navigate}
          canSelect={(index) =>
            !busy && (index <= state.step || !errors.some((e) => e.step < index))
          }
        />
      </Card>
      <div className="wizard-step-heading">
        <div>
          <span className="eyebrow">
            STEP {state.step + 1} OF 6 · {stepNames[state.step]}
          </span>
          <h2 ref={heading} tabIndex={-1}>
            {titles[state.step]}
          </h2>
        </div>
        {state.site && !busy && (
          <Button
            variant="ghost"
            onClick={() => {
              setResetting(true);
            }}
          >
            <RotateCcw size={14} aria-hidden="true" />
            Start over
          </Button>
        )}
      </div>
      {resetting && (
        <Card className="notice">
          <p>Discard this browser draft and its results? Saved API sites remain available.</p>
          <Button
            onClick={() => {
              state.reset();
              setResetting(false);
              setFailure(null);
            }}
          >
            Discard draft
          </Button>
          <Button
            variant="ghost"
            onClick={() => {
              setResetting(false);
            }}
          >
            Keep draft
          </Button>
        </Card>
      )}
      {resources.loading ? (
        <Card className="wizard-section">
          <Skeleton label="Loading presets and appliance estimates" />
          <p>Loading your starting points…</p>
        </Card>
      ) : resources.error ? (
        <Card className="wizard-section" role="alert">
          <h3>We couldn’t load the starting points.</h3>
          <p>{resources.error}</p>
          <Button onClick={resources.retry}>Retry catalog</Button>
        </Card>
      ) : (
        <FieldErrorsContext.Provider value={allErrors}>
          <fieldset disabled={busy} className="wizard-fieldset" aria-label={stepNames[state.step]}>
            {state.step === 0 && <SiteStep presets={resources.presets} />}
            {state.step === 1 && <AppliancesStep catalog={resources.catalog} />}
            {state.step === 2 && <AssetsStep />}
            {state.step === 3 && <TariffStep />}
            {state.step === 4 && <ComfortStep />}
            {state.step === 5 && <ReviewStep />}
          </fieldset>
        </FieldErrorsContext.Provider>
      )}
      {activeFailure && (
        <Card className="notice" role="alert">
          <div>
            <h3>Comparison needs attention</h3>
            <p>{activeFailure.message}</p>
            {activeFailure.fields.length > 0 && (
              <ul>
                {activeFailure.fields.map((error) => (
                  <li key={error.path}>
                    <button
                      className="text-link"
                      onClick={() => {
                        navigate(error.step);
                      }}
                    >
                      {error.path}: {error.message}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </Card>
      )}
      {precedingErrors.length > 0 && (
        <Card className="notice" role="alert">
          <p>Earlier steps need attention before you continue.</p>
          {[...new Set(precedingErrors.map((error) => error.step))].map((step) => (
            <Button
              key={step}
              variant="secondary"
              onClick={() => {
                navigate(step);
              }}
            >
              Review {stepNames[step]}
            </Button>
          ))}
        </Card>
      )}
      {busy && (
        <Card className="run-progress" role="status" aria-live="polite">
          <h3>{state.phase === 'saving' ? 'Saving your site…' : 'Simulating four strategies…'}</h3>
          <p>
            Running the same 96 intervals with shared physics and forecast weather. Cold requests
            can take a few seconds.
          </p>
          <Skeleton label="Computing comparison" />
          <Button
            variant="ghost"
            onClick={() => {
              controller.current?.abort();
              state.setPhase('idle');
              setFailure({
                revision: state.revision,
                message: 'Run cancelled. Your draft is safe; the site may already be saved.',
                fields: [],
              });
            }}
          >
            Cancel request
          </Button>
        </Card>
      )}
      {!resources.loading && !resources.error && (
        <div className="wizard-navigation">
          <Button
            variant="secondary"
            disabled={state.step === 0 || busy}
            onClick={() => {
              navigate(state.step - 1);
            }}
          >
            <ArrowLeft size={16} aria-hidden="true" />
            Back
          </Button>
          <div>
            <p className="field-detail" aria-live="polite">
              {currentErrors.length
                ? `${String(currentErrors.length)} ${currentErrors.length === 1 ? 'field needs' : 'fields need'} attention. Fix the errors above to continue.`
                : 'Your draft is saved in this browser.'}
            </p>
            {state.step < 5 ? (
              <Button
                disabled={currentErrors.length > 0 || precedingErrors.length > 0 || busy}
                onClick={() => {
                  navigate(state.step + 1);
                }}
              >
                Next <ArrowRight size={16} aria-hidden="true" />
              </Button>
            ) : (
              <Button
                disabled={allErrors.length > 0 || busy}
                loading={busy}
                onClick={() => {
                  void run();
                }}
              >
                <Play size={16} aria-hidden="true" />
                Run comparison
              </Button>
            )}
          </div>
        </div>
      )}
      {state.summary && <ResultSummary summary={state.summary} />}
      <p className="wizard-disclosure">
        All presets are editable estimates. Your draft stays on this device; Run saves the site
        through the API. <a href="/assumptions">Read the assumptions</a>.
      </p>
    </div>
  );
}
