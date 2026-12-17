import { act, fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { describe, expect, it, vi } from 'vitest';
import { Button } from './Button';
import { Card } from './Card';
import { Badge } from './Badge';
import { Stat } from './Stat';
import { SimulatedBadge } from './SimulatedBadge';
import { Select } from './Select';
import { Slider } from './Slider';
import { Tabs } from './Tabs';
import { Stepper } from './Stepper';
import { Tooltip } from './Tooltip';
import { EmptyState } from './EmptyState';
import { Skeleton } from './Skeleton';
import { ToastProvider } from './Toast';
import { useToast } from './toast-context';

describe('buttons and information primitives', () => {
  it('offers a dark value panel for large cyan figures without inventing a result', () => {
    const { container } = render(<Stat label="Bill preview" value="—" unit="PKR" emphasis />);
    expect(container.querySelector('.stat')).toHaveClass('stat-emphasis');
    expect(screen.getByText('Simulated')).toBeVisible();
    expect(screen.getByText('PKR')).toBeVisible();
  });
  it('uses native keyboard activation and blocks disabled/loading actions', async () => {
    const click = vi.fn();
    const user = userEvent.setup();
    render(
      <>
        <Button onClick={click}>Run</Button>
        <Button disabled onClick={click}>
          Disabled
        </Button>
        <Button loading onClick={click}>
          Loading
        </Button>
      </>,
    );
    await user.tab();
    expect(screen.getByRole('button', { name: 'Run' })).toHaveFocus();
    await user.keyboard('{Enter}');
    await user.click(screen.getByRole('button', { name: 'Disabled' }));
    await user.click(screen.getByRole('button', { name: 'Loading' }));
    expect(click).toHaveBeenCalledOnce();
    expect(screen.getByRole('button', { name: 'Loading' })).toHaveAttribute('aria-busy', 'true');
  });
  it('defaults to a non-submitting button', () => {
    render(
      <form>
        <Button>Preview</Button>
      </form>,
    );
    expect(screen.getByRole('button')).toHaveAttribute('type', 'button');
  });
  it('retains a simulated label and a readable unit/context on every stat', () => {
    render(<Stat label="Gross bill" value="—" unit="PKR" description="No simulation loaded." />);
    expect(screen.getByText('Simulated')).toBeVisible();
    expect(screen.getByText('PKR')).toBeVisible();
    expect(screen.getByText('No simulation loaded.')).toBeVisible();
  });
  it('cards, badge tones and standalone simulated badge retain their content', () => {
    render(
      <Card aria-label="Specimen">
        <Badge tone="battery">Battery</Badge>
        <Badge tone="peak">Peak</Badge>
        <SimulatedBadge />
      </Card>,
    );
    expect(screen.getByLabelText('Specimen')).toContainElement(screen.getByText('Battery'));
    expect(screen.getByText('Peak')).toHaveClass('badge-peak');
    expect(screen.getByText('Simulated')).toBeVisible();
  });
  it('empty states expose a useful action and loading has a text alternative', async () => {
    const action = vi.fn();
    const user = userEvent.setup();
    render(
      <>
        <EmptyState
          title="Nothing selected"
          description="Choose a saved scenario."
          action={<Button onClick={action}>Choose</Button>}
        />
        <Skeleton label="Loading saved scenarios" />
      </>,
    );
    expect(screen.getByRole('heading', { name: 'Nothing selected' })).toBeVisible();
    expect(screen.getByRole('status')).toHaveTextContent('Loading saved scenarios');
    await user.click(screen.getByRole('button', { name: 'Choose' }));
    expect(action).toHaveBeenCalledOnce();
  });
});

describe('inputs, tabs and progress', () => {
  it('associates select label, error and native keyboard selection', async () => {
    const change = vi.fn();
    const user = userEvent.setup();
    render(
      <Select label="Mode" error="Select a mode." defaultValue="a" onChange={change}>
        <option value="a">Balanced</option>
        <option value="b">Eco</option>
      </Select>,
    );
    const select = screen.getByRole('combobox', { name: 'Mode' });
    expect(select).toHaveAccessibleDescription('Select a mode.');
    expect(select).toHaveAttribute('aria-invalid', 'true');
    await user.selectOptions(select, 'b');
    expect(change).toHaveBeenCalledOnce();
    expect(select).toHaveValue('b');
  });
  it('sliders expose bounds, units, steps and current controlled values', () => {
    const change = vi.fn();
    render(
      <Slider
        label="Setpoint"
        min={22}
        max={30}
        step={0.5}
        value={26}
        unit="°C"
        onChange={change}
      />,
    );
    const slider = screen.getByRole('slider', { name: 'Setpoint' });
    expect(slider).toHaveAttribute('min', '22');
    expect(slider).toHaveAttribute('max', '30');
    expect(slider).toHaveAttribute('step', '0.5');
    expect(slider).toHaveAttribute('aria-valuetext', '26 °C');
    fireEvent.change(slider, { target: { value: '27.5' } });
    expect(change).toHaveBeenCalledWith(27.5);
  });
  it('tabs wrap with arrow keys, skip disabled tabs and support Home/End', async () => {
    function Preview() {
      const [value, change] = useState('a');
      return (
        <Tabs
          label="Strategy"
          value={value}
          onChange={change}
          items={[
            { id: 'a', label: 'Balanced', content: 'Panel A' },
            { id: 'b', label: 'Unavailable', disabled: true, content: 'Panel B' },
            { id: 'c', label: 'Eco', content: 'Panel C' },
          ]}
        />
      );
    }
    const user = userEvent.setup();
    render(<Preview />);
    await user.tab();
    expect(screen.getByRole('tab', { name: 'Balanced' })).toHaveFocus();
    await user.keyboard('{ArrowRight}');
    expect(screen.getByRole('tab', { name: 'Eco' })).toHaveFocus();
    expect(screen.getByRole('tabpanel')).toHaveTextContent('Panel C');
    await user.keyboard('{ArrowRight}');
    expect(screen.getByRole('tab', { name: 'Balanced' })).toHaveFocus();
    await user.keyboard('{End}');
    expect(screen.getByRole('tab', { name: 'Eco' })).toHaveAttribute('aria-selected', 'true');
    await user.keyboard('{Home}');
    expect(screen.getByRole('tab', { name: 'Balanced' })).toHaveAttribute('tabindex', '0');
    expect(screen.getByRole('tab', { name: 'Unavailable' })).toBeDisabled();
  });
  it('separate tab sets have unique panel ids', () => {
    const items = [{ id: 'a', label: 'One', content: 'Content' }];
    render(
      <>
        <Tabs label="First" items={items} value="a" onChange={vi.fn()} />
        <Tabs label="Second" items={items} value="a" onChange={vi.fn()} />
      </>,
    );
    const panels = screen.getAllByRole('tabpanel');
    expect(panels[0]?.id).not.toBe(panels[1]?.id);
  });
  it('stepper identifies current progress and keyboard selection', async () => {
    const change = vi.fn();
    const user = userEvent.setup();
    render(<Stepper steps={['Configure', 'Review']} current={1} onStepChange={change} />);
    expect(screen.getByText('Review').closest('li')).toHaveAttribute('aria-current', 'step');
    await user.tab();
    await user.keyboard('{Enter}');
    expect(change).toHaveBeenCalledWith(0);
  });
});

describe('tooltip and notification accessibility', () => {
  it('tooltip supports focus, Escape, hover and blur', async () => {
    const user = userEvent.setup();
    render(
      <Tooltip label="Perfect foresight">
        <span>?</span>
      </Tooltip>,
    );
    await user.tab();
    expect(screen.getByRole('tooltip')).toHaveTextContent('Perfect foresight');
    expect(screen.getByRole('button')).toHaveAccessibleDescription('Perfect foresight');
    await user.keyboard('{Escape}');
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
    await user.hover(screen.getByRole('button'));
    expect(screen.getByRole('tooltip')).toBeVisible();
    await user.unhover(screen.getByRole('button'));
    expect(screen.getByRole('tooltip')).toBeVisible();
    await user.tab();
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
  });
  function NotifyPreview() {
    const { notify } = useToast();
    return (
      <Button
        onClick={() => {
          notify('Design preview only.');
        }}
      >
        Notify
      </Button>
    );
  }
  it('tooltip opens on an initial tap/click and closes on Escape', async () => {
    const user = userEvent.setup();
    render(
      <Tooltip label="Plan assumptions">
        <span>?</span>
      </Tooltip>,
    );
    await user.click(screen.getByRole('button', { name: 'Plan assumptions' }));
    expect(screen.getByRole('tooltip')).toBeVisible();
    await user.keyboard('{Escape}');
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
  });
  it('toast announces the message and can be dismissed', async () => {
    const user = userEvent.setup();
    render(
      <ToastProvider>
        <NotifyPreview />
      </ToastProvider>,
    );
    await user.click(screen.getByRole('button', { name: 'Notify' }));
    expect(screen.getByRole('status', { name: 'Notifications' })).toHaveTextContent(
      'Design preview only.',
    );
    await user.click(screen.getByRole('button', { name: 'Dismiss notification' }));
    expect(screen.queryByText('Design preview only.')).not.toBeInTheDocument();
  });
  it('toast pauses on keyboard focus and expires after focus leaves', () => {
    vi.useFakeTimers();
    render(
      <ToastProvider>
        <NotifyPreview />
      </ToastProvider>,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Notify' }));
    const dismiss = screen.getByRole('button', { name: 'Dismiss notification' });
    fireEvent.focus(dismiss);
    act(() => {
      vi.advanceTimersByTime(9000);
    });
    expect(screen.getByText('Design preview only.')).toBeVisible();
    fireEvent.blur(dismiss);
    act(() => {
      vi.advanceTimersByTime(8000);
    });
    expect(screen.queryByText('Design preview only.')).not.toBeInTheDocument();
  });
  it('limits simultaneous toasts to three visible notices', () => {
    render(
      <ToastProvider>
        <NotifyPreview />
      </ToastProvider>,
    );
    for (let index = 0; index < 4; index += 1)
      fireEvent.click(screen.getByRole('button', { name: 'Notify' }));
    expect(within(screen.getByRole('status')).getAllByRole('button')).toHaveLength(3);
  });
});
