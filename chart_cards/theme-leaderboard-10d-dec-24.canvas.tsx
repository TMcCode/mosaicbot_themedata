import { H1, Link, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";
// StockThemes Leaderboard, selected themes through Dec 24, 2026, excluding nano-cap-driven outliers.
// Theme returns in percent over 10 days, 1 month, and year to date. Order follows the source table.
type ThemeRow = { name: string; slug: string; d10: number; m1: number; ytd: number };

const WINNERS: ThemeRow[] = [
  { name: "Broadband Equipment", slug: "telecom-24-broadband-equipment-cpe", d10: 19.4, m1: 24.1, ytd: 15.7 },
  { name: "Home Networking & Wi-Fi", slug: "consumer-electronics-26-home-networking-wi-fi", d10: 17.8, m1: 26.1, ytd: 32.0 },
  { name: "Quantum Computing", slug: "quantum-computers-25-quantum-computing", d10: 17.4, m1: 64.5, ytd: -17.6 },
  { name: "Small Modular Reactors", slug: "nuclear-25-smrs-microreactors-advanced-reactors", d10: 16.9, m1: 14.2, ytd: -46.0 },
  { name: "Inference Compute & Accelerators", slug: "ai-26-inference-compute-accelerators", d10: 16.6, m1: 16.2, ytd: 18.5 },
  { name: "Weight Management Platforms", slug: "consumer-wellness-26-consumer-wellness-weight-management-platforms", d10: 16.1, m1: 12.8, ytd: -36.9 },
  { name: "Agent Identity & Governance", slug: "agentic-utilities-26-agent-identity-governance-zerotrust", d10: 15.7, m1: 28.5, ytd: 96.7 },
  { name: "Data Sovereignty", slug: "ai-26-data-sovereignty", d10: 14.8, m1: 22.4, ytd: 73.0 },
];

const LOSERS: ThemeRow[] = [
  { name: "US Cannabis Operators", slug: "cannabis-24-u-s-cannabis-operators-msos", d10: -28.4, m1: -26.2, ytd: -56.8 },
  { name: "Corporate AI Reinventions", slug: "ai-26-corporate-ai-reinventions", d10: -18.7, m1: -19.2, ytd: -78.0 },
  { name: "Chinese Packaging & Testing", slug: "china-semis-26-chinese-packaging-testing", d10: -14.1, m1: 4.6, ytd: 40.3 },
  { name: "Chinese Foundries", slug: "china-semis-26-chinese-foundries", d10: -12.7, m1: -9.4, ytd: -21.5 },
  { name: "Chinese Semiconductor Equipment", slug: "china-semis-26-chinese-semis-equipment", d10: -12.3, m1: 4.5, ytd: 51.4 },
  { name: "IC Substrates", slug: "chips-26-ic-substrates", d10: -11.9, m1: -8.4, ytd: 133.6 },
  { name: "Upstream AI Materials", slug: "ai-bottleneck-26-upstream-ai-materials", d10: -11.7, m1: -7.5, ytd: 41.9 },
  { name: "Chinese Memory Chips", slug: "china-semis-26-chinese-memory-chips", d10: -11.6, m1: -2.2, ytd: -0.7 },
];

const MIN = -30;
const MAX = 20;
const COLS = "minmax(0, 1fr) 150px 52px 52px 58px";

function pct(v: number) {
  return `${v > 0 ? "+" : v < 0 ? "\u2212" : ""}${Math.abs(v).toFixed(1)}%`;
}

type Colors = { pos: string; neg: string; label: string; muted: string; axis: string; grid: string };

function Bar({ v, c }: { v: number; c: Colors }) {
  const span = MAX - MIN;
  const zero = (-MIN / span) * 100;
  const w = (Math.abs(v) / span) * 100;
  const left = v >= 0 ? zero : zero - w;
  return (
    <div style={{ position: "relative", height: 14 }}>
      <div style={{ position: "absolute", left: `${zero}%`, top: -4, bottom: -4, width: 1, background: c.grid }} />
      <div style={{ position: "absolute", left: `${left}%`, width: `${w}%`, top: 0, bottom: 0, borderRadius: 2, background: v < 0 ? c.neg : c.pos }} />
    </div>
  );
}

function Panel({ title, rows, c }: { title: string; rows: ThemeRow[]; c: Colors }) {
  const num = { fontSize: 12, textAlign: "right" as const, fontVariantNumeric: "tabular-nums" as const };
  return (
    <Stack gap={4}>
      <div style={{ display: "grid", gridTemplateColumns: COLS, columnGap: 12, alignItems: "end", paddingBottom: 6, borderBottom: `1px solid ${c.grid}` }}>
        <Text weight="semibold">{title}</Text>
        <span style={{ fontSize: 11, color: c.axis, textAlign: "center" }}>10-day return</span>
        <span style={{ ...num, fontSize: 11, color: c.axis }}>10D</span>
        <span style={{ ...num, fontSize: 11, color: c.axis }}>1M</span>
        <span style={{ ...num, fontSize: 11, color: c.axis }}>YTD</span>
      </div>
      {rows.map((r) => (
        <div key={r.slug} style={{ display: "grid", gridTemplateColumns: COLS, columnGap: 12, alignItems: "center", padding: "5px 0" }}>
          <Link href={`https://stockthemes.ai/themes/${r.slug}`} style={{ fontSize: 13 }}>
            {r.name}
          </Link>
          <Bar v={r.d10} c={c} />
          <span style={{ ...num, color: c.label, fontWeight: 600 }}>{pct(r.d10)}</span>
          <span style={{ ...num, color: c.muted }}>{pct(r.m1)}</span>
          <span style={{ ...num, color: c.muted }}>{pct(r.ytd)}</span>
        </div>
      ))}
    </Stack>
  );
}

export default function ThemeLeaderboard10d() {
  const theme = useHostTheme();
  const c: Colors = {
    pos: theme.chart.sequence[0],
    neg: theme.chart.sequence[1],
    label: theme.text.primary,
    muted: theme.text.secondary,
    axis: theme.text.tertiary,
    grid: theme.stroke.tertiary,
  };
  return (
    <Stack gap={16} style={{ padding: 20, maxWidth: 640, background: theme.bg.editor }}>
      <Row gap={10} align="center">
        <img src={STOCKTHEMES_ICON} alt="stockthemes.ai" width={38} height={25} />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <Stack gap={6}>
        <H1>Networking themes led 10-day gains while Chinese chip themes sold off</H1>
        <Text tone="secondary">
          Theme returns through December 24. Bars show the 10-day return on one shared scale; 1M and YTD are for context.
        </Text>
      </Stack>

      <Panel title="The winners" rows={WINNERS} c={c} />
      <Panel title="The losers" rows={LOSERS} c={c} />

      <Text tone="tertiary" size="small">
        Source: StockThemes Leaderboard. Selected themes through December 24, excluding nano-cap-driven outliers. Theme names link to their stockthemes.ai pages.
      </Text>
    </Stack>
  );
}
