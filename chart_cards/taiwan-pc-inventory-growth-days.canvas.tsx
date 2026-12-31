import { H1, Link, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

const SOURCE =
  "https://www.trendforce.com/news/2026/12/28/news-asus-acer-and-msis-combined-inventories-surge-nearly-140-yoy-amid-weakening-pc-demand/";

// TrendForce (28 Dec 2026), citing TechNews and company disclosures. End of 3Q26.
// ASUS prior-year inventory days = 98 where the article reports branded days doubled YoY to 196.
const BRANDS: { name: string; invYoyPct: number; daysPrior: number; daysQ3: number }[] = [
  { name: "ASUS", invYoyPct: 189.3, daysPrior: 98, daysQ3: 196 },
  { name: "Acer", invYoyPct: 81, daysPrior: 66, daysQ3: 109 },
  { name: "MSI", invYoyPct: 34.3, daysPrior: 82, daysQ3: 118 },
];

function pct(v: number) {
  return `${v > 0 ? "+" : v < 0 ? "\u2212" : ""}${Math.abs(v).toFixed(1)}%`;
}

function GrowthBars({
  brands,
  bar,
  label,
  axis,
  grid,
}: {
  brands: typeof BRANDS;
  bar: string;
  label: string;
  axis: string;
  grid: string;
}) {
  const width = 520;
  const left = 72;
  const right = 58;
  const rowH = 38;
  const top = 6;
  const max = 200;
  const plotW = width - left - right;
  const height = top + brands.length * rowH + 22;
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Inventory YoY growth at end of 3Q26">
      {[0, 50, 100, 150, 200].map((t) => (
        <g key={t}>
          <line
            x1={left + (t / max) * plotW}
            x2={left + (t / max) * plotW}
            y1={top}
            y2={top + brands.length * rowH}
            stroke={grid}
            strokeWidth={0.5}
            opacity={0.5}
          />
          <text x={left + (t / max) * plotW} y={height - 2} textAnchor="middle" fill={axis} fontSize={10}>
            {t}%
          </text>
        </g>
      ))}
      {brands.map((b, i) => {
        const y = top + i * rowH;
        const w = (b.invYoyPct / max) * plotW;
        return (
          <g key={b.name}>
            <text x={left - 8} y={y + rowH / 2 + 4} textAnchor="end" fill={label} fontSize={12} fontWeight={600}>
              {b.name}
            </text>
            <rect x={left} y={y + 9} width={Math.max(w, 2)} height={rowH - 18} rx={2} fill={bar} />
            <text x={left + w + 6} y={y + rowH / 2 + 4} fill={label} fontSize={11} fontWeight={600}>
              {pct(b.invYoyPct)}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

function DaysBars({
  brands,
  prior,
  current,
  label,
  axis,
  grid,
}: {
  brands: typeof BRANDS;
  prior: string;
  current: string;
  label: string;
  axis: string;
  grid: string;
}) {
  const width = 520;
  const left = 72;
  const right = 8;
  const rowH = 44;
  const top = 6;
  const max = 220;
  const plotW = width - left - right;
  const height = top + brands.length * rowH + 22;
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Inventory days outstanding">
      {[0, 55, 110, 165, 220].map((t) => (
        <g key={t}>
          <line
            x1={left + (t / max) * plotW}
            x2={left + (t / max) * plotW}
            y1={top}
            y2={top + brands.length * rowH}
            stroke={grid}
            strokeWidth={0.5}
            opacity={0.5}
          />
          <text x={left + (t / max) * plotW} y={height - 2} textAnchor="middle" fill={axis} fontSize={10}>
            {t}
          </text>
        </g>
      ))}
      {brands.map((b, i) => {
        const y = top + i * rowH;
        const priorW = (b.daysPrior / max) * plotW;
        const curW = (b.daysQ3 / max) * plotW;
        return (
          <g key={b.name}>
            <text x={left - 8} y={y + 26} textAnchor="end" fill={label} fontSize={12} fontWeight={600}>
              {b.name}
            </text>
            <rect x={left} y={y + 6} width={Math.max(priorW, 2)} height={12} rx={2} fill={prior} />
            <rect x={left} y={y + 22} width={Math.max(curW, 2)} height={12} rx={2} fill={current} />
            <text x={left + priorW + 6} y={y + 16} fill={label} fontSize={11} fontWeight={600}>
              {b.daysPrior}d
            </text>
            <text x={left + curW + 6} y={y + 32} fill={label} fontSize={11} fontWeight={600}>
              {b.daysQ3}d
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export default function TaiwanPcInventoryGrowthDays() {
  const theme = useHostTheme();
  const prior = theme.chart.sequence[1];
  const current = theme.chart.sequence[0];
  return (
    <Stack gap={16} style={{ padding: 20, maxWidth: 560, background: theme.bg.editor }}>
      <Row gap={10} align="center">
        <img src={STOCKTHEMES_ICON} alt="stockthemes.ai" width={38} height={25} />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <Stack gap={6}>
        <H1>ASUS, Acer and MSI inventories built up as stockpiling met weaker PC demand</H1>
        <Text tone="secondary">
          Inventory YoY growth and days outstanding at end of 3Q26 for the three Taiwan PC brands.
        </Text>
      </Stack>

      <Stack gap={8}>
        <Text weight="semibold">Inventory YoY growth</Text>
        <GrowthBars
          brands={BRANDS}
          bar={current}
          label={theme.text.primary}
          axis={theme.text.tertiary}
          grid={theme.stroke.tertiary}
        />
      </Stack>

      <Stack gap={8}>
        <Row gap={14}>
          <Text size="small" tone="secondary">
            <span style={{ color: prior }}>Prior year</span>
          </Text>
          <Text size="small" tone="secondary">
            <span style={{ color: current }}>End of 3Q26</span>
          </Text>
        </Row>
        <Text weight="semibold">Inventory days outstanding</Text>
        <DaysBars
          brands={BRANDS}
          prior={prior}
          current={current}
          label={theme.text.primary}
          axis={theme.text.tertiary}
          grid={theme.stroke.tertiary}
        />
      </Stack>

      <Text tone="tertiary" size="small">
        Source:{" "}
        <Link href={SOURCE} style={{ color: theme.text.link }}>
          TrendForce
        </Link>{" "}
        (28 Dec 2026), citing TechNews and company disclosures. Combined inventories of the three rose ~140% YoY to NT$645.4 billion. ASUS prior-year inventory days follow the article&apos;s report that branded days doubled YoY to 196.
      </Text>
    </Stack>
  );
}