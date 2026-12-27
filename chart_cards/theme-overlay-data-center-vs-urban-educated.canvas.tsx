import {
  H1,
  Row,
  Stack,
  Text,
  useHostTheme,
} from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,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";

// stockthemes.ai theme indexes and SPY (adjusted close), sampled every 5 trading days to 2026-10-30; after that, points are implied by published period returns (1M, MTD, 10D, 1D, YTD)
// each rebased to 100 at 2022-11-30 (ChatGPT launch).
// Local copy of the sidecars ends 2026-10-30; refresh from the live sidecars to extend.
const DATES: string[] = ["2022-11-30", "2022-12-07", "2022-12-14", "2022-12-21", "2022-12-28", "2023-01-04", "2023-01-11", "2023-01-18", "2023-01-25", "2023-02-01", "2023-02-08", "2023-02-15", "2023-02-22", "2023-03-01", "2023-03-08", "2023-03-15", "2023-03-22", "2023-03-29", "2023-04-05", "2023-04-12", "2023-04-19", "2023-04-26", "2023-05-03", "2023-05-10", "2023-05-17", "2023-05-24", "2023-05-31", "2023-06-07", "2023-06-14", "2023-06-21", "2023-06-28", "2023-07-05", "2023-07-12", "2023-07-19", "2023-07-26", "2023-08-02", "2023-08-09", "2023-08-16", "2023-08-23", "2023-08-30", "2023-09-06", "2023-09-13", "2023-09-20", "2023-09-27", "2023-10-04", "2023-10-11", "2023-10-18", "2023-10-25", "2023-11-01", "2023-11-08", "2023-11-15", "2023-11-22", "2023-11-29", "2023-12-06", "2023-12-13", "2023-12-20", "2023-12-27", "2024-01-03", "2024-01-10", "2024-01-17", "2024-01-24", "2024-01-31", "2024-02-07", "2024-02-14", "2024-02-21", "2024-02-28", "2024-03-06", "2024-03-13", "2024-03-20", "2024-03-27", "2024-04-03", "2024-04-10", "2024-04-17", "2024-04-24", "2024-05-01", "2024-05-08", "2024-05-15", "2024-05-22", "2024-05-29", "2024-06-05", "2024-06-12", "2024-06-19", "2024-06-26", "2024-07-03", "2024-07-10", "2024-07-17", "2024-07-24", "2024-07-31", "2024-08-07", "2024-08-14", "2024-08-21", "2024-08-28", "2024-09-04", "2024-09-11", "2024-09-18", "2024-09-25", "2024-10-02", "2024-10-09", "2024-10-16", "2024-10-23", "2024-10-30", "2024-11-06", "2024-11-13", "2024-11-20", "2024-11-27", "2024-12-04", "2024-12-11", "2024-12-18", "2024-12-25", "2025-01-01", "2025-01-08", "2025-01-15", "2025-01-22", "2025-01-29", "2025-02-05", "2025-02-12", "2025-02-19", "2025-02-26", "2025-03-05", "2025-03-12", "2025-03-19", "2025-03-26", "2025-04-02", "2025-04-09", "2025-04-16", "2025-04-23", "2025-04-30", "2025-05-07", "2025-05-14", "2025-05-21", "2025-05-28", "2025-06-04", "2025-06-11", "2025-06-18", "2025-06-25", "2025-07-02", "2025-07-09", "2025-07-16", "2025-07-23", "2025-07-30", "2025-08-06", "2025-08-13", "2025-08-20", "2025-08-27", "2025-09-03", "2025-09-10", "2025-09-17", "2025-09-24", "2025-10-01", "2025-10-08", "2025-10-15", "2025-10-22", "2025-10-29", "2025-11-05", "2025-11-12", "2025-11-19", "2025-11-26", "2025-12-03", "2025-12-10", "2025-12-17", "2025-12-24", "2025-12-31", "2026-01-07", "2026-01-14", "2026-01-21", "2026-01-28", "2026-02-04", "2026-02-11", "2026-02-18", "2026-02-25", "2026-03-04", "2026-03-11", "2026-03-18", "2026-03-25", "2026-04-01", "2026-04-08", "2026-04-15", "2026-04-22", "2026-04-29", "2026-05-06", "2026-05-13", "2026-05-20", "2026-05-27", "2026-06-03", "2026-06-10", "2026-06-17", "2026-06-24", "2026-07-01", "2026-07-08", "2026-07-15", "2026-07-22", "2026-07-29", "2026-08-05", "2026-08-12", "2026-08-19", "2026-08-26", "2026-09-02", "2026-09-09", "2026-09-16", "2026-09-23", "2026-09-30", "2026-10-07", "2026-10-14", "2026-10-21", "2026-10-28", "2026-10-30", "2026-11-18", "2026-11-30", "2026-12-04", "2026-12-17", "2026-12-18"];
const DATA_CENTER: number[] = [100.0, 97.1, 98.2, 97.4, 97.4, 101.6, 103.8, 104.5, 107.4, 114.0, 114.0, 112.5, 108.3, 112.7, 111.9, 104.1, 103.8, 106.7, 104.5, 108.5, 110.3, 106.7, 110.0, 113.3, 119.2, 119.5, 121.9, 131.2, 134.2, 133.7, 132.9, 136.8, 138.4, 140.8, 142.2, 145.0, 150.2, 148.0, 150.6, 155.0, 151.8, 145.2, 146.2, 143.0, 139.8, 144.1, 137.3, 133.1, 139.8, 140.5, 145.8, 146.0, 143.7, 147.8, 155.3, 157.8, 162.5, 154.6, 157.8, 151.4, 147.8, 150.2, 155.4, 160.2, 160.9, 180.1, 184.8, 188.3, 190.8, 194.0, 193.6, 186.1, 176.8, 187.7, 189.4, 209.8, 222.3, 220.2, 222.5, 222.7, 223.4, 228.8, 227.6, 233.5, 235.9, 238.3, 228.2, 237.4, 220.5, 233.5, 248.6, 255.5, 242.6, 262.4, 277.4, 303.7, 311.7, 313.9, 322.0, 317.6, 318.5, 340.7, 351.9, 355.3, 373.1, 375.0, 360.4, 336.5, 344.9, 342.5, 361.6, 365.7, 401.9, 339.4, 359.1, 359.3, 365.8, 342.6, 333.4, 316.2, 325.3, 314.8, 305.1, 295.2, 290.7, 298.4, 318.4, 350.3, 373.5, 377.1, 380.3, 416.7, 425.1, 430.9, 435.9, 453.5, 450.7, 467.5, 483.6, 498.6, 520.3, 512.3, 498.0, 515.1, 502.3, 536.2, 553.5, 581.6, 593.4, 612.2, 617.1, 584.8, 649.7, 629.8, 598.4, 545.7, 570.9, 572.7, 590.0, 530.5, 562.3, 548.9, 581.3, 617.4, 643.9, 668.8, 628.7, 718.2, 699.2, 719.5, 695.4, 696.4, 690.9, 715.9, 695.3, 724.6, 759.5, 798.0, 778.7, 926.1, 910.1, 846.7, 888.5, 913.4, 829.1, 882.9, 883.0, 838.9, 792.0, 789.9, 803.7, 694.0, 806.7, 813.2, 783.9, 756.1, 716.3, 745.9, 719.0, 742.9, 719.3, 736.9, 663.8, 615.7, 613.8, 582.4, 545.9, 567.8, 557.7, 564.7, 573.9];
const SPY: number[] = [100.0, 96.4, 98.0, 95.2, 92.8, 94.6, 97.5, 96.5, 98.7, 101.2, 101.2, 102.0, 98.2, 97.3, 98.3, 95.9, 97.0, 99.3, 100.8, 100.9, 102.4, 100.0, 100.9, 102.1, 102.7, 101.7, 103.4, 105.5, 108.1, 108.0, 108.3, 110.0, 110.7, 113.0, 113.1, 111.8, 110.7, 109.2, 110.0, 112.0, 110.8, 110.9, 109.3, 106.2, 105.8, 108.7, 107.2, 104.0, 105.3, 108.9, 112.0, 113.4, 113.3, 113.3, 117.2, 117.1, 119.2, 117.3, 119.2, 118.1, 121.4, 120.8, 124.6, 124.7, 124.4, 126.6, 127.5, 129.1, 130.6, 131.3, 130.3, 129.0, 125.6, 126.8, 125.6, 129.8, 132.9, 133.0, 132.0, 134.2, 135.8, 137.6, 137.3, 138.8, 141.3, 140.2, 136.3, 138.7, 130.6, 136.9, 141.1, 140.6, 138.7, 139.6, 141.3, 143.9, 143.6, 145.7, 147.0, 146.0, 146.5, 149.3, 150.8, 149.1, 151.2, 153.4, 153.4, 148.0, 152.4, 148.5, 149.4, 150.2, 153.7, 152.5, 153.1, 152.9, 155.3, 150.6, 147.7, 141.6, 143.7, 144.5, 143.5, 139.4, 133.6, 136.1, 140.9, 142.6, 149.3, 148.1, 149.4, 151.4, 152.8, 151.8, 154.7, 158.1, 159.1, 159.1, 161.7, 161.7, 161.3, 164.4, 162.6, 164.8, 164.1, 166.2, 168.0, 169.0, 170.9, 172.0, 170.0, 170.7, 175.7, 173.2, 174.7, 169.4, 173.7, 174.8, 175.7, 171.6, 177.0, 174.8, 176.8, 177.0, 175.7, 178.3, 175.9, 177.4, 175.9, 177.7, 175.6, 173.4, 169.6, 168.8, 168.4, 173.8, 179.9, 182.8, 182.9, 188.6, 190.8, 190.5, 192.9, 193.9, 186.5, 190.5, 189.0, 192.2, 192.1, 194.5, 192.6, 188.0, 198.4, 199.1, 198.2, 197.4, 197.2, 196.5, 193.8, 197.9, 196.5, 200.3, 198.3, 199.2, 199.0, 194.8, 188.2, 188.9, 187.6, 184.7, 187.5];
const URBAN: number[] = [100.0, 94.5, 94.9, 88.8, 84.0, 89.8, 95.7, 97.9, 100.2, 107.6, 109.4, 112.4, 106.4, 105.3, 106.2, 99.7, 102.4, 105.8, 106.1, 106.4, 109.3, 106.2, 110.7, 112.9, 110.8, 108.8, 109.5, 115.3, 119.1, 116.3, 120.6, 122.4, 131.4, 135.4, 133.4, 132.0, 127.6, 122.0, 121.4, 123.8, 125.6, 121.7, 118.4, 115.0, 115.8, 118.1, 115.3, 112.0, 112.5, 116.9, 124.9, 125.1, 128.3, 132.3, 138.6, 138.0, 142.1, 135.5, 140.9, 137.6, 139.3, 139.7, 144.0, 151.2, 146.5, 155.8, 163.6, 167.9, 174.0, 173.1, 170.1, 165.7, 157.8, 161.2, 159.3, 166.0, 175.4, 174.5, 179.1, 187.9, 190.0, 188.0, 182.9, 182.1, 176.6, 180.6, 176.7, 181.9, 168.5, 180.7, 189.9, 193.1, 187.3, 190.4, 200.1, 208.8, 206.3, 213.4, 219.9, 220.0, 222.3, 233.5, 237.3, 236.2, 251.4, 256.7, 250.1, 238.4, 244.6, 235.4, 242.2, 244.8, 246.4, 259.2, 262.9, 263.9, 268.4, 246.7, 237.4, 224.1, 226.7, 233.1, 226.9, 220.2, 208.1, 214.4, 229.0, 238.8, 253.1, 246.4, 249.3, 254.4, 248.5, 239.5, 238.2, 248.8, 250.1, 244.4, 252.9, 246.3, 243.1, 240.3, 235.4, 237.0, 231.9, 230.3, 231.3, 236.4, 232.9, 232.0, 228.5, 227.4, 219.1, 209.3, 203.3, 199.6, 207.6, 212.1, 223.2, 219.0, 222.8, 215.8, 227.6, 223.0, 213.4, 208.1, 199.9, 188.5, 193.3, 194.9, 196.4, 196.5, 196.3, 189.5, 187.6, 191.8, 205.1, 212.2, 202.0, 203.8, 196.9, 203.9, 213.4, 204.3, 208.7, 213.2, 217.5, 221.5, 216.0, 218.0, 206.6, 213.7, 214.7, 211.2, 220.4, 218.2, 215.1, 203.2, 203.6, 201.9, 207.1, 209.8, 213.5, 217.2, 217.0, 220.5, 228.2, 225.1, 225.8, 212.3, 214.5];
const YUPPIE: number[] = [100.0, 94.5, 95.0, 90.6, 87.9, 90.9, 95.3, 95.3, 98.5, 102.6, 105.1, 107.0, 102.7, 99.9, 100.4, 97.0, 99.5, 102.2, 102.1, 101.7, 104.3, 101.5, 103.2, 105.1, 104.1, 103.0, 103.2, 108.0, 111.2, 110.3, 113.5, 114.1, 115.7, 118.8, 116.9, 116.0, 112.7, 110.6, 111.2, 112.8, 113.1, 110.2, 107.8, 104.8, 104.2, 106.7, 104.7, 102.0, 101.8, 108.2, 112.6, 113.4, 115.9, 118.4, 123.0, 123.7, 126.9, 121.4, 125.8, 127.8, 130.6, 131.0, 136.9, 140.6, 137.3, 141.8, 143.9, 147.0, 150.6, 148.6, 146.2, 142.1, 139.9, 141.4, 141.3, 143.8, 147.0, 143.7, 145.4, 151.6, 153.4, 153.8, 151.5, 152.4, 151.5, 155.0, 151.7, 155.6, 148.9, 157.6, 163.0, 164.8, 160.6, 161.8, 167.0, 172.7, 170.6, 174.6, 176.1, 174.8, 176.1, 179.4, 179.5, 176.9, 183.8, 187.7, 185.4, 178.8, 184.5, 180.6, 185.0, 188.9, 191.8, 199.0, 198.1, 199.9, 200.0, 189.6, 185.0, 172.9, 175.8, 178.6, 175.7, 170.4, 163.8, 169.3, 176.7, 179.9, 192.6, 187.1, 189.7, 193.2, 188.3, 183.0, 187.2, 195.5, 196.7, 192.0, 195.0, 190.5, 191.8, 191.9, 189.0, 193.1, 192.5, 188.9, 190.2, 192.8, 189.3, 189.4, 188.5, 191.9, 191.6, 185.6, 185.7, 182.6, 188.8, 194.0, 196.8, 196.1, 201.8, 198.7, 204.5, 201.4, 196.0, 191.0, 188.2, 187.7, 191.2, 194.9, 193.8, 187.4, 187.9, 184.2, 183.6, 190.0, 199.0, 203.6, 194.7, 198.5, 187.0, 191.8, 198.1, 193.3, 194.0, 199.1, 198.6, 201.4, 197.4, 200.8, 193.6, 198.5, 198.2, 199.3, 203.5, 202.2, 199.0, 187.6, 188.5, 182.0, 181.6, 185.1, 192.3, 197.2, 197.7, 202.8, 207.0, 209.5, 206.7, 200.3, 201.1];

const MONTHS: string[] = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function OverlayChart({
  colors,
  grid,
  axis,
  spyColor,
}: {
  spyColor: string;
  colors: string[];
  grid: string;
  axis: string;
}) {
  const width = 480;
  const height = 270;
  const left = 36;
  const right = 64;
  const top = 12;
  const bottom = 30;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const yMin = 0;
  const yMax = 1000;
  const n = DATES.length;
  const t0 = Date.parse(DATES[0]);
  // x positions follow calendar dates, so the unevenly spaced last few points stay in proportion.
  const t1 = Date.parse(DATES[n - 1]);
  const xAt = (i: number) => left + ((Date.parse(DATES[i]) - t0) / (t1 - t0)) * plotW;
  const yAt = (v: number) => top + plotH - ((v - yMin) / (yMax - yMin)) * plotH;
  const yTicks = [0, 250, 500, 750, 1000];
  const xTicks = DATES.map((d, i) => ({ d, i })).filter(({ d, i }) => {
    const isFirst = i === 0 || DATES[i - 1].slice(0, 4) !== d.slice(0, 4);
    return isFirst && ["2024", "2025", "2026"].includes(d.slice(0, 4));
  });
  const series = [
    { name: "AI Data Center Buildout", vals: DATA_CENTER, color: colors[0] },
    { name: "Urban Educated", vals: URBAN, color: colors[1] },
    { name: "Modern Yuppie", vals: YUPPIE, color: colors[2] },
    { name: "SPY", vals: SPY, color: spyColor },
  ];
  const ends = series
    .map((s) => ({ ...s, y: yAt(s.vals[n - 1]), v: s.vals[n - 1] - 100 }))
    .sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) {
    if (ends[i].y - ends[i - 1].y < 14) ends[i].y = ends[i - 1].y + 14;
  }
  const fmt = (v: number) => `${v >= 0 ? "+" : "\u2212"}${Math.abs(v).toFixed(0)}%`;

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      width="100%"
      role="img"
      aria-label="Indexed performance of the AI Data Center Buildout, Urban Educated and Modern Yuppie themes and SPY since the ChatGPT launch, November 2022 to December 2026"
    >
      {yTicks.map((t) => (
        <g key={t}>
          <line
            x1={left}
            x2={width - right}
            y1={yAt(t)}
            y2={yAt(t)}
            stroke={grid}
            strokeWidth={1}
          />
          <text x={left - 6} y={yAt(t) + 4} textAnchor="end" fill={axis} fontSize={11}>
            {t}
          </text>
        </g>
      ))}
      {xTicks.map(({ d, i }) => (
        <text key={d} x={xAt(i)} y={height - 10} textAnchor="middle" fill={axis} fontSize={11}>
          {MONTHS[Number(d.slice(5, 7)) - 1]} {d.slice(2, 4)}
        </text>
      ))}
      <text x={left} y={height - 10} textAnchor="start" fill={axis} fontSize={11}>
        Nov 22
      </text>
      {series.map((s) => (
        <polyline
          key={s.name}
          fill="none"
          stroke={s.color}
          strokeWidth={2.25}
          strokeLinejoin="round"
          strokeLinecap="round"
          strokeDasharray={s.name === "SPY" ? "1 5" : undefined}
          points={s.vals.map((v, i) => `${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`).join(" ")}
        />
      ))}
      {series.map((s) => (
        <circle key={s.name} cx={xAt(n - 1)} cy={yAt(s.vals[n - 1])} r={3.5} fill={s.color} />
      ))}
      {ends.map((e) => (
        <text key={e.name} x={width - right + 8} y={e.y + 4} fill={e.color} fontSize={12} fontWeight={600}>
          {fmt(e.v)}
        </text>
      ))}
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

export default function ThemeOverlayDataCenterVsUrbanEducated() {
  const theme = useHostTheme();
  const colors = [theme.chart.sequence[0], theme.chart.sequence[1], theme.chart.sequence[2]];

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
        <H1>White-collar economy has outpaced the market despite AI buildout</H1>
        <Text tone="secondary">
          Performance indexed to 100 on the ChatGPT launch (Nov 30, 2022).
        </Text>
      </Stack>

      <Row gap={14} justify="center">
        <Swatch color={colors[0]} name="AI Data Center Buildout" />
        <Swatch color={colors[1]} name="Urban Educated" />
        <Swatch color={colors[2]} name="Modern Yuppie" />
        <Swatch color={theme.text.tertiary} name="SPY" />
      </Row>

      <OverlayChart
        colors={colors}
        grid={theme.stroke.tertiary}
        axis={theme.text.tertiary}
        spyColor={theme.text.tertiary}
      />

      <Text tone="tertiary" size="small">
        Source: stockthemes.ai theme indexes; SPY adjusted close. Nov 30, 2022 to Dec 18, 2026. Theme lines after Oct 30 connect published period returns.
      </Text>
    </Stack>
  );
}
