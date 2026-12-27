import { H1, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

// Zatz et al., J Nutr Educ Behav 2021;53(6):471-479. 137 shoppers, 5,573 transactions (1,062 online curbside pickup, 4,511 in-store),
// two Maine supermarkets of one chain, 44 weeks of data from 2015-2017. Paired comparisons within shopper.
const BASKET = [
  { name: "Spend per transaction", inStore: 78.88, online: 113.58, fmt: (v: number) => "$" + v.toFixed(2), pct: "+44%" },
  { name: "Items per transaction", inStore: 26.6, online: 38.3, fmt: (v: number) => v.toFixed(1), pct: "+44%" },
];
const CATS = [
  { name: "Grain-based desserts", v: -1.29 },
  { name: "Candy", v: -0.65 },
  { name: "Cold or frozen desserts", v: -0.52 },
];

type Colors = { online: string; inStore: string; label: string; axis: string; grid: string };

function PanelTitle({ label, text }: { label: string; text: string }) {
  return (
    <Text weight="semibold" style={{ color: label }}>
      {text}
    </Text>
  );
}

function BasketPanel({ c }: { c: Colors }) {
  const width = 480;
  const left = 158;
  const right = 90;
  const plotW = width - left - right;
  const barH = 16;
  const groupH = 58;
  const height = BASKET.length * groupH + 6;
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Online vs in-store basket size per transaction">
      <line x1={left} x2={left} y1={0} y2={height} stroke={c.grid} strokeWidth={1} />
      {BASKET.map((b, i) => {
        const y = 4 + i * groupH;
        const max = b.online;
        const wIn = (b.inStore / max) * plotW;
        const wOn = plotW;
        return (
          <g key={b.name}>
            <text x={left - 10} y={y + 28} textAnchor="end" fill={c.label} fontSize={12}>
              {b.name}
            </text>
            <rect x={left} y={y + 4} width={wIn} height={barH} rx={2} fill={c.inStore} />
            <text x={left + wIn + 6} y={y + 4 + 12} fill={c.axis} fontSize={11}>
              {b.fmt(b.inStore)} in-store
            </text>
            <rect x={left} y={y + 4 + barH + 4} width={wOn} height={barH} rx={2} fill={c.online} />
            <text x={left + wOn + 6} y={y + 4 + barH + 4 + 12} fill={c.label} fontSize={11} fontWeight={600}>
              {b.fmt(b.online)} online
            </text>
            <text x={left + wOn / 2} y={y + 4 + barH + 4 + 12} textAnchor="middle" fill="#fff" fontSize={11} fontWeight={700}>
              {b.pct}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

function CategoryPanel({ c }: { c: Colors }) {
  const width = 480;
  const left = 150;
  const right = 20;
  const rowH = 32;
  const min = -1.5;
  const max = 0;
  const plotW = width - left - right;
  const x = (v: number) => left + ((v - min) / (max - min)) * plotW;
  const height = CATS.length * rowH + 22;
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Online vs in-store spending per transaction by category">
      {[-1.5, -1.0, -0.5, 0].map((t) => (
        <g key={t}>
          <line x1={x(t)} x2={x(t)} y1={0} y2={CATS.length * rowH} stroke={c.grid} strokeWidth={t === 0 ? 1.2 : 0.5} opacity={t === 0 ? 1 : 0.5} />
          <text x={x(t)} y={CATS.length * rowH + 15} textAnchor="middle" fill={c.axis} fontSize={10}>
            {t === 0 ? "$0" : "\u2212$" + Math.abs(t).toFixed(2)}
          </text>
        </g>
      ))}
      {CATS.map((r, i) => {
        const y = i * rowH;
        return (
          <g key={r.name}>
            <text x={left - 10} y={y + rowH / 2 + 4} textAnchor="end" fill={c.label} fontSize={12}>
              {r.name}
            </text>
            <rect x={x(r.v)} y={y + 7} width={x(0) - x(r.v)} height={rowH - 14} rx={2} fill={c.online} />
            <text x={x(r.v) + 8} y={y + rowH / 2 + 4} fill="#fff" fontSize={12} fontWeight={700}>
              {"\u2212$" + Math.abs(r.v).toFixed(2)}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export default function OnlineGroceryImpulse() {
  const theme = useHostTheme();
  const c: Colors = {
    online: theme.chart.sequence[0],
    inStore: theme.chart.sequence[1],
    label: theme.text.primary,
    axis: theme.text.tertiary,
    grid: theme.stroke.tertiary,
  };
  return (
    <Stack gap={16} style={{ padding: 20, maxWidth: 520, background: theme.bg.editor }}>
      <Row gap={10} align="center">
        <img src={STOCKTHEMES_ICON} alt="stockthemes.ai" width={38} height={25} />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <Stack gap={6}>
        <H1>Online grocery baskets were 44% bigger, with less spent on candy and desserts</H1>
        <Text tone="secondary">Same shoppers, online (curbside pickup) vs. in-store, per transaction. Data from 2015 to 2017.</Text>
      </Stack>

      <Stack gap={8}>
        <PanelTitle label={c.label} text="Basket size" />
        <BasketPanel c={c} />
      </Stack>

      <Stack gap={8}>
        <PanelTitle label={c.label} text="Online minus in-store spending, by category" />
        <CategoryPanel c={c} />
      </Stack>

      <Text tone="tertiary" size="small">
        Source: Zatz et al., J Nutr Educ Behav (2021). 137 shoppers, 5,573 transactions, two Maine supermarkets, one chain.
      </Text>
    </Stack>
  );
}
