import { H1, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

const ITEMS = [
  { name: "Trusts & estates units", v: 35, hi: true },
  { name: "Gross merchandise value", v: 23 },
  { name: "Revenue", v: 19 },
  { name: "Orders", v: 15 },
  { name: "Active buyers (TTM)", v: 13 },
];

function Bars({ hi, base, label, grid }: { hi: string; base: string; label: string; grid: string }) {
  const width = 480;
  const left = 150;
  const right = 48;
  const rowH = 38;
  const maxV = 40;
  const plotW = width - left - right;
  const height = ITEMS.length * rowH + 6;
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="The RealReal Q3 2026 year-over-year growth by metric">
      <line x1={left} x2={left} y1={0} y2={height} stroke={grid} strokeWidth={1} />
      {ITEMS.map((it, i) => {
        const y = 3 + i * rowH;
        const w = (it.v / maxV) * plotW;
        return (
          <g key={it.name}>
            <text x={left - 10} y={y + 23} textAnchor="end" fill={label} fontSize={12} fontWeight={it.hi ? 700 : 400}>
              {it.name}
            </text>
            <rect x={left} y={y + 6} width={w} height={rowH - 14} rx={2} fill={it.hi ? hi : base} opacity={it.hi ? 1 : 0.6} />
            <text x={left + w + 6} y={y + 23} fill={label} fontSize={13} fontWeight={700}>
              {"+" + it.v + "%"}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

const START_YEAR = 2000;
const SERIES: { name: string; values: number[] }[] = [
  { name: "Baby Boomers", values: [1.388, 1.422, 1.436, 1.477, 1.507, 1.524, 1.532, 1.561, 1.583, 1.61, 1.619, 1.626, 1.645, 1.66, 1.668, 1.683, 1.708, 1.718, 1.738, 1.757, 1.778, 1.811, 1.818, 1.829, 1.858, 1.869, 1.878, 1.892, 1.916, 1.933, 1.942, 1.977, 2.005, 2.017, 2.04, 2.051, 2.056, 2.061, 2.059, 2.085, 2.092, 2.097, 2.103, 2.104, 2.108, 2.121, 2.115, 2.115, 2.128, 2.122, 2.118, 2.121, 2.126, 2.119, 2.111, 2.118, 2.124, 2.133, 2.15, 2.159, 2.169, 2.193, 2.201, 2.209, 2.226, 2.246, 2.249, 2.245, 2.25, 2.244, 2.235, 2.241, 2.251, 2.257, 2.258, 2.265, 2.279, 2.279, 2.282, 2.295, 2.305, 2.299, 2.355, 2.405, 2.446, 2.56, 2.641, 2.727, 2.827, 2.868, 2.918, 2.946, 2.983, 3.017, 3.028, 3.046, 3.077, 3.094, 3.115, 3.158, 3.198, 3.254, 3.308, 3.33, 3.415, 3.517, 3.646] },
  { name: "Gen X", values: [0.454, 0.476, 0.486, 0.513, 0.534, 0.547, 0.555, 0.574, 0.59, 0.609, 0.616, 0.621, 0.635, 0.647, 0.653, 0.663, 0.682, 0.687, 0.7, 0.732, 0.766, 0.811, 0.833, 0.858, 0.902, 0.927, 0.95, 0.98, 1.023, 1.059, 1.087, 1.108, 1.119, 1.115, 1.125, 1.127, 1.122, 1.114, 1.098, 1.111, 1.104, 1.095, 1.084, 1.106, 1.126, 1.158, 1.163, 1.18, 1.21, 1.216, 1.225, 1.241, 1.262, 1.268, 1.269, 1.266, 1.267, 1.266, 1.274, 1.28, 1.283, 1.3, 1.295, 1.293, 1.305, 1.324, 1.312, 1.335, 1.371, 1.394, 1.414, 1.444, 1.483, 1.517, 1.547, 1.579, 1.631, 1.666, 1.689, 1.692, 1.694, 1.684, 1.725, 1.762, 1.798, 1.894, 1.96, 2.028, 2.111, 2.137, 2.173, 2.202, 2.235, 2.268, 2.277, 2.297, 2.323, 2.336, 2.35, 2.379, 2.416, 2.456, 2.485, 2.513, 2.549, 2.569, 2.576] },
  { name: "Millennials", values: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.007, 0.009, 0.012, 0.015, 0.018, 0.021, 0.025, 0.028, 0.032, 0.036, 0.041, 0.045, 0.051, 0.056, 0.063, 0.072, 0.077, 0.083, 0.094, 0.1, 0.106, 0.115, 0.127, 0.137, 0.146, 0.16, 0.171, 0.178, 0.19, 0.201, 0.21, 0.217, 0.221, 0.237, 0.246, 0.255, 0.262, 0.276, 0.289, 0.308, 0.313, 0.327, 0.348, 0.355, 0.365, 0.378, 0.396, 0.405, 0.41, 0.426, 0.445, 0.463, 0.488, 0.513, 0.537, 0.57, 0.585, 0.604, 0.636, 0.678, 0.687, 0.699, 0.723, 0.736, 0.745, 0.761, 0.785, 0.806, 0.822, 0.835, 0.878, 0.899, 0.899, 0.92, 0.942, 0.951, 1.008, 1.06, 1.117, 1.229, 1.313, 1.398, 1.501, 1.545, 1.603, 1.638, 1.674, 1.716, 1.732, 1.768, 1.81, 1.836, 1.867, 1.915, 1.99, 2.063, 2.119, 2.171, 2.266, 2.347, 2.396] },
  { name: "Silent Generation", values: [1.205, 1.207, 1.226, 1.212, 1.205, 1.207, 1.217, 1.22, 1.213, 1.209, 1.238, 1.258, 1.245, 1.25, 1.278, 1.296, 1.306, 1.345, 1.338, 1.352, 1.348, 1.324, 1.329, 1.336, 1.308, 1.313, 1.324, 1.312, 1.279, 1.262, 1.253, 1.23, 1.229, 1.239, 1.223, 1.188, 1.164, 1.158, 1.154, 1.127, 1.109, 1.085, 1.072, 1.049, 1.045, 1.022, 1.041, 1.023, 0.994, 0.996, 0.993, 0.988, 0.968, 0.965, 0.976, 0.967, 0.943, 0.935, 0.921, 0.9, 0.883, 0.873, 0.884, 0.885, 0.87, 0.844, 0.863, 0.857, 0.842, 0.831, 0.822, 0.822, 0.81, 0.801, 0.79, 0.792, 0.76, 0.743, 0.754, 0.763, 0.768, 0.767, 0.782, 0.796, 0.795, 0.814, 0.828, 0.846, 0.861, 0.873, 0.882, 0.857, 0.838, 0.814, 0.789, 0.755, 0.728, 0.7, 0.673, 0.651, 0.612, 0.587, 0.569, 0.57, 0.551, 0.518, 0.483] },
];

function Lines({ colors, label, axis, grid }: { colors: string[]; label: string; axis: string; grid: string }) {
  const width = 480;
  const height = 300;
  const left = 34;
  const right = 150;
  const top = 12;
  const bottom = 26;
  const maxY = 4;
  const n = SERIES[0].values.length;
  const x = (i: number) => left + (i / (n - 1)) * (width - left - right);
  const y = (v: number) => top + (1 - v / maxY) * (height - top - bottom);
  const years = [2000, 2005, 2010, 2015, 2020, 2025];
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Consumer durables held by generation">
      {[0, 1, 2, 3, 4].map((t) => (
        <g key={t}>
          <line x1={left} x2={width - right} y1={y(t)} y2={y(t)} stroke={grid} strokeWidth={0.5} opacity={t === 0 ? 1 : 0.5} />
          <text x={left - 6} y={y(t) + 4} textAnchor="end" fill={axis} fontSize={10}>
            {"$" + t + "T"}
          </text>
        </g>
      ))}
      {years.map((yr) => (
        <text key={yr} x={x((yr - START_YEAR) * 4)} y={height - 8} textAnchor="middle" fill={axis} fontSize={10}>
          {"'" + String(yr).slice(2)}
        </text>
      ))}
      {SERIES.map((s, k) => {
        const d = s.values.map((v, i) => (i ? "L" : "M") + x(i).toFixed(1) + " " + y(v).toFixed(1)).join(" ");
        const lv = s.values[s.values.length - 1];
        return (
          <g key={s.name}>
            <path d={d} fill="none" stroke={colors[k]} strokeWidth={2.2} />
            <text x={width - right + 6} y={y(lv) + 4 + (s.name === "Gen X" ? -5 : s.name === "Millennials" ? 6 : 0)} fill={colors[k]} fontSize={11} fontWeight={700}>
              {s.name + " $" + lv.toFixed(2) + "T"}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export default function SecondhandSupplyAndOwnership() {
  const theme = useHostTheme();
  const colors = [theme.chart.sequence[0], theme.chart.sequence[1], theme.chart.sequence[2], theme.chart.sequence[3]];
  return (
    <Stack gap={16} style={{ padding: 20, maxWidth: 1060, background: theme.bg.editor }}>
      <Row gap={10} align="center">
        <img src={STOCKTHEMES_ICON} alt="stockthemes.ai" width={38} height={25} />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <H1>Who is selling the stuff, and who owns it</H1>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 28, alignItems: "start" }}>
        <Stack gap={6}>
          <Text weight="semibold" style={{ color: theme.text.primary }}>
            The RealReal&apos;s trusts and estates channel grew faster than its sales
          </Text>
          <Text size="small" tone="tertiary">
            Q3 2026 year-over-year growth
          </Text>
          <Bars hi={colors[0]} base={colors[1]} label={theme.text.primary} grid={theme.stroke.tertiary} />
          <Text tone="tertiary" size="small">
            Source: The RealReal Q3 2026 results and earnings call. Trusts &amp; estates growth is units; its dollar size is not disclosed. Active buyers are trailing twelve months.
          </Text>
        </Stack>

        <Stack gap={6}>
          <Text weight="semibold" style={{ color: theme.text.primary }}>
            Baby Boomers hold 40% of U.S. consumer durables as the Silent Generation&apos;s share shrinks
          </Text>
          <Text size="small" tone="tertiary">
            Value of consumer durable goods held, by generation
          </Text>
          <Lines colors={colors} label={theme.text.primary} axis={theme.text.tertiary} grid={theme.stroke.tertiary} />
          <Text tone="tertiary" size="small">
            Source: Federal Reserve Distributional Financial Accounts, through Q3 2026. Durables include vehicles, furniture and appliances, so this is a broad proxy, not a measure of collectibles.
          </Text>
        </Stack>
      </div>
    </Stack>
  );
}
