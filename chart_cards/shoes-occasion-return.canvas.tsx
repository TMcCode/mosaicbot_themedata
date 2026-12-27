import { H1, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

// Share of distinct women's shoe styles by type, from Internet Archive snapshots of each retailer's women's shoes page
// (about one capture per quarter, first page; ASOS ~75 listings, Zara first 30). Classified by product name.
// Occasion shoes: heels, pumps, stilettos, kitten heels, slingbacks, wedges, plus ballet flats, Mary Janes and loafers.
// Flats: ballet flats/ballerinas, Mary Janes, loafers, penny loafers, moccasins, brogues, oxfords.
// Not seasonally adjusted: each year pools its captures. ASOS 2023 rests on one capture (71 styles); Zara 2022 on 44 styles.
const YEARS = [2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026];
type S = { key: string; name: string; dash?: string; ci: number; values: (number | null)[] };
const OCCASION: S[] = [
  { key: "aoc", name: "ASOS", ci: 1, values: [33, 30, 27, 19, 16, 21, 43, 50] },
  { key: "zoc", name: "Zara", ci: 2, dash: "5 4", values: [43, 25, 31, 52, 45, 40, 58, 66] },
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

export default function ShoesOccasionReturn() {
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
        <H1>Heels, flats and loafers are taking back share of women&apos;s shoe listings</H1>
        <Text tone="secondary">
          Share of women&apos;s shoe listings that are heels, flats or loafers.
        </Text>
      </Stack>

      <Row gap={14} justify="center">
        {OCCASION.map((s) => (
          <Swatch key={s.key} color={colors[s.ci]} name={s.name} dash={!!s.dash} />
        ))}
      </Row>

      <LineChart series={OCCASION} yMax={80} ticks={[0, 20, 40, 60, 80]} showYears {...common} />

      <Text tone="tertiary" size="small">
        Source: stockthemes.ai analysis of women&apos;s shoes pages (Internet Archive snapshots). Classified by product name. Thin years: ASOS 2023 and Zara 2022.
      </Text>
    </Stack>
  );
}
