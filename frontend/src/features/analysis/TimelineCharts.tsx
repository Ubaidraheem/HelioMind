import { memo, useMemo, useState } from 'react';
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceArea,
  ResponsiveContainer,
  XAxis,
  YAxis,
} from 'recharts';
import { tokens } from '../../design/tokens';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';
import { chartSeries, type Analysis, type Strategy } from './plan-data';
import { strategyName } from './analysis-labels';

const colors = tokens.colors;
const tariffColors = { off_peak: colors.page, shoulder: colors.highlight, peak: colors.peak };
const energy = [
  ['solar', 'Solar', colors.solar],
  ['battery', 'Battery', colors.battery],
  ['grid', 'Grid', colors.grid],
] as const;
const ticks = [0, 24, 48, 72, 95];
const clock = (value: number) =>
  value === 95 ? '23:45' : String(value / 4).padStart(2, '0') + ':00';

export const TimelineCharts = memo(function TimelineCharts({
  data,
  primary,
  overlay,
  select,
}: {
  data: Analysis;
  primary: Strategy;
  overlay?: Strategy | undefined;
  select: (step: number) => void;
}) {
  const series = useMemo(() => {
    const first = chartSeries(data.plans[primary]);
    const other = overlay ? chartSeries(data.plans[overlay]) : null;
    return first.map((item, i) => {
      const comparison = other?.[i];
      const values: Record<string, number | null> = {};
      data.site.zones.forEach((zone, z) => {
        const temperature = (key: Strategy) =>
          data.plans[key].intervals[i]?.zones.find((reading) => reading.zone_id === zone.id)
            ?.indoor_temperature_c ?? null;
        values['zone' + String(z)] = temperature(primary);
        values['otherZone' + String(z)] = overlay ? temperature(overlay) : null;
      });
      return {
        ...item,
        values,
        otherSolar: comparison?.solar ?? null,
        otherBattery: comparison ? comparison.solar + comparison.battery : null,
        otherTotal: comparison ? comparison.solar + comparison.battery + comparison.grid : null,
        otherSoc: comparison?.soc ?? null,
      };
    });
  }, [data, primary, overlay]);
  const bands = useMemo(() => {
    const ranges: { start: number; end: number; tariff: keyof typeof tariffColors }[] = [];
    series.forEach((row) => {
      const last = ranges.at(-1);
      if (last?.tariff === row.tariff) last.end = row.step + 0.5;
      else ranges.push({ start: row.step - 0.5, end: row.step + 0.5, tariff: row.tariff });
    });
    return ranges;
  }, [series]);
  const [chartWidth, setChartWidth] = useState(0);
  function plot(kind: 'power' | 'soc' | 'zone', zoneIndex = 0) {
    const zone = data.site.zones[zoneIndex];
    const hasSoc = series.some((row) => row.soc !== null || row.otherSoc !== null);
    if (kind === 'soc' && !hasSoc) return <p>Battery SOC is unavailable for this comparison.</p>;
    const tempRange = zone
      ? [
          zone.comfort.minimum_c,
          zone.comfort.maximum_c,
          ...series.flatMap((row) =>
            [
              row.values['zone' + String(zoneIndex)],
              row.values['otherZone' + String(zoneIndex)],
            ].filter((v): v is number => typeof v === 'number'),
          ),
        ]
      : [];
    return (
      <div
        className="analysis-plot"
        aria-hidden="true"
        onClick={(event) => {
          const full = event.currentTarget.getBoundingClientRect();
          const x = event.clientX - full.left - 44;
          const width = full.width - 62;
          if (x >= 0 && x <= width) select(Math.min(95, Math.floor((96 * x) / width)));
        }}
      >
        <ResponsiveContainer
          width="100%"
          height={kind === 'power' ? 220 : 145}
          minWidth={0}
          onResize={(width) => {
            setChartWidth(width);
          }}
        >
          <ComposedChart
            accessibilityLayer={false}
            data={series}
            margin={{ top: 8, right: 18, bottom: 0, left: 0 }}
          >
            <CartesianGrid vertical={false} stroke={colors.border} />
            {bands.map((band) => (
              <ReferenceArea
                key={band.start}
                x1={band.start}
                x2={band.end}
                fill={tariffColors[band.tariff]}
                fillOpacity={0.25}
                stroke="none"
              />
            ))}
            <XAxis
              dataKey="step"
              type="number"
              domain={[-0.5, 95.5]}
              ticks={chartWidth < 330 ? [0, 48, 95] : ticks}
              tickFormatter={clock}
              tick={{ fill: colors.body, fontSize: 11 }}
              stroke={colors.muted}
            />
            <YAxis
              width={44}
              domain={
                kind === 'soc'
                  ? [0, 100]
                  : kind === 'zone' && tempRange.length
                    ? [Math.floor(Math.min(...tempRange)), Math.ceil(Math.max(...tempRange))]
                    : [
                        0,
                        Math.max(
                          1,
                          ...Object.values(data.plans).flatMap((plan) =>
                            plan.intervals.map((interval) => interval.served_load_kw),
                          ),
                        ),
                      ]
              }
              tick={{ fill: colors.body, fontSize: 11 }}
              stroke={colors.muted}
            />
            {kind === 'power' &&
              energy.map(([key, , fill]) => (
                <Area
                  key={key}
                  type="stepAfter"
                  dataKey={key}
                  stackId="load"
                  fill={fill}
                  stroke={fill}
                  isAnimationActive={false}
                />
              ))}
            {kind === 'power' &&
              overlay &&
              (
                [
                  ['otherSolar', colors.solar],
                  ['otherBattery', colors.battery],
                  ['otherTotal', colors.heading],
                ] as const
              ).map(([key, stroke]) => (
                <Line
                  key={key}
                  type="stepAfter"
                  dataKey={key}
                  stroke={stroke}
                  strokeDasharray="5 3"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              ))}
            {kind === 'soc' && (
              <Line
                dataKey="soc"
                stroke={colors.battery}
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
            )}
            {kind === 'soc' && overlay && (
              <Line
                dataKey="otherSoc"
                stroke={colors.heading}
                strokeDasharray="5 3"
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
            )}
            {kind === 'zone' && zone && (
              <ReferenceArea
                y1={zone.comfort.minimum_c}
                y2={zone.comfort.maximum_c}
                fill={colors.battery}
                fillOpacity={0.19}
                stroke="none"
              />
            )}
            {kind === 'zone' && (
              <Line
                dataKey={'values.zone' + String(zoneIndex)}
                stroke={colors.supportBlue}
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
            )}
            {kind === 'zone' && overlay && (
              <Line
                dataKey={'values.otherZone' + String(zoneIndex)}
                stroke={colors.heading}
                strokeDasharray="5 3"
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
            )}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    );
  }
  return (
    <section className="timeline-plots" aria-label={strategyName(primary) + ' charts'}>
      <h3>
        {strategyName(primary)}
        {overlay && ' with ' + strategyName(overlay)}
      </h3>
      <p className="sr-only">
        96 fifteen-minute intervals. Power depicts the solar, battery and grid components of served
        load. Battery SOC is sampled at interval end. Temperature charts show each zone’s comfort
        band. Use the interval scrubber for exact values.
      </p>
      <div className="chart-caption">
        <h4>Power serving load (kW)</h4>
        <SimulatedBadge />
      </div>
      <div className="chart-legend">
        {energy.map(([key, label, color]) => (
          <span key={key}>
            <i style={{ backgroundColor: color }} />
            {label}
          </span>
        ))}
      </div>
      {overlay && (
        <p className="analysis-detail">
          Dashed overlay shows cumulative solar, solar + battery, and total served load.
        </p>
      )}
      {plot('power')}
      <div className="chart-caption">
        <h4>Battery state of charge (%)</h4>
        <SimulatedBadge />
      </div>
      {plot('soc')}
      {data.site.zones.map((zone, index) => (
        <div key={zone.id}>
          <div className="chart-caption">
            <h4>{zone.name} temperature (°C)</h4>
            <SimulatedBadge />
          </div>
          {plot('zone', index)}
        </div>
      ))}
    </section>
  );
});
