import { H1, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

// Share of women's tops by product-name keywords, from Internet Archive snapshots of each retailer's tops page,
// spring and summer captures only (Mar to Aug) so holiday assortments do not distort the comparison.
// Going-out: lace, satin, sheer, mesh, corset, bustier, halter, off-the-shoulder, one-shoulder, sequin, embellished/beaded/rhinestone/jewel, peplum, asymmetric.
// Basics: t-shirt/tee, tank, graphic, sweatshirt/hoodie, sweater/cardigan, henley, polo, pullover, thermal (excluding any going-out style).
// Nordstrom: first page (~65 listings), 1 to 3 captures per year. ASOS: first page (~70 listings), 2 to 6 captures per year (none usable in 2019 or 2023 within Mar to Aug).
// Zara: first 30 listings per capture, 1 to 4 captures per year; Zara 2023 rests on one capture of 20 styles. Zara basics are not shown (its tops mix is mostly other styles).
const YEARS = [2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026];
type S = { key: string; name: string; dash?: string; ci: number; values: (number | null)[] };
const GOING_OUT: S[] = [
  { key: "ngo", name: "Nordstrom", ci: 0, values: [null, 12, 10, 4, 6, 8, 27, 25] },
  { key: "ago", name: "ASOS", ci: 1, values: [null, 15, 14, 18, null, 22, 22, 29] },
  { key: "zgo", name: "Zara", ci: 2, dash: "5 4", values: [29, 17, 29, 30, 50, 34, 30, 33] },
];
const BASICS: S[] = [
  { key: "nba", name: "Nordstrom", ci: 0, values: [null, 52, 52, 53, 57, 45, 38, 25] },
  { key: "aba", name: "ASOS", ci: 1, values: [null, 40, 39, 42, null, 42, 44, 32] },
];

function LineChart({
  series,
  yMax,
  ticks,
  showYears,
  colors,
  axis,
  grid,
  bg,
}: {
  series: S[];
  yMax: number;
  ticks: number[];
  showYears: boolean;
  colors: string[];
  axis: string;
  grid: string;
  bg: string;
}) {
  const width = 480;
  const height = showYears ? 190 : 168;
  const left = 34;
  const right = 40;
  const top = 8;
  const bottom = showYears ? 24 : 6;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const xAt = (i: number) => left + (i / (YEARS.length - 1)) * plotW;
  const yAt = (v: number) => top + plotH - (v / yMax) * plotH;

  const ends = series
    .map((s) => {
      let li = s.values.length - 1;
      while (li > 0 && s.values[li] === null) li--;
      return { ci: s.ci, y: yAt(s.values[li] as number), v: s.values[li] as number };
    })
    .sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) {
    if (ends[i].y - ends[i - 1].y < 14) ends[i].y = ends[i - 1].y + 14;
  }

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img">
      {ticks.map((t) => (
        <g key={t}>
          <line x1={left} x2={width - right} y1={yAt(t)} y2={yAt(t)} stroke={grid} strokeWidth={1} />
          <text x={left - 6} y={yAt(t) + 4} textAnchor="end" fill={axis} fontSize={11}>
            {t}%
          </text>
        </g>
      ))}
      {showYears &&
        YEARS.map((y, i) => (
          <text key={y} x={xAt(i)} y={height - 8} textAnchor="middle" fill={axis} fontSize={11}>
            {y}
          </text>
        ))}
      {series.map((s) => (
        <g key={s.key}>
          {s.values.map((v, i) => {
            const nx = s.values[i + 1];
            if (v === null || nx === null || nx === undefined) return null;
            return (
              <line
                key={i}
                x1={xAt(i)}
                y1={yAt(v)}
                x2={xAt(i + 1)}
                y2={yAt(nx)}
                stroke={colors[s.ci]}
                strokeWidth={2.5}
                strokeDasharray={s.dash}
                strokeLinecap="round"
              />
            );
          })}
          {s.values.map((v, i) =>
            v === null ? null : <circle key={i} cx={xAt(i)} cy={yAt(v)} r={3} fill={colors[s.ci]} stroke={bg} strokeWidth={1} />,
          )}
        </g>
      ))}
      {ends.map((e) => (
        <text key={e.ci} x={width - right + 8} y={e.y + 4} fill={colors[e.ci]} fontSize={12} fontWeight={600}>
          {Math.round(e.v)}%
        </text>
      ))}
    </svg>
  );
}

function Swatch({ color, name, dash }: { color: string; name: string; dash?: boolean }) {
  return (
    <Row gap={6} align="center">
      <span style={{ width: 14, height: 0, borderTop: `3px ${dash ? "dashed" : "solid"} ${color}`, display: "inline-block" }} />
      <Text size="small" tone="secondary">
        {name}
      </Text>
    </Row>
  );
}

export default function GoingOutTops() {
  const theme = useHostTheme();
  const colors = [theme.chart.sequence[0], theme.chart.sequence[1], theme.chart.sequence[2]];
  const common = { colors, axis: theme.text.tertiary, grid: theme.stroke.tertiary, bg: theme.bg.editor };

  return (
    <Stack gap={16} style={{ padding: 20, maxWidth: 520, background: theme.bg.editor }}>
      <Row gap={10} align="center">
        <img src={STOCKTHEMES_ICON} alt="stockthemes.ai" width={38} height={25} />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <Stack gap={6}>
        <H1>Going-out details reached 25% to 29% of tops at Nordstrom and ASOS in 2026 as basics fell</H1>
        <Text tone="secondary">
          Share of women&apos;s tops styles with going-out details, and share that are basics, spring and summer snapshots.
        </Text>
      </Stack>

      <Row gap={14} justify="center">
        {GOING_OUT.map((s) => (
          <Swatch key={s.key} color={colors[s.ci]} name={s.name} dash={!!s.dash} />
        ))}
      </Row>

      <Stack gap={2}>
        <Text weight="semibold" size="small">
          Tops with going-out details
        </Text>
        <LineChart series={GOING_OUT} yMax={60} ticks={[0, 20, 40, 60]} showYears={false} {...common} />
      </Stack>

      <Stack gap={2}>
        <Text weight="semibold" size="small">
          Basic tops (tees, tanks, sweatshirts, sweaters)
        </Text>
        <LineChart series={BASICS} yMax={60} ticks={[0, 20, 40, 60]} showYears {...common} />
      </Stack>

      <Text tone="tertiary" size="small">
        Source: stockthemes.ai analysis of women&apos;s tops pages (Internet Archive snapshots, Mar to Aug each year). Classified by product name; going-out = lace, satin, sheer, mesh, corset, halter, sequin and similar details. Thin years: ASOS 2026 (96 styles) and Zara 2023 (20).
      </Text>
    </Stack>
  );
}
