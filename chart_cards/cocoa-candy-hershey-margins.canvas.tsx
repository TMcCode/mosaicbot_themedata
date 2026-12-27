import { H1, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

// Monthly, Jan 2022 to Nov 2026, indexed to Jan 2022 = 100. FRED PCOCOUSDM (global cocoa price, USD/tonne) and CUUR0000SEFR02 (CPI candy and chewing gum, NSA).
// Oct 2025 CPI is missing from the source (null); the line connects across it.
const COCOA: number[] = [100.0, 103.4, 99.7, 99.6, 95.8, 94.2, 90.8, 92.0, 90.0, 90.9, 96.5, 99.5, 102.9, 104.8, 108.0, 114.4, 117.8, 126.6, 135.6, 139.2, 147.1, 149.6, 166.0, 172.4, 180.1, 228.6, 295.8, 399.8, 314.8, 339.6, 290.4, 275.3, 260.3, 266.8, 321.0, 422.0, 434.1, 396.9, 327.5, 329.6, 364.8, 340.5, 298.8, 308.2, 284.0, 241.3, 226.6, 235.7, 203.4, 145.4, 131.4, 137.5, 167.9, 178.1, 227.7, 242.8, 239.0, 232.7, 216.2];
const COCOA_LAG: number[] = [85.2, 95.2, 99.6, 92.9, 95.6, 97.5, 97.0, 96.6, 100.2, 95.9, 97.6, 95.9, 94.4, 100.4, 103.5, 104.3, 97.5, 96.4, 100.0, 103.4, 99.7, 99.6, 95.8, 94.2, 90.8, 92.0, 90.0, 90.9, 96.5, 99.5, 102.9, 104.8, 108.0, 114.4, 117.8, 126.6, 135.6, 139.2, 147.1, 149.6, 166.0, 172.4, 180.1, 228.6, 295.8, 399.8, 314.8, 339.6, 290.4, 275.3, 260.3, 266.8, 321.0, 422.0, 434.1, 396.9, 327.5, 329.6, 364.8];
const CANDY: (number | null)[] = [100.0, 101.2, 102.2, 101.3, 101.1, 101.8, 103.9, 105.9, 108.0, 108.9, 109.2, 110.3, 112.2, 112.0, 112.0, 112.4, 112.8, 115.2, 115.4, 115.8, 116.1, 115.3, 116.0, 116.4, 117.5, 118.4, 117.0, 116.9, 116.7, 116.6, 117.0, 117.4, 116.5, 118.3, 119.7, 120.7, 123.9, 123.2, 123.2, 124.2, 124.2, 126.0, 125.8, 127.0, 127.9, null, 131.9, 132.8, 133.1, 137.5, 136.2, 133.7, 135.8, 138.0, 137.9, 137.3, 137.7, 138.8, 138.5];

// Hershey North America Confectionery segment margin (segment income / net sales), from quarterly earnings releases.
const MARGINS = [
  { q: "Q1", y25: 30.3, y26: 31.8, bps: "+150 bps" },
  { q: "Q2", y25: 24.2, y26: 32.5, bps: "+830 bps" },
  { q: "Q3", y25: 21.8, y26: 35.8, bps: "+1,400 bps" },
];

function Lines({ cocoa, lag, candy, label, axis, grid }: { cocoa: string; lag: string; candy: string; label: string; axis: string; grid: string }) {
  const width = 480;
  const height = 300;
  const left = 34;
  const right = 120;
  const top = 12;
  const bottom = 26;
  const maxY = 450;
  const n = COCOA.length;
  const x = (i: number) => left + (i / (n - 1)) * (width - left - right);
  const y = (v: number) => top + (1 - v / maxY) * (height - top - bottom);
  const path = (vals: (number | null)[]) =>
    vals
      .map((v, i) => ({ v, i }))
      .filter((p) => p.v !== null)
      .map((p, k) => (k ? "L" : "M") + x(p.i).toFixed(1) + " " + y(p.v as number).toFixed(1))
      .join(" ");
  const years = [2022, 2023, 2024, 2025, 2026];
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Cocoa price and candy CPI indexed to January 2022">
      {[0, 100, 200, 300, 400].map((t) => (
        <g key={t}>
          <line x1={left} x2={width - right} y1={y(t)} y2={y(t)} stroke={grid} strokeWidth={t === 100 ? 1 : 0.5} opacity={t === 0 || t === 100 ? 1 : 0.5} />
          <text x={left - 6} y={y(t) + 4} textAnchor="end" fill={axis} fontSize={10}>
            {t}
          </text>
        </g>
      ))}
      {years.map((yr) => (
        <text key={yr} x={x((yr - 2022) * 12)} y={height - 8} textAnchor="middle" fill={axis} fontSize={10}>
          {yr}
        </text>
      ))}
      <path d={path(COCOA)} fill="none" stroke={cocoa} strokeWidth={1.6} opacity={0.55} />
      <path d={path(COCOA_LAG)} fill="none" stroke={lag} strokeWidth={2.2} strokeDasharray="6 4" />
      <path d={path(CANDY)} fill="none" stroke={candy} strokeWidth={2.2} />
      <text x={width - right + 6} y={y(COCOA[n - 1]) + 4} fill={cocoa} fontSize={11} fontWeight={700}>
        {"Cocoa " + Math.round(COCOA[n - 1])}
      </text>
      <text x={width - right + 6} y={y(COCOA_LAG[n - 1]) + 4} fill={lag} fontSize={11} fontWeight={700}>
        {"Lagged cocoa " + Math.round(COCOA_LAG[n - 1])}
      </text>
      <text x={width - right + 6} y={y(CANDY[n - 1] as number) + 12} fill={candy} fontSize={11} fontWeight={700}>
        {"Candy CPI " + Math.round(CANDY[n - 1] as number)}
      </text>
    </svg>
  );
}

function Margins({ c25, c26, label, axis, grid }: { c25: string; c26: string; label: string; axis: string; grid: string }) {
  const width = 480;
  const height = 300;
  const left = 34;
  const top = 20;
  const bottom = 50;
  const maxY = 40;
  const plotH = height - top - bottom;
  const y = (v: number) => top + (1 - v / maxY) * plotH;
  const slot = (width - left) / MARGINS.length;
  const barW = 54;
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Hershey North America Confectionery segment margin, 2025 vs 2026 by quarter">
      {[0, 10, 20, 30, 40].map((t) => (
        <g key={t}>
          <line x1={left} x2={width} y1={y(t)} y2={y(t)} stroke={grid} strokeWidth={0.5} opacity={t === 0 ? 1 : 0.5} />
          <text x={left - 6} y={y(t) + 4} textAnchor="end" fill={axis} fontSize={10}>
            {t + "%"}
          </text>
        </g>
      ))}
      {MARGINS.map((m, i) => {
        const cx = left + slot * i + slot / 2;
        return (
          <g key={m.q}>
            <rect x={cx - barW - 3} y={y(m.y25)} width={barW} height={y(0) - y(m.y25)} fill={c25} opacity={0.6} />
            <text x={cx - barW / 2 - 3} y={y(m.y25) - 5} textAnchor="middle" fill={label} fontSize={12} fontWeight={600}>
              {m.y25.toFixed(1) + "%"}
            </text>
            <rect x={cx + 3} y={y(m.y26)} width={barW} height={y(0) - y(m.y26)} fill={c26} />
            <text x={cx + barW / 2 + 3} y={y(m.y26) - 5} textAnchor="middle" fill={label} fontSize={12} fontWeight={700}>
              {m.y26.toFixed(1) + "%"}
            </text>
            <text x={cx} y={height - 28} textAnchor="middle" fill={label} fontSize={12} fontWeight={600}>
              {m.q}
            </text>
            <text x={cx} y={height - 11} textAnchor="middle" fill={label} fontSize={12} fontWeight={700}>
              {m.bps}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

function Key({ color, text, tc, op }: { color: string; text: string; tc: string; op?: number }) {
  return (
    <Row gap={6} align="center">
      <div style={{ width: 10, height: 10, background: color, opacity: op ?? 1 }} />
      <Text size="small" style={{ color: tc }}>
        {text}
      </Text>
    </Row>
  );
}

export default function CocoaCandyHershey() {
  const theme = useHostTheme();
  const c = theme.chart.sequence;
  return (
    <Stack gap={16} style={{ padding: 20, maxWidth: 1060, background: theme.bg.editor }}>
      <Row gap={10} align="center">
        <img src={STOCKTHEMES_ICON} alt="stockthemes.ai" width={38} height={25} />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 28, alignItems: "start" }}>
        <Stack gap={6}>
          <Text weight="semibold" style={{ color: theme.text.primary }}>
            Candy prices have tracked cocoa with a lag of about 18 months, so cocoa&apos;s 2026 drop has not reached shelves
          </Text>
          <Text size="small" tone="tertiary">
            Cocoa price (actual and shifted forward 18 months) and candy CPI, indexed to January 2022 = 100
          </Text>
          <Lines cocoa={c[0]} lag={c[1]} candy={c[2]} label={theme.text.primary} axis={theme.text.tertiary} grid={theme.stroke.tertiary} />
          <Text tone="tertiary" size="small">
            Source: FRED (global cocoa price; CPI for candy and chewing gum, not seasonally adjusted), through November 2026. October 2025 CPI is missing from the source. The 18-month lag is the best fit of year-over-year changes since 2016 (correlation about 0.5), consistent with Hershey&apos;s 3- to 24-month hedging window.
          </Text>
        </Stack>

        <Stack gap={6}>
          <Text weight="semibold" style={{ color: theme.text.primary }}>
            Hershey&apos;s North American confectionery margin expanded in every quarter of 2026
          </Text>
          <Text size="small" tone="tertiary">
            Segment income as a percent of net sales
          </Text>
          <Row gap={16} align="center">
            <Key color={c[1]} op={0.6} text="2025" tc={theme.text.secondary} />
            <Key color={c[0]} text="2026" tc={theme.text.secondary} />
          </Row>
          <Margins c25={c[1]} c26={c[0]} label={theme.text.primary} axis={theme.text.tertiary} grid={theme.stroke.tertiary} />
          <Text tone="tertiary" size="small">
            Source: Hershey first-, second- and third-quarter 2026 earnings releases. Segment margin is a non-GAAP measure.
          </Text>
        </Stack>
      </div>
    </Stack>
  );
}
