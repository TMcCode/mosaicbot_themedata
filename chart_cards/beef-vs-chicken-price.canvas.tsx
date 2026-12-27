import { H1, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

// BLS Average Price Data, U.S. city average, monthly, Jan 2017 to Nov 2026.
// Ground beef, 100% beef, per lb (APU0000703112); chicken, fresh, whole, per lb (APU0000706111). null = no BLS print that month.
const START_YEAR = 2017;
const BEEF: (number | null)[] = [3.553,3.557,3.594,3.547,3.559,3.679,3.754,3.732,3.707,3.688,3.638,3.708,3.641,3.642,3.657,3.730,3.685,3.729,3.745,3.792,3.743,3.714,3.781,3.725,3.801,3.758,3.725,3.775,3.822,3.812,3.800,3.819,3.851,3.841,3.812,3.862,3.886,3.865,3.881,4.052,4.461,4.737,4.264,4.177,4.076,4.008,4.027,3.951,3.965,3.987,4.042,4.096,4.101,4.357,4.388,4.468,4.504,4.719,4.716,4.604,4.554,4.630,4.757,4.916,4.794,4.889,4.893,4.937,4.862,4.836,4.853,4.800,4.791,4.778,4.813,4.790,4.960,5.028,5.102,5.076,5.109,5.226,5.353,5.210,5.030,5.132,5.132,5.236,5.148,5.472,5.497,5.577,5.670,5.588,5.628,5.605,5.545,5.625,5.790,5.801,5.981,6.120,6.254,6.318,6.323,null,6.540,6.687,6.752,6.739,6.701,6.899,6.745,6.825,6.885,6.923,6.792,6.755,6.761];
const CHICKEN: (number | null)[] = [1.418,1.473,1.462,1.444,1.499,1.497,1.496,1.489,1.480,1.484,1.451,1.470,1.509,1.478,1.502,1.511,1.523,1.514,1.519,1.511,1.487,1.444,1.501,1.466,1.473,1.486,1.468,1.463,1.479,1.590,1.562,1.514,1.487,1.538,1.430,1.450,1.409,1.362,1.400,1.571,null,1.747,1.712,1.609,1.542,1.580,1.639,1.621,1.595,1.583,1.543,1.515,1.486,1.474,1.435,1.472,1.504,1.523,1.583,1.606,1.622,1.632,1.724,1.794,1.824,1.826,1.880,1.879,1.891,1.863,1.843,1.830,1.855,1.894,1.868,1.873,1.920,1.953,1.891,1.958,1.901,1.926,1.976,1.955,1.987,1.951,1.991,1.953,2.013,2.007,1.988,1.988,1.979,1.987,2.076,2.061,2.061,2.051,2.064,2.059,2.061,2.086,2.078,2.076,2.061,null,2.044,2.020,2.041,2.049,2.033,2.026,2.036,2.044,2.005,2.012,2.064,2.026,2.014];

function pct(a: (number | null)[]) {
  const first = a.find((v) => v !== null) as number;
  const last = [...a].reverse().find((v) => v !== null) as number;
  return Math.round((last / first - 1) * 100);
}

function lastVal(a: (number | null)[]) {
  return [...a].reverse().find((v) => v !== null) as number;
}

function Chart({ beef, chicken, label, axis, grid }: { beef: string; chicken: string; label: string; axis: string; grid: string }) {
  const width = 480;
  const height = 270;
  const left = 34;
  const right = 52;
  const top = 12;
  const bottom = 28;
  const maxY = 7;
  const n = BEEF.length;
  const x = (i: number) => left + (i / (n - 1)) * (width - left - right);
  const y = (v: number) => top + (1 - v / maxY) * (height - top - bottom);
  const path = (a: (number | null)[]) => {
    let d = "";
    let pen = false;
    a.forEach((v, i) => {
      if (v === null) return;
      d += (pen ? "L" : "M") + x(i).toFixed(1) + " " + y(v).toFixed(1) + " ";
      pen = true;
    });
    return d;
  };
  const years = Array.from({ length: 10 }, (_, k) => START_YEAR + k);
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Average retail price per pound, ground beef vs whole chicken">
      {[0, 1, 2, 3, 4, 5, 6, 7].map((t) => (
        <g key={t}>
          <line x1={left} x2={width - right} y1={y(t)} y2={y(t)} stroke={grid} strokeWidth={0.5} opacity={t === 0 ? 1 : 0.5} />
          <text x={left - 6} y={y(t) + 4} textAnchor="end" fill={axis} fontSize={10}>
            {"$" + t}
          </text>
        </g>
      ))}
      {years.map((yr, k) => (
        <text key={yr} x={x(k * 12)} y={height - 10} textAnchor="middle" fill={axis} fontSize={10}>
          {"'" + String(yr).slice(2)}
        </text>
      ))}
      <path d={path(BEEF)} fill="none" stroke={beef} strokeWidth={2.2} />
      <path d={path(CHICKEN)} fill="none" stroke={chicken} strokeWidth={2.2} />
      <text x={width - right + 6} y={y(lastVal(BEEF)) + 4} fill={beef} fontSize={12} fontWeight={700}>
        {"$" + lastVal(BEEF).toFixed(2)}
      </text>
      <text x={width - right + 6} y={y(lastVal(CHICKEN)) + 4} fill={chicken} fontSize={12} fontWeight={700}>
        {"$" + lastVal(CHICKEN).toFixed(2)}
      </text>
    </svg>
  );
}

export default function BeefVsChicken() {
  const theme = useHostTheme();
  const beef = theme.chart.sequence[0];
  const chicken = theme.chart.sequence[1];
  const Swatch = ({ color, text }: { color: string; text: string }) => (
    <Row gap={6} align="center">
      <span style={{ display: "inline-block", width: 12, height: 3, background: color, borderRadius: 2 }} />
      <Text size="small" style={{ color: theme.text.secondary }}>
        {text}
      </Text>
    </Row>
  );
  return (
    <Stack gap={16} style={{ padding: 20, maxWidth: 520, background: theme.bg.editor }}>
      <Row gap={10} align="center">
        <img src={STOCKTHEMES_ICON} alt="stockthemes.ai" width={38} height={25} />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <Stack gap={6}>
        <H1>{"The beef-chicken spread widened from $" + (BEEF[0]! - CHICKEN[0]!).toFixed(2) + " to $" + (lastVal(BEEF) - lastVal(CHICKEN)).toFixed(2) + " a pound"}</H1>
        <Text tone="secondary">Average U.S. retail price per pound, monthly.</Text>
      </Stack>

      <Row gap={16} align="center">
        <Swatch color={beef} text="Ground beef" />
        <Swatch color={chicken} text="Whole chicken" />
      </Row>

      <Chart beef={beef} chicken={chicken} label={theme.text.primary} axis={theme.text.tertiary} grid={theme.stroke.tertiary} />

      <Text tone="tertiary" size="small">
        Source: BLS Average Price Data, Jan 2017 to Nov 2026. Spread is beef minus chicken, Jan 2017 vs. Nov 2026, calculated by stockthemes.ai. No Oct 2025 print.
      </Text>
    </Stack>
  );
}
