import {
  H1,
  Row,
  Stack,
  Text,
  useHostTheme,
} from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

// Zara US women's jeans category page, Internet Archive snapshots, 2013 to Dec 2026.
// 2013 to 2015 use the old category URL (Aug to Dec captures, 11 total); 2018 to 2026 use the current URL (1 to 4 per year).
// No usable captures exist for 2016 and 2017, so those years are left blank.
// First 30 listings by page order in each snapshot, so full-page and first-page captures compare on the same basis.
// Share of distinct jeans styles by leg shape, classified from product names; names that do not state a leg shape are excluded.
// n = classified styles in the year. Bars with n under 30 are drawn lighter (n of 0 means no data).
const DATA: { year: string; n: number; skinny: number; straight: number; flare: number; wide: number }[] = [
  { year: "2013", n: 21, skinny: 62, straight: 19, flare: 5, wide: 14 },
  { year: "2014", n: 48, skinny: 50, straight: 38, flare: 2, wide: 10 },
  { year: "2015", n: 25, skinny: 48, straight: 28, flare: 12, wide: 12 },
  { year: "2016", n: 0, skinny: 0, straight: 0, flare: 0, wide: 0 },
  { year: "2017", n: 0, skinny: 0, straight: 0, flare: 0, wide: 0 },
  { year: "2018", n: 16, skinny: 44, straight: 25, flare: 12, wide: 19 },
  { year: "2019", n: 80, skinny: 51, straight: 19, flare: 14, wide: 16 },
  { year: "2020", n: 59, skinny: 29, straight: 31, flare: 15, wide: 25 },
  { year: "2021", n: 49, skinny: 10, straight: 45, flare: 18, wide: 27 },
  { year: "2022", n: 31, skinny: 13, straight: 29, flare: 26, wide: 32 },
  { year: "2023", n: 49, skinny: 14, straight: 47, flare: 10, wide: 29 },
  { year: "2024", n: 46, skinny: 7, straight: 37, flare: 11, wide: 46 },
  { year: "2025", n: 82, skinny: 2, straight: 27, flare: 9, wide: 62 },
  { year: "2026", n: 49, skinny: 6, straight: 37, flare: 8, wide: 49 },
];

// Bars are drawn bottom to top in this order.
const LAYERS = [
  { key: "skinny", name: "Skinny / slim" },
  { key: "straight", name: "Straight / relaxed" },
  { key: "flare", name: "Flare / boot" },
  { key: "wide", name: "Wide / baggy" },
] as const;

function StackedShares({
  colors,
  axis,
  labelOnBar,
  grid,
}: {
  colors: string[];
  axis: string;
  labelOnBar: string;
  grid: string;
}) {
  const width = 480;
  const height = 300;
  const left = 34;
  const right = 8;
  const top = 8;
  const bottom = 26;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const slot = plotW / DATA.length;
  const barW = slot * 0.68;
  const yAt = (pct: number) => top + plotH - (pct / 100) * plotH;
  const ticks = [0, 25, 50, 75, 100];

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      width="100%"
      role="img"
      aria-label="Share of Zara women's jeans styles by leg shape, 2013 to 2026"
    >
      {ticks.map((t) => (
        <g key={t}>
          <line x1={left} x2={width - right} y1={yAt(t)} y2={yAt(t)} stroke={grid} strokeWidth={1} />
          <text x={left - 6} y={yAt(t) + 4} textAnchor="end" fill={axis} fontSize={11}>
            {t}%
          </text>
        </g>
      ))}
      {DATA.map((d, i) => {
        if (d.n === 0) {
          const gx = left + i * slot + slot / 2;
          return (
            <g key={d.year}>
              <text x={gx} y={yAt(50) + 4} textAnchor="middle" fill={axis} fontSize={9}>
                n/a
              </text>
              <text x={gx} y={height - 8} textAnchor="middle" fill={axis} fontSize={9}>
                {d.year}
              </text>
            </g>
          );
        }
        const thin = d.n < 30;
        const total = LAYERS.reduce((a, l) => a + d[l.key], 0);
        const x = left + i * slot + (slot - barW) / 2;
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
                  {v >= 9 && (
                    <text
                      x={x + barW / 2}
                      y={(y0 + y1) / 2 + 4}
                      textAnchor="middle"
                      fill={labelOnBar}
                      fontSize={9}
                      fontWeight={600}
                    >
                      {d[l.key]}%
                    </text>
                  )}
                </g>
              );
            })}
            <text x={x + barW / 2} y={height - 8} textAnchor="middle" fill={axis} fontSize={9}>
              {d.year}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

function Swatch({ color, name }: { color: string; name: string }) {
  return (
    <Row gap={6} align="center">
      <span
        style={{
          width: 8,
          height: 8,
          borderRadius: 8,
          background: color,
          display: "inline-block",
        }}
      />
      <Text size="small" tone="secondary">
        {name}
      </Text>
    </Row>
  );
}

export default function ZaraDenimSilhouette() {
  const theme = useHostTheme();
  const colors = [
    theme.chart.sequence[0],
    theme.chart.sequence[1],
    theme.chart.sequence[2],
    theme.chart.sequence[3],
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
        <H1>Skinny went from about half of Zara&apos;s jeans to 6% as wide and baggy took over</H1>
        <Text tone="secondary">
          Share of styles on Zara&apos;s women&apos;s jeans page, by leg shape.
        </Text>
      </Stack>

      <Row gap={14} justify="center">
        {LAYERS.map((l, i) => (
          <Swatch key={l.key} color={colors[i]} name={l.name} />
        ))}
      </Row>

      <StackedShares
        colors={colors}
        axis={theme.text.tertiary}
        labelOnBar={theme.bg.editor}
        grid={theme.stroke.tertiary}
      />

      <Text tone="tertiary" size="small">
        Source: stockthemes.ai analysis of zara.com/us women&apos;s jeans page (Internet Archive snapshots; no usable captures for 2016 and 2017). First 30 listings per snapshot, classified by product name; names that do not state a leg shape are excluded. Lighter bars rest on fewer than 30 styles (2013: 21, 2015: 25, 2018: 16).
      </Text>
    </Stack>
  );
}
