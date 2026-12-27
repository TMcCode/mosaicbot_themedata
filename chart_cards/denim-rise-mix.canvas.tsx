import { H1, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

// Rise share of women's jeans styles whose product names state a rise, from Internet Archive snapshots
// of each retailer's women's jeans page. Rise keywords: low / ultra-low, mid / medium, high / high-waist, super / ultra-high
// (super-high is 0 to 4% of styles and is folded into High). Styles that do not name a rise are excluded; n is the count that do.
// Zara: first 30 listings per snapshot. Nordstrom and ASOS: first page (~65 to 70 listings). Madewell is excluded because few names state a rise.
// Rows with n under 20 are drawn lighter.
type RiseRow = { year: string; n: number; low: number; mid: number; high: number };
const PANELS: { name: string; note: string; data: RiseRow[] }[] = [
  {
    name: "Nordstrom",
    note: "Multi-brand",
    data: [
      { year: "2020", n: 43, low: 0, mid: 0, high: 100 },
      { year: "2021", n: 72, low: 1, mid: 4, high: 94 },
      { year: "2022", n: 82, low: 1, mid: 4, high: 95 },
      { year: "2023", n: 87, low: 0, mid: 6, high: 94 },
      { year: "2024", n: 126, low: 4, mid: 10, high: 87 },
      { year: "2025", n: 108, low: 5, mid: 14, high: 82 },
      { year: "2026", n: 185, low: 16, mid: 17, high: 67 },
    ],
  },
  {
    name: "Zara",
    note: "",
    data: [
      { year: "2019", n: 30, low: 0, mid: 7, high: 93 },
      { year: "2020", n: 43, low: 2, mid: 21, high: 77 },
      { year: "2021", n: 21, low: 0, mid: 24, high: 76 },
      { year: "2022", n: 21, low: 19, mid: 24, high: 57 },
      { year: "2023", n: 96, low: 9, mid: 40, high: 51 },
      { year: "2024", n: 99, low: 10, mid: 41, high: 48 },
      { year: "2025", n: 140, low: 14, mid: 36, high: 50 },
      { year: "2026", n: 83, low: 20, mid: 40, high: 40 },
    ],
  },
  {
    name: "ASOS",
    note: "Multi-brand",
    data: [
      { year: "2019", n: 56, low: 0, mid: 2, high: 98 },
      { year: "2020", n: 304, low: 0, mid: 9, high: 91 },
      { year: "2021", n: 246, low: 3, mid: 16, high: 81 },
      { year: "2022", n: 102, low: 4, mid: 9, high: 87 },
      { year: "2023", n: 29, low: 17, mid: 21, high: 62 },
      { year: "2024", n: 65, low: 9, mid: 23, high: 68 },
      { year: "2025", n: 150, low: 21, mid: 23, high: 56 },
      { year: "2026", n: 81, low: 27, mid: 17, high: 56 },
    ],
  },
];

const LAYERS = [
  { key: "low", name: "Low-rise" },
  { key: "mid", name: "Mid-rise" },
  { key: "high", name: "High-rise" },
] as const;

function Panel({
  data,
  colors,
  axis,
  labelOnBar,
  grid,
  showYears,
}: {
  data: RiseRow[];
  colors: string[];
  axis: string;
  labelOnBar: string;
  grid: string;
  showYears: boolean;
}) {
  const width = 480;
  const height = showYears ? 150 : 128;
  const left = 34;
  const right = 8;
  const top = 6;
  const bottom = showYears ? 22 : 4;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const slot = plotW / 8;
  const barW = slot * 0.68;
  const x0 = data.length === 8 ? 0 : 1;
  const yAt = (pct: number) => top + plotH - (pct / 100) * plotH;

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img">
      {[0, 50, 100].map((t) => (
        <g key={t}>
          <line x1={left} x2={width - right} y1={yAt(t)} y2={yAt(t)} stroke={grid} strokeWidth={1} />
          <text x={left - 6} y={yAt(t) + 4} textAnchor="end" fill={axis} fontSize={10}>
            {t}%
          </text>
        </g>
      ))}
      {data.map((d, i) => {
        const thin = d.n < 20;
        const x = left + (i + x0) * slot + (slot - barW) / 2;
        const total = d.low + d.mid + d.high;
        let acc = 0;
        return (
          <g key={d.year}>
            {LAYERS.map((l, li) => {
              const v = (d[l.key] / total) * 100;
              const y0 = yAt(acc);
              acc += v;
              const y1 = yAt(acc);
              return (
                <g key={l.key}>
                  <rect x={x} y={y1} width={barW} height={Math.max(y0 - y1, 0)} fill={colors[li]} opacity={thin ? 0.45 : 1} />
                  {v >= 12 && (
                    <text x={x + barW / 2} y={(y0 + y1) / 2 + 3} textAnchor="middle" fill={labelOnBar} fontSize={9} fontWeight={600}>
                      {d[l.key]}%
                    </text>
                  )}
                </g>
              );
            })}
            {showYears && (
              <text x={x + barW / 2} y={height - 6} textAnchor="middle" fill={axis} fontSize={9}>
                {d.year}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
}

function Swatch({ color, name }: { color: string; name: string }) {
  return (
    <Row gap={6} align="center">
      <span style={{ width: 8, height: 8, borderRadius: 8, background: color, display: "inline-block" }} />
      <Text size="small" tone="secondary">
        {name}
      </Text>
    </Row>
  );
}

export default function DenimRiseMix() {
  const theme = useHostTheme();
  const colors = [theme.chart.sequence[0], theme.chart.sequence[1], theme.chart.sequence[2]];

  return (
    <Stack gap={16} style={{ padding: 20, maxWidth: 520, background: theme.bg.editor }}>
      <Row gap={10} align="center">
        <img src={STOCKTHEMES_ICON} alt="stockthemes.ai" width={38} height={25} />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <Stack gap={6}>
        <H1>High-rise jeans lost share at all tracked retailers</H1>
        <Text tone="secondary">
          Share of women&apos;s jeans styles by stated rise, among styles whose names state one.
        </Text>
      </Stack>

      <Row gap={14} justify="center">
        {LAYERS.map((l, i) => (
          <Swatch key={l.key} color={colors[i]} name={l.name} />
        ))}
      </Row>

      <Stack gap={10}>
        {PANELS.map((p, i) => (
          <Stack key={p.name} gap={2}>
            <Row gap={8} align="end">
              <Text weight="semibold" size="small">
                {p.name}
              </Text>
              {p.note && (
                <Text size="small" tone="tertiary">
                  {p.note}
                </Text>
              )}
            </Row>
            <Panel
              data={p.data}
              colors={colors}
              axis={theme.text.tertiary}
              labelOnBar={theme.bg.editor}
              grid={theme.stroke.tertiary}
              showYears={i === PANELS.length - 1}
            />
          </Stack>
        ))}
      </Stack>

      <Text tone="tertiary" size="small">
        Source: stockthemes.ai analysis of women&apos;s jeans pages (Internet Archive snapshots, 2019 to 2026). Classified by product name; only styles that name a rise are counted.
      </Text>
    </Stack>
  );
}
