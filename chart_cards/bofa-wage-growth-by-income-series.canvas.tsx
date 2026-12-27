import {
  H1,
  Row,
  Stack,
  Text,
  useHostTheme,
} from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

// Bank of America Institute, Consumer Checkpoint, Dec 2026 (Exhibit 8).
// After-tax wage and salary growth by income tercile, 3-month average, YoY %, SA.
// Values read from the chart's underlying vector data (about +/-0.1 pt); Nov 26 uses the printed figures.
const DATA = [
  { month: "Jan 25", lower: 3.3, middle: 3.4, higher: 3.4 },
  { month: "Feb 25", lower: 2.5, middle: 3.0, higher: 3.5 },
  { month: "Mar 25", lower: 1.5, middle: 2.3, higher: 2.5 },
  { month: "Apr 25", lower: 1.4, middle: 2.4, higher: 2.3 },
  { month: "May 25", lower: 1.6, middle: 2.5, higher: 2.6 },
  { month: "Jun 25", lower: 1.5, middle: 2.2, higher: 2.9 },
  { month: "Jul 25", lower: 1.0, middle: 1.9, higher: 3.2 },
  { month: "Aug 25", lower: 1.0, middle: 1.9, higher: 3.6 },
  { month: "Sep 25", lower: 1.2, middle: 2.3, higher: 3.9 },
  { month: "Oct 25", lower: 1.0, middle: 1.9, higher: 3.8 },
  { month: "Nov 25", lower: 1.3, middle: 2.2, higher: 4.1 },
  { month: "Dec 25", lower: 0.7, middle: 1.5, higher: 3.4 },
  { month: "Jan 26", lower: 0.8, middle: 1.6, higher: 3.8 },
  { month: "Feb 26", lower: 0.6, middle: 1.3, higher: 4.2 },
  { month: "Mar 26", lower: 1.1, middle: 2.1, higher: 5.6 },
  { month: "Apr 26", lower: 1.5, middle: 2.3, higher: 5.8 },
  { month: "May 26", lower: 3.2, middle: 3.3, higher: 5.4 },
  { month: "Jun 26", lower: 4.1, middle: 3.4, higher: 4.2 },
  { month: "Jul 26", lower: 5.2, middle: 4.2, higher: 4.1 },
  { month: "Aug 26", lower: 4.7, middle: 3.6, higher: 3.5 },
  { month: "Sep 26", lower: 4.5, middle: 3.8, higher: 3.6 },
  { month: "Oct 26", lower: 4.5, middle: 3.8, higher: 3.3 },
  { month: "Nov 26", lower: 4.8, middle: 3.8, higher: 3.4 },
];

const SERIES = [
  { key: "lower", name: "Lower" },
  { key: "middle", name: "Middle" },
  { key: "higher", name: "Higher" },
] as const;

function LineChart({
  colors,
  grid,
  axis,
}: {
  colors: string[];
  grid: string;
  axis: string;
}) {
  const width = 480;
  const height = 260;
  const left = 34;
  const right = 92;
  const top = 12;
  const bottom = 30;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const yMax = 7;
  const n = DATA.length;
  const xAt = (i: number) => left + (i / (n - 1)) * plotW;
  const yAt = (v: number) => top + plotH - (v / yMax) * plotH;
  const yTicks = [0, 2, 4, 6];
  const xTicks = DATA.map((d, i) => ({ d, i })).filter(({ d }) =>
    ["Jan", "Apr", "Jul", "Oct"].includes(d.month.slice(0, 3)) && !d.month.startsWith("Oct 26"),
  );

  const last = DATA[n - 1];
  const ends = SERIES.map((s, si) => ({
    name: s.name,
    value: last[s.key],
    color: colors[si],
    y: yAt(last[s.key]),
  })).sort((a, b) => a.y - b.y);
  const gap = 14;
  for (let i = 1; i < ends.length; i++) {
    if (ends[i].y - ends[i - 1].y < gap) ends[i].y = ends[i - 1].y + gap;
  }

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      width="100%"
      height={height}
      role="img"
      aria-label="Year-over-year growth in after-tax wages by income group, January 2025 to November 2026"
    >
      {yTicks.map((t) => (
        <g key={t}>
          <line
            x1={left}
            x2={width - right}
            y1={yAt(t)}
            y2={yAt(t)}
            stroke={grid}
            strokeWidth={1}
          />
          <text x={left - 6} y={yAt(t) + 4} textAnchor="end" fill={axis} fontSize={11}>
            {t}%
          </text>
        </g>
      ))}
      {xTicks.map(({ d, i }) => (
        <text
          key={d.month}
          x={xAt(i)}
          y={height - 10}
          textAnchor="middle"
          fill={axis}
          fontSize={11}
        >
          {d.month}
        </text>
      ))}
      <text
        x={xAt(n - 1)}
        y={height - 10}
        textAnchor="end"
        fill={axis}
        fontSize={11}
      >
        Nov 26
      </text>
      {SERIES.map((s, si) => (
        <polyline
          key={s.key}
          fill="none"
          stroke={colors[si]}
          strokeWidth={2.5}
          strokeLinejoin="round"
          strokeLinecap="round"
          points={DATA.map((d, i) => `${xAt(i)},${yAt(d[s.key])}`).join(" ")}
        />
      ))}
      {SERIES.map((s, si) => (
        <circle key={s.key} cx={xAt(n - 1)} cy={yAt(last[s.key])} r={4} fill={colors[si]} />
      ))}
      {ends.map((e) => (
        <text
          key={e.name}
          x={width - right + 10}
          y={e.y + 4}
          fill={e.color}
          fontSize={12}
          fontWeight={600}
        >
          {e.name} {e.value.toFixed(1)}%
        </text>
      ))}
    </svg>
  );
}

export default function BofaWageGrowthByIncomeSeries() {
  const theme = useHostTheme();
  const colors = [
    theme.chart.sequence[0],
    theme.chart.sequence[1],
    theme.chart.sequence[2],
  ];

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
        <img src={STOCKTHEMES_ICON} alt="stockthemes.ai" width={38} height={25} />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <Stack gap={6}>
        <H1>Lower-income households now lead wage growth</H1>
        <Text tone="secondary">
          After-tax wage and salary growth, year-over-year change by income group.
        </Text>
      </Stack>

      <LineChart
        colors={colors}
        grid={theme.stroke.tertiary}
        axis={theme.text.tertiary}
      />

      <Text tone="tertiary" size="small">
        Source: Bank of America Institute, Consumer Checkpoint, Dec 2026.
        Based on consumer deposit data. Seasonally adjusted three-month
        averages; income groups are thirds of households.
      </Text>
    </Stack>
  );
}
