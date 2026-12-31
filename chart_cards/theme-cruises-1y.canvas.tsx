import { H1, Link, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

const SLUG = "experiences-24-cruises";
const THEME_URL = `https://stockthemes.ai/themes/${SLUG}`;

// stockthemes.ai theme detail (chart_1y.performance), as of 2026-12-27. Manual theme weights; indexed to 100 at series start.
const DATES: string[] = [
  "2025-12-29", "2025-12-30", "2025-12-31", "2026-01-01", "2026-01-02", "2026-01-05",
  "2026-01-06", "2026-01-07", "2026-01-08", "2026-01-09", "2026-01-12", "2026-01-13",
  "2026-01-14", "2026-01-15", "2026-01-16", "2026-01-19", "2026-01-20", "2026-01-21",
  "2026-01-22", "2026-01-23", "2026-01-26", "2026-01-27", "2026-01-28", "2026-01-29",
  "2026-01-30", "2026-02-02", "2026-02-03", "2026-02-04", "2026-02-05", "2026-02-06",
  "2026-02-09", "2026-02-10", "2026-02-11", "2026-02-12", "2026-02-13", "2026-02-16",
  "2026-02-17", "2026-02-18", "2026-02-19", "2026-02-20", "2026-02-23", "2026-02-24",
  "2026-02-25", "2026-02-26", "2026-02-27", "2026-03-02", "2026-03-03", "2026-03-04",
  "2026-03-05", "2026-03-06", "2026-03-09", "2026-03-10", "2026-03-11", "2026-03-12",
  "2026-03-13", "2026-03-16", "2026-03-17", "2026-03-18", "2026-03-19", "2026-03-20",
  "2026-03-23", "2026-03-24", "2026-03-25", "2026-03-26", "2026-03-27", "2026-03-30",
  "2026-03-31", "2026-04-01", "2026-04-02", "2026-04-03", "2026-04-06", "2026-04-07",
  "2026-04-08", "2026-04-09", "2026-04-10", "2026-04-13", "2026-04-14", "2026-04-15",
  "2026-04-16", "2026-04-17", "2026-04-20", "2026-04-21", "2026-04-22", "2026-04-23",
  "2026-04-24", "2026-04-27", "2026-04-28", "2026-04-29", "2026-04-30", "2026-05-01",
  "2026-05-04", "2026-05-05", "2026-05-06", "2026-05-07", "2026-05-08", "2026-05-11",
  "2026-05-12", "2026-05-13", "2026-05-14", "2026-05-15", "2026-05-18", "2026-05-19",
  "2026-05-20", "2026-05-21", "2026-05-22", "2026-05-25", "2026-05-26", "2026-05-27",
  "2026-05-28", "2026-05-29", "2026-06-01", "2026-06-02", "2026-06-03", "2026-06-04",
  "2026-06-05", "2026-06-08", "2026-06-09", "2026-06-10", "2026-06-11", "2026-06-12",
  "2026-06-15", "2026-06-16", "2026-06-17", "2026-06-18", "2026-06-19", "2026-06-22",
  "2026-06-23", "2026-06-24", "2026-06-25", "2026-06-26", "2026-06-29", "2026-06-30",
  "2026-07-01", "2026-07-02", "2026-07-03", "2026-07-06", "2026-07-07", "2026-07-08",
  "2026-07-09", "2026-07-10", "2026-07-13", "2026-07-14", "2026-07-15", "2026-07-16",
  "2026-07-17", "2026-07-20", "2026-07-21", "2026-07-22", "2026-07-23", "2026-07-24",
  "2026-07-27", "2026-07-28", "2026-07-29", "2026-07-30", "2026-07-31", "2026-08-03",
  "2026-08-04", "2026-08-05", "2026-08-06", "2026-08-07", "2026-08-10", "2026-08-11",
  "2026-08-12", "2026-08-13", "2026-08-14", "2026-08-17", "2026-08-18", "2026-08-19",
  "2026-08-20", "2026-08-21", "2026-08-24", "2026-08-25", "2026-08-26", "2026-08-27",
  "2026-08-28", "2026-08-31", "2026-09-01", "2026-09-02", "2026-09-03", "2026-09-04",
  "2026-09-07", "2026-09-08", "2026-09-09", "2026-09-10", "2026-09-11", "2026-09-14",
  "2026-09-15", "2026-09-16", "2026-09-17", "2026-09-18", "2026-09-21", "2026-09-22",
  "2026-09-23", "2026-09-24", "2026-09-25", "2026-09-28", "2026-09-29", "2026-09-30",
  "2026-10-01", "2026-10-02", "2026-10-05", "2026-10-06", "2026-10-07", "2026-10-08",
  "2026-10-09", "2026-10-12", "2026-10-13", "2026-10-14", "2026-10-15", "2026-10-16",
  "2026-10-19", "2026-10-20", "2026-10-21", "2026-10-22", "2026-10-23", "2026-10-26",
  "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30", "2026-11-02", "2026-11-03",
  "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-09", "2026-11-10", "2026-11-11",
  "2026-11-12", "2026-11-13", "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19",
  "2026-11-20", "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27",
  "2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07",
  "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15",
  "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23",
  "2026-12-24"
];
const VALUES: number[] = [
  100.0, 100.0869, 99.267, 99.2704, 100.2444, 100.6569,
  103.9888, 104.6209, 104.5557, 105.6077, 105.0265, 103.1944,
  100.9035, 99.7144, 98.036, 97.8606, 94.9768, 97.0409,
  98.3556, 97.7748, 98.6469, 98.3174, 98.2585, 106.8805,
  103.5464, 107.8973, 105.5542, 106.4716, 105.0881, 111.9165,
  111.0276, 111.9531, 109.3752, 108.6712, 106.1982, 106.2337,
  109.9745, 109.8923, 107.3328, 108.8227, 104.9583, 107.7017,
  107.7252, 109.9982, 107.7381, 101.5119, 100.386, 98.778,
  96.9006, 93.9583, 96.1349, 95.5827, 95.4772, 90.0073,
  89.6824, 92.6403, 94.0521, 91.8997, 92.5351, 89.8556,
  94.2169, 93.6881, 95.3578, 93.4561, 89.1783, 88.1607,
  93.0255, 95.6608, 93.2619, 93.2483, 93.9659, 91.6508,
  98.7008, 98.375, 98.4219, 99.3136, 101.6647, 101.7913,
  98.0875, 103.9456, 102.4971, 97.7924, 96.0781, 94.8608,
  95.5607, 94.2702, 92.7894, 91.8599, 94.9142, 95.6882,
  91.8906, 93.7366, 99.9354, 98.0266, 96.6837, 93.3163,
  91.4892, 92.3018, 93.33, 91.1538, 91.2805, 88.5575,
  92.709, 94.0649, 93.7593, 94.1534, 97.0415, 100.9174,
  101.586, 101.9148, 101.3553, 101.1635, 99.9065, 102.2936,
  100.3559, 98.8776, 100.987, 97.099, 102.681, 105.1424,
  109.0438, 109.5915, 107.6017, 111.1757, 110.9422, 110.0422,
  109.8036, 111.9403, 112.2772, 112.8078, 113.4292, 111.763,
  109.4385, 107.6513, 107.6527, 105.6092, 103.9803, 102.0293,
  105.2553, 104.8231, 104.6676, 103.8853, 105.2336, 106.0987,
  104.665, 103.9595, 104.6459, 104.2129, 101.9744, 104.8686,
  108.3655, 112.7914, 111.5797, 109.9266, 109.4677, 113.5853,
  115.1257, 116.0893, 113.8684, 113.84, 110.2496, 109.8506,
  110.8123, 112.5509, 110.2964, 108.6746, 107.0791, 105.5543,
  102.6162, 104.1487, 104.5418, 104.9977, 103.938, 101.8106,
  100.8091, 97.2765, 94.6027, 95.1313, 95.1662, 95.0874,
  95.0557, 95.0765, 92.9258, 92.1376, 92.9345, 92.591,
  90.7268, 92.0291, 91.5069, 90.1279, 91.8144, 89.5493,
  88.5343, 89.2664, 91.0342, 90.7361, 95.7494, 95.464,
  96.3128, 98.9928, 98.346, 101.4377, 99.7209, 100.3077,
  100.8926, 100.5779, 101.1721, 99.278, 101.1508, 99.9534,
  100.8404, 103.3291, 103.6943, 102.7729, 99.7479, 101.3216,
  104.2057, 105.8758, 111.2854, 110.103, 112.8008, 109.8423,
  116.0953, 111.6087, 113.1739, 116.4286, 116.723, 116.6768,
  113.032, 113.18, 112.2495, 110.7393, 114.298, 108.8728,
  105.5298, 110.5581, 112.1385, 110.9557, 110.9571, 111.5481,
  115.3563, 119.394, 118.577, 119.0989, 118.0147, 116.8516,
  117.6533, 120.9909, 118.3317, 119.5913, 115.4499, 113.7295,
  113.7123, 114.8969, 119.6821, 118.5631, 116.5706, 116.8195,
  117.1922
];

const PERIOD_RETURN_PCT = 14.65;
const SERIES_START = "2025-12-29";
const SERIES_END = "2026-12-24";

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function fmtReturn(v: number, digits = 1) {
  return `${v >= 0 ? "+" : "\u2212"}${Math.abs(v).toFixed(digits)}%`;
}

function Cruises1yChart({ line, grid, axis, baseline }: { line: string; grid: string; axis: string; baseline: string }) {
  const width = 500;
  const height = 250;
  const left = 40;
  const right = 54;
  const top = 10;
  const bottom = 28;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const yMin = 85;
  const yMax = 125;
  const n = DATES.length;
  const t0 = Date.parse(DATES[0]);
  const t1 = Date.parse(DATES[n - 1]);
  const xAt = (i: number) => left + ((Date.parse(DATES[i]) - t0) / (t1 - t0)) * plotW;
  const yAt = (v: number) => top + plotH - ((v - yMin) / (yMax - yMin)) * plotH;
  const yTicks = [85, 95, 105, 115, 125];
  const endVal = VALUES[n - 1];

  const xTicks = DATES.map((d, i) => ({ d, i })).filter(({ d, i }) => {
    if (i === 0 || i === n - 1) return true;
    const month = d.slice(5, 7);
    const day = d.slice(8, 10);
    return day === "01" && ["04", "07", "10"].includes(month);
  });

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Cruises theme one-year indexed performance">
      {yTicks.map((t) => (
        <g key={t}>
          <line x1={left} x2={width - right} y1={yAt(t)} y2={yAt(t)} stroke={grid} strokeWidth={0.5} opacity={0.55} />
          <text x={left - 6} y={yAt(t) + 4} textAnchor="end" fill={axis} fontSize={10}>
            {t}
          </text>
        </g>
      ))}
      <line
        x1={left}
        x2={width - right}
        y1={yAt(100)}
        y2={yAt(100)}
        stroke={baseline}
        strokeWidth={1}
        strokeDasharray="4 4"
      />
      {xTicks.map(({ d, i }) => {
        const label =
          i === 0
            ? `Dec '${d.slice(2, 4)}`
            : i === n - 1
              ? `Dec '${d.slice(2, 4)}`
              : `${MONTHS[Number(d.slice(5, 7)) - 1]} '${d.slice(2, 4)}`;
        return (
          <text key={`${d}-${i}`} x={xAt(i)} y={height - 8} textAnchor="middle" fill={axis} fontSize={10}>
            {label}
          </text>
        );
      })}
      <polyline
        fill="none"
        stroke={line}
        strokeWidth={2.5}
        strokeLinejoin="round"
        strokeLinecap="round"
        points={VALUES.map((v, i) => `${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`).join(" ")}
      />
      <circle cx={xAt(n - 1)} cy={yAt(endVal)} r={3.5} fill={line} />
      <text x={width - right + 6} y={yAt(endVal) + 4} fill={line} fontSize={12} fontWeight={600}>
        {fmtReturn(PERIOD_RETURN_PCT, 2)}
      </text>
    </svg>
  );
}

export default function CruisesTheme1y() {
  const theme = useHostTheme();
  const line = theme.chart.sequence[0];
  return (
    <Stack gap={16} style={{ padding: 20, maxWidth: 520, background: theme.bg.editor }}>
      <Row gap={10} align="center">
        <img src={STOCKTHEMES_ICON} alt="stockthemes.ai" width={38} height={25} />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <Stack gap={6}>
        <H1>Cruises theme returned {fmtReturn(PERIOD_RETURN_PCT, 2)} over the past year</H1>
        <Text tone="secondary">
          One-year theme index (manual weights), rebased to 100 at the start of the published window (29 Dec 2025 through 24 Dec 2026).
        </Text>
      </Stack>

      <Cruises1yChart line={line} grid={theme.stroke.tertiary} axis={theme.text.tertiary} baseline={theme.stroke.tertiary} />

      <Text tone="tertiary" size="small">
        Source:{" "}
        <Link href={THEME_URL} style={{ color: theme.text.link }}>
          stockthemes.ai — Cruises
        </Link>{" "}
        (theme performance, as of 27 Dec 2026). 1-year return matches the theme page Period metric. Constituents include RCL, CCL, NCLH, VIK, DIS, LIND, TUI1.XETRA, and OSW.
      </Text>
    </Stack>
  );
}
