import { H1, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

// U.S. energy drink dollar share, annual snapshots from Monster Beverage's investor presentations (Nielsen, 13 weeks ending near year end).
// t = months since Dec 2018. Share in %. "Other" is the residual to 100. Channel definition changed over time (see source note).
const SNAPS = [
  { t: 0, label: "Dec 2018", m: 42.1, rb: 34.0, cel: 0, ala: 0, gho: 0, blo: 0 },
  { t: 12, label: "Dec 2019", m: 40.2, rb: 33.1, cel: 0.5, ala: 0, gho: 0, blo: 0 },
  { t: 24, label: "Dec 2020", m: 38.6, rb: 35.5, cel: 0.7, ala: 0, gho: 0, blo: 0 },
  { t: 37, label: "Jan 2022", m: 36.6, rb: 36.1, cel: 2.1, ala: 1.0, gho: 0, blo: 0 },
  { t: 48, label: "Dec 2022", m: 36.4, rb: 35.1, cel: 4.2, ala: 1.7, gho: 1.7, blo: 0 },
  { t: 60, label: "Dec 2023", m: 35.0, rb: 33.4, cel: 8.8, ala: 2.5, gho: 2.6, blo: 0 },
  { t: 73, label: "Jan 2025", m: 35.0, rb: 34.7, cel: 8.8, ala: 4.0, gho: 2.7, blo: 0 },
  { t: 83, label: "Nov 2025", m: 34.3, rb: 32.6, cel: 9.2, ala: 6.1, gho: 2.9, blo: 1.4 },
  { t: 95, label: "Nov 2026", m: 30.8, rb: 30.7, cel: 8.1, ala: 9.3, gho: 4.0, blo: 4.4 },
];
const KEYS = ["m", "rb", "cel", "ala", "gho", "blo"] as const;
const NAMES = ["Monster portfolio", "Red Bull", "Celsius", "Alani Nu", "Ghost", "Bloom"];

function Chart({ colors, other, label, axis, grid }: { colors: string[]; other: string; label: string; axis: string; grid: string }) {
  const width = 560;
  const height = 340;
  const left = 34;
  const right = 130;
  const top = 12;
  const bottom = 28;
  const plotH = height - top - bottom;
  const maxT = 95;
  const x = (t: number) => left + (t / maxT) * (width - left - right);
  const y = (v: number) => top + (1 - v / 100) * plotH;
  const cum = SNAPS.map((s) => {
    let acc = 0;
    const out: number[] = [0];
    KEYS.forEach((k) => {
      acc += s[k];
      out.push(acc);
    });
    out.push(100);
    return out;
  });
  const band = (b: number) => {
    const top_ = SNAPS.map((s, i) => x(s.t).toFixed(1) + "," + y(cum[i][b + 1]).toFixed(1));
    const bot_ = SNAPS.map((s, i) => x(s.t).toFixed(1) + "," + y(cum[i][b]).toFixed(1)).reverse();
    return "M" + top_.join(" L") + " L" + bot_.join(" L") + " Z";
  };
  const last = SNAPS.length - 1;
  const raw = [...KEYS.map((_, b) => ({ name: NAMES[b] + " " + SNAPS[last][KEYS[b]].toFixed(1) + "%", y: (y(cum[last][b]) + y(cum[last][b + 1])) / 2 + 4, c: colors[b] })), { name: "All other " + (100 - cum[last][6]).toFixed(1) + "%", y: (y(cum[last][6]) + y(100)) / 2 + 4, c: label }];
  const sorted = [...raw].sort((a, b) => a.y - b.y);
  for (let i = 1; i < sorted.length; i++) if (sorted[i].y - sorted[i - 1].y < 12) sorted[i].y = sorted[i - 1].y + 12;
  const yrs = [2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026];
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="U.S. energy drink dollar share by brand, Dec 2018 to Nov 2026">
      {[0, 25, 50, 75, 100].map((t) => (
        <g key={t}>
          <line x1={left} x2={width - right} y1={y(t)} y2={y(t)} stroke={grid} strokeWidth={0.5} opacity={0.5} />
          <text x={left - 6} y={y(t) + 4} textAnchor="end" fill={axis} fontSize={10}>
            {t + "%"}
          </text>
        </g>
      ))}
      <path d={band(6)} fill={other} opacity={0.35} />
      {KEYS.map((_, b) => (
        <path key={b} d={band(b)} fill={colors[b]} stroke="#fff" strokeWidth={0.4} />
      ))}
      {yrs.map((yr) => (
        <text key={yr} x={x((yr - 2019) * 12 + 0)} y={height - 8} textAnchor="middle" fill={axis} fontSize={10}>
          {yr}
        </text>
      ))}
      {SNAPS.map((s) => (
        <line key={s.label} x1={x(s.t)} x2={x(s.t)} y1={y(0)} y2={y(0) + 4} stroke={axis} strokeWidth={1} />
      ))}
      {sorted.map((r) => (
        <text key={r.name} x={width - right + 6} y={r.y} fill={r.c} fontSize={11} fontWeight={700}>
          {r.name}
        </text>
      ))}
    </svg>
  );
}

export default function EnergyDrinkShareHistory() {
  const theme = useHostTheme();
  const c = theme.chart.sequence;
  const colors = [c[0], c[1], c[2], c[3], c[4], c[5]];
  return (
    <Stack gap={16} style={{ padding: 20, maxWidth: 640, background: theme.bg.editor }}>
      <Row gap={10} align="center">
        <img src={STOCKTHEMES_ICON} alt="stockthemes.ai" width={38} height={25} />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <Stack gap={6}>
        <H1>Monster and Red Bull&apos;s combined energy drink share has fallen from 76% to 62% since 2018</H1>
        <Text tone="secondary">U.S. energy drink dollar share by brand, annual snapshots.</Text>
      </Stack>

      <Chart colors={colors} other={theme.text.tertiary} label={theme.text.primary} axis={theme.text.tertiary} grid={theme.stroke.tertiary} />

      <Text tone="tertiary" size="small">
        Source: Nielsen data in Monster Beverage investor presentations (13 weeks ending near each year end; Nov 2025 and Nov 2026 for the latest two). Areas are interpolated between snapshots. Celsius is not broken out before 2019, nor Alani Nu and Ghost before 2022 or Bloom before 2025; they are in all other. Monster portfolio includes Bang only from 2025. Nielsen channel coverage widened in 2026 and changed earlier, so levels are not strictly comparable across years.
      </Text>
    </Stack>
  );
}
