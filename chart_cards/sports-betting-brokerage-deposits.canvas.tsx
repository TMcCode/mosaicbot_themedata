import {
  H1,
  Row,
  Stack,
  Text,
  useHostTheme,
} from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

const QUARTERS = [
  -8, -7, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12,
];

// FT Flourish series, Baker et al. (2024) NBER charts. Dollars per household per quarter.
const BETTING = [
  -0.4, -0.1, -0.3, -0.1, -0.1, 0.1, 0.2, 0.2, 12.3, 15.1, 14.1, 18.6, 22.1,
  25.2, 30.3, 34.7, 39.5, 42.9, 48.8, 56.7, 56.7,
];
const BETTING_UPPER = [
  0.3, 0.5, 0.3, 0.5, 0.5, 0.8, 1.2, 1.2, 14.2, 17.4, 16.5, 21.4, 25.4, 28.6,
  34.4, 39.1, 44.6, 48.3, 54.8, 63.7, 64.4,
];
const BETTING_LOWER = [
  -1.0, -0.7, -0.9, -0.9, -0.9, -0.7, -0.7, -0.7, 10.9, 12.9, 11.9, 15.7, 18.7,
  21.6, 26.2, 30.3, 34.4, 37.3, 42.6, 49.6, 49.0,
];
const INVESTMENT = [
  -0.4, -6.2, -0.4, 0.2, 1.5, 0.2, -1.0, 3.7, -1.0, 0.8, 2.5, -5.0, -11.3,
  -18.8, -3.3, -18.3, -34.0, -38.3, -52.7, -67.9, -57.7,
];
const INVESTMENT_UPPER = [
  10.4, 6.2, 13.5, 15.8, 19.2, 19.2, 19.6, 25.8, 12.3, 15.0, 17.3, 11.5, 8.1,
  1.2, 18.1, 5.0, -10.0, -13.8, -27.7, -41.2, -31.2,
];
const INVESTMENT_LOWER = [
  -11.5, -18.5, -14.2, -15.4, -16.2, -18.8, -21.5, -18.8, -13.8, -13.5, -12.3,
  -21.9, -30.8, -38.8, -24.2, -41.2, -57.7, -62.7, -77.7, -95.0, -85.4,
];

const YEAR_LABELS = [
  { q: -8, label: "-2" },
  { q: -4, label: "-1" },
  { q: 0, label: "+0" },
  { q: 4, label: "+1" },
  { q: 8, label: "+2" },
  { q: 12, label: "+3" },
];

function bandPoints(
  upper: number[],
  lower: number[],
  xAt: (i: number) => number,
  yAt: (v: number) => number,
) {
  const top = upper.map((value, i) => `${xAt(i).toFixed(1)},${yAt(value).toFixed(1)}`);
  const bottom = lower
    .map((value, i) => `${xAt(i).toFixed(1)},${yAt(value).toFixed(1)}`)
    .reverse();
  return [...top, ...bottom].join(" ");
}

function DisplacementChart({
  bettingColor,
  investmentColor,
  grid,
  axis,
  marker,
}: {
  bettingColor: string;
  investmentColor: string;
  grid: string;
  axis: string;
  marker: string;
}) {
  const width = 480;
  const height = 292;
  const left = 42;
  const right = 12;
  const top = 16;
  const bottom = 46;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const yMin = -100;
  const yMax = 70;
  const n = QUARTERS.length;
  const xAt = (i: number) => left + (i / (n - 1)) * plotW;
  const yAt = (v: number) => top + ((yMax - v) / (yMax - yMin)) * plotH;
  const ticks = [60, 40, 20, 0, -20, -40, -60, -80];
  const zeroI = QUARTERS.indexOf(0);

  return (
    <Stack gap={8}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        width="100%"
        height={height}
        role="img"
        aria-label="Sports-betting deposits and net brokerage investment around legalization"
      >
        {ticks.map((tick) => (
          <g key={tick}>
            <line
              x1={left}
              x2={width - right}
              y1={yAt(tick)}
              y2={yAt(tick)}
              stroke={tick === 0 ? axis : grid}
              strokeWidth={1}
            />
            <text
              x={left - 6}
              y={yAt(tick) + 4}
              textAnchor="end"
              fill={axis}
              fontSize={11}
            >
              {tick > 0 ? `+${tick}` : tick}
            </text>
          </g>
        ))}
        <polygon
          points={bandPoints(INVESTMENT_UPPER, INVESTMENT_LOWER, xAt, yAt)}
          fill={investmentColor}
          fillOpacity={0.18}
        />
        <polygon
          points={bandPoints(BETTING_UPPER, BETTING_LOWER, xAt, yAt)}
          fill={bettingColor}
          fillOpacity={0.18}
        />
        <line
          x1={xAt(zeroI)}
          x2={xAt(zeroI)}
          y1={top}
          y2={top + plotH}
          stroke={marker}
          strokeWidth={1}
          strokeDasharray="3 3"
        />
        <text
          x={xAt(zeroI) + 6}
          y={top + 12}
          fill={axis}
          fontSize={10}
        >
          Legalized
        </text>
        <polyline
          fill="none"
          stroke={investmentColor}
          strokeWidth={2}
          points={INVESTMENT.map(
            (value, i) => `${xAt(i).toFixed(1)},${yAt(value).toFixed(1)}`,
          ).join(" ")}
        />
        <polyline
          fill="none"
          stroke={bettingColor}
          strokeWidth={2}
          points={BETTING.map(
            (value, i) => `${xAt(i).toFixed(1)},${yAt(value).toFixed(1)}`,
          ).join(" ")}
        />
        {YEAR_LABELS.map((year) => {
          const i = QUARTERS.indexOf(year.q);
          return (
            <text
              key={year.label}
              x={xAt(i)}
              y={height - 18}
              textAnchor="middle"
              fill={axis}
              fontSize={11}
            >
              {year.label}
            </text>
          );
        })}
        <text
          x={left + plotW / 2}
          y={height - 4}
          textAnchor="middle"
          fill={axis}
          fontSize={11}
        >
          Years before / since legalization
        </text>
      </svg>
      <Row gap={14} justify="center">
        <Row gap={6} align="center">
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: 8,
              background: bettingColor,
              display: "inline-block",
            }}
          />
          <Text size="small" tone="secondary">
            Sports-betting deposits
          </Text>
        </Row>
        <Row gap={6} align="center">
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: 8,
              background: investmentColor,
              display: "inline-block",
            }}
          />
          <Text size="small" tone="secondary">
            Net brokerage investment
          </Text>
        </Row>
      </Row>
    </Stack>
  );
}

export default function SportsBettingBrokerageDeposits() {
  const theme = useHostTheme();

  return (
    <Stack
      gap={16}
      style={{
        padding: 20,
        maxWidth: 520,
        background: theme.bg.editor,
      }}
    >
      <Row gap={10} align="center">
        <img
          src={STOCKTHEMES_ICON}
          alt="stockthemes.ai"
          width={38}
          height={25}
        />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <Stack gap={6}>
        <H1>Betting deposits rose as brokerage investment fell</H1>
        <Text tone="secondary">
          Effect of legalizing online sports betting, dollars per household per
          quarter, versus states where betting was still illegal.
        </Text>
      </Stack>

      <DisplacementChart
        bettingColor={theme.chart.sequence[0]}
        investmentColor={theme.chart.sequence[1]}
        grid={theme.stroke.tertiary}
        axis={theme.text.tertiary}
        marker={theme.stroke.secondary}
      />

      <Text tone="tertiary" size="small">
        Source: Financial Times chart of Baker, Balthrop, Johnson, Kotter, and
        Pisciotta, NBER 2024. Values are the FT series, read from the paper
        charts. Net investment is brokerage deposits minus withdrawals. Three
        years after legalization, sports-betting deposits were $57 higher per
        household per quarter and net brokerage investment was $58 lower.
      </Text>
    </Stack>
  );
}
