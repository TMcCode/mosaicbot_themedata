import { H1, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

// Cox Automotive Q4 2026 Forecast and 2027 Outlook (December 16, 2026), slide 47: EV lease maturities ~301K in 2026, ~589K in 2027 (+96%), ~656K in 2028. The December deck does not restate a 2025 figure.
const BARS = [
  { label: "2026E", v: 301 },
  { label: "2027E", v: 589 },
  { label: "2028E", v: 656 },
];

function WallChart({ bar, label, axis, grid }: { bar: string; label: string; axis: string; grid: string }) {
  const width = 480;
  const height = 300;
  const left = 40;
  const top = 22;
  const bottom = 30;
  const maxY = 800;
  const plotH = height - top - bottom;
  const y = (v: number) => top + (1 - v / maxY) * plotH;
  const slot = (width - left) / BARS.length;
  const barW = 86;
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Estimated annual EV lease maturities, 2026 to 2028">
      {[0, 200, 400, 600, 800].map((t) => (
        <g key={t}>
          <line x1={left} x2={width} y1={y(t)} y2={y(t)} stroke={grid} strokeWidth={0.5} opacity={t === 0 ? 1 : 0.5} />
          <text x={left - 6} y={y(t) + 4} textAnchor="end" fill={axis} fontSize={10}>
            {t === 0 ? "0" : t + "K"}
          </text>
        </g>
      ))}
      {BARS.map((b, i) => {
        const cx = left + slot * i + slot / 2;
        return (
          <g key={b.label}>
            <rect x={cx - barW / 2} y={y(b.v)} width={barW} height={y(0) - y(b.v)} fill={bar} />
            <text x={cx} y={y(b.v) - 6} textAnchor="middle" fill={label} fontSize={13} fontWeight={700}>
              {b.v + "K"}
            </text>
            <text x={cx} y={height - 10} textAnchor="middle" fill={label} fontSize={12} fontWeight={600}>
              {b.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

// OPENLANE Q3 2026 earnings call (Nov 4, 2026), CEO Peter Kelly: EVs are "about 15-ish percent" of off-lease maturities across customers,
// but "more like 30-plus percent of the vehicles getting returned" because consumer payoff rates on EVs are much lower.
const COLS = [
  { label: "Maturing leases", ev: 15, evLabel: "~15%", other: 85, otherLabel: "~85%" },
  { label: "Vehicles returned", ev: 30, evLabel: "30%+", other: 70, otherLabel: "<70%" },
];

function ReturnsChart({ ev, other, label, axis, grid }: { ev: string; other: string; label: string; axis: string; grid: string }) {
  const width = 480;
  const height = 320;
  const left = 40;
  const top = 22;
  const bottom = 34;
  const plotH = height - top - bottom;
  const y = (v: number) => top + (1 - v / 100) * plotH;
  const slot = (width - left) / COLS.length;
  const barW = 120;
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="EV share of maturing leases versus vehicles returned">
      {[0, 25, 50, 75, 100].map((t) => (
        <g key={t}>
          <line x1={left} x2={width} y1={y(t)} y2={y(t)} stroke={grid} strokeWidth={0.5} opacity={t === 0 ? 1 : 0.5} />
          <text x={left - 6} y={y(t) + 4} textAnchor="end" fill={axis} fontSize={10}>
            {t + "%"}
          </text>
        </g>
      ))}
      {COLS.map((c, i) => {
        const cx = left + slot * i + slot / 2;
        const x0 = cx - barW / 2;
        return (
          <g key={c.label}>
            <rect x={x0} y={y(c.ev)} width={barW} height={y(0) - y(c.ev)} fill={ev} />
            <text x={cx} y={(y(0) + y(c.ev)) / 2 + 6} textAnchor="middle" fill="#fff" fontSize={17} fontWeight={700}>
              {c.evLabel}
            </text>
            <rect x={x0} y={y(100)} width={barW} height={y(c.ev) - y(100)} fill={other} opacity={0.6} />
            <text x={cx} y={(y(c.ev) + y(100)) / 2 + 5} textAnchor="middle" fill="#fff" fontSize={13} fontWeight={600}>
              {c.otherLabel}
            </text>
            <text x={cx} y={height - 10} textAnchor="middle" fill={label} fontSize={12} fontWeight={600}>
              {c.label}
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

export default function EvLeaseWallAndReturns() {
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
            EV lease maturities nearly double in 2027, then rise again in 2028
          </Text>
          <Text size="small" tone="tertiary">
            Estimated annual EV lease maturities, thousands of vehicles
          </Text>
          <WallChart bar={c[0]} label={theme.text.primary} axis={theme.text.tertiary} grid={theme.stroke.tertiary} />
          <Text tone="tertiary" size="small">
            Source: Cox Automotive Q4 2026 Forecast and 2027 Outlook (December 2026). Figures as reported: ~301K, ~589K, ~656K.
          </Text>
        </Stack>

        <Stack gap={6}>
          <Text weight="semibold" style={{ color: theme.text.primary }}>
            EVs are 15% of maturing leases but more than 30% of vehicles returned
          </Text>
          <Text size="small" tone="tertiary">
            Share of off-lease volume across OPENLANE&apos;s customers
          </Text>
          <Row gap={16} align="center">
            <Key color={c[0]} text="EV" tc={theme.text.secondary} />
            <Key color={c[1]} op={0.6} text="Non-EV" tc={theme.text.secondary} />
          </Row>
          <ReturnsChart ev={c[0]} other={c[1]} label={theme.text.primary} axis={theme.text.tertiary} grid={theme.stroke.tertiary} />
          <Text tone="tertiary" size="small">
            Source: OPENLANE Q3 2026 earnings call, November 4, 2026. Management figures are approximate (&quot;15-ish percent&quot; and &quot;30-plus percent&quot;). EVs return at a higher rate because consumers pay off EV leases less often.
          </Text>
        </Stack>
      </div>
    </Stack>
  );
}
