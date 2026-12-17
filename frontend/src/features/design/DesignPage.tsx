import { useState } from 'react';
import { ArrowRight, Check, HelpCircle, Leaf, Sun } from 'lucide-react';
import { tokens, textPairs } from '../../design/tokens';
import { contrastRatio } from '../../design/contrast';
import { LogoMark } from '../../design/LogoMark';
import { Badge } from '../../design/primitives/Badge';
import { Button } from '../../design/primitives/Button';
import { Card } from '../../design/primitives/Card';
import { EmptyState } from '../../design/primitives/EmptyState';
import { Select } from '../../design/primitives/Select';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';
import { Skeleton } from '../../design/primitives/Skeleton';
import { Slider } from '../../design/primitives/Slider';
import { Stat } from '../../design/primitives/Stat';
import { Stepper } from '../../design/primitives/Stepper';
import { Tabs } from '../../design/primitives/Tabs';
import { Tooltip } from '../../design/primitives/Tooltip';
import { useToast } from '../../design/primitives/toast-context';

export function DesignPage() {
  const [tab, setTab] = useState('balanced');
  const [temperature, setTemperature] = useState(26);
  const [mode, setMode] = useState('balanced');
  const [step, setStep] = useState(0);
  const { notify } = useToast();
  const palette = Object.entries(tokens.colors).filter(([, color]) => color.startsWith('#'));
  return (
    <div className="design-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">THE HELIOMIND DESIGN LANGUAGE</p>
          <h1 tabIndex={-1}>Quietly precise. Clearly human.</h1>
          <p className="page-description">
            A living collection of the details that hold the workspace together.
          </p>
        </div>
        <Badge>Design system</Badge>
      </div>
      <Card className="design-intro">
        <LogoMark size={52} />
        <div>
          <h2>Room to breathe. Clarity to decide.</h2>
          <p>Light surfaces, purposeful color and controls that feel familiar.</p>
        </div>
        <span className="design-version">FOUNDATIONS & COMPONENTS</span>
      </Card>
      <section aria-labelledby="palette-heading">
        <div className="gallery-heading">
          <span className="eyebrow">01 / FOUNDATIONS</span>
          <h2 id="palette-heading">An optimistic palette.</h2>
          <p>Slate keeps text calm and readable. Cyan brings the workspace into focus.</p>
        </div>
        <Card className="palette-card">
          <div className="palette-grid">
            {palette.map(([name, color]) => (
              <div className="color-swatch" key={name}>
                {name === 'midnight' ? (
                  <div className="swatch-sample swatch-logo">
                    <LogoMark size={26} />
                  </div>
                ) : (
                  <div className="swatch-sample" style={{ backgroundColor: color }} />
                )}
                <strong>{name}</strong>
                <code>{color}</code>
              </div>
            ))}
          </div>
          <p className="gallery-note">
            Bright cyan is for fills and graphic accents. Small cyan text uses the darker textAccent
            token on white. Bright cyan figures appear only at large sizes on dark slate. Midnight
            stays inside the logo; energy colors keep their labels.
          </p>
          <a className="text-link" href="#contrast-heading">
            Accessible cyan link · contrast checked below
          </a>
        </Card>
      </section>
      <section aria-labelledby="type-heading">
        <div className="gallery-heading">
          <span className="eyebrow">02 / TYPOGRAPHY</span>
          <h2 id="type-heading">Warm words. Precise figures.</h2>
        </div>
        <div className="gallery-grid">
          <Card className="type-specimen">
            <span className="eyebrow">PLUS JAKARTA SANS</span>
            <p className="type-heading-sample">
              Energy, with
              <br />
              perspective.
            </p>
            <p className="gallery-note">Headings · variable weight · locally bundled</p>
          </Card>
          <Card className="type-specimen">
            <span className="eyebrow">INTER</span>
            <p className="type-body-sample">
              Good decisions start with clear information. Every number needs its context.
            </p>
            <p className="figure type-numerals">0123456789</p>
            <p className="gallery-note">Body · tabular numerals · locally bundled</p>
          </Card>
        </div>
      </section>
      <section aria-labelledby="components-heading">
        <div className="gallery-heading">
          <span className="eyebrow">03 / INTERACTION</span>
          <h2 id="components-heading">Small details. Considered states.</h2>
          <p>
            These controls are interactive design previews. They do not run or change a simulation.
          </p>
        </div>
        <div className="gallery-grid">
          <Card className="demo-card">
            <h3>Buttons & feedback</h3>
            <div className="demo-row">
              <Button
                onClick={() => {
                  notify('Design preview notification. No scenario was changed.');
                }}
              >
                Preview toast
                <ArrowRight size={16} aria-hidden="true" />
              </Button>
              <Button
                variant="secondary"
                onClick={() => {
                  notify('Secondary action preview.');
                }}
              >
                Secondary
              </Button>
              <Button
                variant="ghost"
                onClick={() => {
                  notify('Quiet action preview.');
                }}
              >
                Quiet action
              </Button>
            </div>
            <div className="demo-row">
              <Button disabled>Unavailable</Button>
              <Button loading>Working</Button>
              <Tooltip label="A plan uses the same forecast as its simulated weather.">
                <HelpCircle size={18} aria-hidden="true" />
              </Tooltip>
            </div>
            <h3>Badges</h3>
            <div className="demo-row">
              <Badge>Balanced</Badge>
              <Badge tone="solar">Solar</Badge>
              <Badge tone="battery">Battery</Badge>
              <Badge tone="peak">Peak period</Badge>
              <SimulatedBadge />
            </div>
          </Card>
          <Card className="demo-card">
            <h3>Labelled inputs</h3>
            <Select
              label="Preview mode"
              value={mode}
              onChange={(event) => {
                setMode(event.currentTarget.value);
              }}
              hint="Design preview only; no model is changed."
            >
              <option value="cost_saver">Cost Saver</option>
              <option value="balanced">Balanced</option>
              <option value="comfort_first">Comfort First</option>
              <option value="eco">Eco</option>
              <option value="outage_ready">Outage Ready</option>
            </Select>
            <Slider
              label="Preview setpoint"
              min={22}
              max={30}
              step={0.5}
              value={temperature}
              unit="°C"
              onChange={setTemperature}
            />
          </Card>
          <Card className="demo-card">
            <h3>Tabs</h3>
            <Tabs
              label="Preview strategy tabs"
              value={tab}
              onChange={setTab}
              items={[
                {
                  id: 'balanced',
                  label: 'Balanced',
                  content: (
                    <p>Make cost and comfort visible together. This panel is a design specimen.</p>
                  ),
                },
                {
                  id: 'eco',
                  label: 'Eco',
                  content: (
                    <p>
                      Give energy choices a clear visual language. No result is implied by this
                      preview.
                    </p>
                  ),
                },
                {
                  id: 'ready',
                  label: 'Outage Ready',
                  content: <p>Keep priorities easy to understand, even when conditions change.</p>,
                },
              ]}
            />
          </Card>
          <Card className="demo-card">
            <h3>Progress</h3>
            <Stepper
              steps={['Configure', 'Review', 'Ready']}
              current={step}
              onStepChange={setStep}
            />
            <p className="gallery-note">
              Select a step to preview the current state. This is not the setup wizard.
            </p>
          </Card>
        </div>
      </section>
      <section aria-labelledby="states-heading">
        <div className="gallery-heading">
          <span className="eyebrow">04 / INFORMATION</span>
          <h2 id="states-heading">Honest, at every stage.</h2>
        </div>
        <div className="gallery-grid">
          <Stat
            emphasis
            label="Gross bill preview"
            value="—"
            unit="PKR"
            description="No simulation loaded. A real figure will include its context."
          />
          <Card className="demo-card">
            <div className="section-header">
              <h3>Loading state</h3>
              <Badge>Preview</Badge>
            </div>
            <Skeleton label="Preview loading state" />
            <div className="skeleton-row">
              <Skeleton label="Preview loading detail" />
              <Skeleton label="Preview loading detail" />
            </div>
          </Card>
          <Card className="gallery-empty">
            <EmptyState
              title="A little space for what comes next."
              description="Empty states explain the next step without inventing results."
              icon={<Leaf size={28} />}
              action={
                <Button
                  variant="secondary"
                  onClick={() => {
                    notify('Empty state action preview.');
                  }}
                >
                  Preview action
                </Button>
              }
            />
          </Card>
          <Card className="demo-card">
            <h3>Cards & information</h3>
            <div className="information-block">
              <Sun size={22} aria-hidden="true" />
              <div>
                <h4>Always in context</h4>
                <p>
                  Every simulated figure carries a label. Every plan keeps its assumptions within
                  reach.
                </p>
              </div>
            </div>
            <div className="demo-row">
              <SimulatedBadge />
              <span className="gallery-note">
                <Check size={14} aria-hidden="true" />
                Keyboard accessible controls
              </span>
            </div>
          </Card>
        </div>
      </section>
      <section aria-labelledby="contrast-heading">
        <div className="gallery-heading">
          <span className="eyebrow">05 / ACCESSIBILITY</span>
          <h2 id="contrast-heading">Readable by design.</h2>
          <p>Normal-text pairs meet a minimum 4.5:1 contrast ratio. Focus rings remain visible.</p>
        </div>
        <Card className="contrast-card">
          <div className="table-scroll">
            <table>
              <caption className="sr-only">
                WCAG contrast ratios for actual text token pairs
              </caption>
              <thead>
                <tr>
                  <th scope="col">Text pairing</th>
                  <th scope="col">Contrast</th>
                  <th scope="col">WCAG AA</th>
                </tr>
              </thead>
              <tbody>
                {textPairs.map((pair) => {
                  const ratio = contrastRatio(pair.foreground, pair.background);
                  return (
                    <tr key={pair.name}>
                      <th scope="row">{pair.name}</th>
                      <td className="figure">{ratio.toFixed(2)}:1</td>
                      <td>{ratio >= 4.5 ? 'Pass' : 'Needs review'}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      </section>
    </div>
  );
}
