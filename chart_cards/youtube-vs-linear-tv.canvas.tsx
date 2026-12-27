import {
  H1,
  Row,
  Stack,
  Text,
  useHostTheme,
} from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

// Nielsen The Gauge, share of U.S. TV viewing. February 2023 through August 2026.
const YOUTUBE = [
  7.9, 7.8, 8.1, 8.5, 8.8, 9.2, 9.1, 9.0, 9.1, 9.0, 8.5, 8.6, 9.3, 9.7, 9.6,
  9.7, 9.9, 10.4, 10.6, 10.6, 10.6, 10.8, 11.1, 10.8, 11.6, 12.0, 12.4, 12.5,
  12.8, 13.4, 13.1, 12.6, 12.9, 12.9, 12.7, 12.5, 12.7, 13.2, 13.4, 13.8, 13.8,
  14.2, 15.8,
];

const LINEAR = [
  54.0, 54.4, 54.6, 53.9, 51.4, 49.6, 50.6, 52.8, 54.1, 53.2, 51.7, 52.1, 50.9,
  50.8, 51.3, 50.5, 47.7, 47.0, 48.3, 48.7, 50.3, 48.7, 46.2, 46.9, 44.4, 44.5,
  45.3, 44.2, 41.9, 40.6, 41.6, 44.6, 45.1, 43.7, 41.6, 42.7, 41.7, 41.7, 41.5,
  39.6, 39.3, 38.2, 36.4,
];

const YEAR_MARKS = [
  { i: 0, label: "Feb 23" },
  { i: 11, label: "2024" },
  { i: 23, label: "2025" },
  { i: 35, label: "2026" },
  { i: 42, label: "Aug 26" },
];

function ShareChart({
  series,
  grid,
  axis,
}: {
  series: { name: string; data: number[]; color: string }[];
  grid: string;
  axis: string;
}) {
  const width = 480;
  const height = 280;
  const left = 40;
  const right = 10;
  const top = 12;
  const bottom = 42;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const yMax = 60;
  const n = series[0].data.length;
  const xAt = (i: number) => left + (i / (n - 1)) * plotW;
  const yAt = (v: number) => top + (1 - v / yMax) * plotH;
  const ticks = [0, 15, 30, 45, 60];

  return (
    <Stack gap={8}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        width="100%"
        height={height}
        role="img"
        aria-label="Share of U.S. TV viewing for YouTube and for cable plus broadcast"
      >
        {ticks.map((tick) => (
          <g key={tick}>
            <line
              x1={left}
              x2={width - right}
              y1={yAt(tick)}
              y2={yAt(tick)}
              stroke={grid}
              strokeWidth={1}
            />
            <text
              x={left - 6}
              y={yAt(tick) + 4}
              textAnchor="end"
              fill={axis}
              fontSize={11}
            >
              {tick}%
            </text>
          </g>
        ))}
        {YEAR_MARKS.map((mark) => (
          <text
            key={mark.label}
            x={xAt(mark.i)}
            y={height - 16}
            textAnchor={mark.i === 0 ? "start" : mark.i === n - 1 ? "end" : "middle"}
            fill={axis}
            fontSize={11}
          >
            {mark.label}
          </text>
        ))}
        {series.map((item) => (
          <polyline
            key={item.name}
            fill="none"
            stroke={item.color}
            strokeWidth={2}
            points={item.data
              .map((value, i) => `${xAt(i).toFixed(1)},${yAt(value).toFixed(1)}`)
              .join(" ")}
          />
        ))}
      </svg>
      <Row gap={14} justify="center">
        {series.map((item) => (
          <Row key={item.name} gap={6} align="center">
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: 8,
                background: item.color,
                display: "inline-block",
              }}
            />
            <Text size="small" tone="secondary">
              {item.name}
            </Text>
          </Row>
        ))}
      </Row>
    </Stack>
  );
}

export default function YoutubeVsLinearTv() {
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
        <H1>YouTube gained TV time as cable and broadcast lost it</H1>
        <Text tone="secondary">
          Share of U.S. television viewing, February 2023 to August 2026.
        </Text>
      </Stack>

      <ShareChart
        series={[
          {
            name: "Cable and broadcast",
            data: LINEAR,
            color: theme.chart.sequence[1],
          },
          { name: "YouTube", data: YOUTUBE, color: theme.chart.sequence[0] },
        ]}
        grid={theme.stroke.tertiary}
        axis={theme.text.tertiary}
      />

      <Text tone="tertiary" size="small">
        Source: Nielsen The Gauge. Cable and broadcast fell from 54.0% of TV
        time to 36.4%. YouTube rose from 7.9% to 15.8%. Netflix was 7.3% in
        February 2023 and 7.7% in August 2026. YouTube excludes YouTube TV.
        The series stops in August 2026 because Nielsen changed the Gauge
        method in September.
      </Text>
    </Stack>
  );
}
