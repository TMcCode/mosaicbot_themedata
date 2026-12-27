import {
  H1,
  Row,
  Stack,
  Text,
  useHostTheme,
} from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAEwAAAAyCAYAAAD2vz2aAAAMYElEQVR42t2be4xc1X3Hv79zzr0zd3b2YfOwsTF2Ai22cQDFAWpHxQJjNQQ3pU1nRAORiaoSlDakatSHqiqzqz7SlqhSCJWx1YKrgkP3tqiiFCiPBgf8gNogKDENYMcGe02g9nqfc/fec863f9xZ26Fg7+zO7gp+0v6zM7Pn3M/83r/fCmZBWKloiWMHAK9Wlodn9S1abZ1bbZRaTI8OEYw5oE+DLwHYdt7OJ999/+dmS2TGYaGmBD3+tdWr2+eg/bcEvJWUZZHWRgHwIAQCATDqHRz5UwH+Nct49wW7n3yV+csQgB97YOMacvAX1l5X1uauSJlliXdIvAdIx8aFTpAQ0aEI2rTBsLUjXvjt+Tue+PMcPGQ2oMnMaVZFC2J38Mprv1oywUYtSurOWQiVQNSHfw4E4bSI6TAGA6ndOn/o7a9g714LgDMNTc2cGcbuwFXrbukICvd4gHVnnQjM6WA1vlERgXEgj9ss6wrNlw61L7hXAB9XKoozbCXTDoy13GcdWbVuRUmpezJ6WnqIiG7SFARA0G+zbG5YuPnwquu+UY1jF1cq6mOnYQDgiO9EWrel3vszadUZRI8464XqTw9cue4T1Tj2rNXUxwIYKxUtPT2+b9W6qwtK/9KQs141qVkfdOfM03ca0x4ofA0AsXevfCyAxSfIyc0lpUHCtyhUqbr3BFA5vHJ9SeLYzZQvmzZgBKQax45r1hiAaxLvAEC3hhdUSi9aZDGM/XT+25p81DVMAKBvOFgAyOKMrdUBgq6kNUS4AgD2rHxEfzSBkVIhdXdvrwEpLjTzKAjZ4nRJID5QCk7U/EqlV58CUmpraCoV6jxNa62YVoJCHCuIuBhwyH8QXX41sqgwLTmygkKnfbcex1XX20hgBUJsgx1/T6VCHcfwgLBlZjNl6e3VqFYdACx9/smzJOpYa6y7argQLrn0zbcWfu+vN10ZeIpvITYP+A5x6tm2zz/9wILfe3NuOnSRFQOIDJDYZ8TsVBh4+nsPnD14Epy42dewBqyLn3tigZQ7f1eDX5agMF/aQkQkDi9eiMFyG87tH4A3umWFjIKounfY33n12k6DtRrtUMgLTBHAOcC5jre/dkv69/Sjd23cKv21GlVPj/jZ82ENWEt37/hV3TV3V9De/vvQZr6v1302OGhlcNAd18r/eMn5CDMLL6plHkzRYVR34aBe6G1ibWrrLrOJS7PEJWliM5t4UWZRGATdWrXtuu3mobU9PeJz3zYbwBqwlu3efocuRQ8JZJEdGLDMMkJECWAUqdMwVM9dtqylHsxDIWSCn0SX4XgwTwWwBlAaEA2IFogREeVcwmQssaLMzwe68B+33TS8IY7FTQWamqSDV7lmPbtBt5e/yzT1TFMvIgYiJ9g4JSjVEzyzcgXeOP88RGkKL9IC/SIyCfBfHTeAIpAPsXMRJSJirEscPVUQFO69/UvJ+qlAaxpYjVSAcPmru5ZLWPhbppmH94B8kL0JAudwrKOMLb98LYx14BSBeRiU/CBeaV+LN0orUfBj8Gd8DNHeOwqUEsHf/fZNIwviGL5Wo5oBDesGBGTKvzRR1ObTlB8Ma1zLFMr1BI99diX+ee1qzBkahtX69HFbPjicemgU/RCOhBfisbNvg26i0hJRyrrUFsLCPKt1bbJpRlNfd6W3V8fVqrvkxReuoMYukLl5nukQEk4pKBA9mx7E9dt3Y6DcBopAeX/yJgSYESCB3BOdSPEoCpEbwtFgIf5xwZ/hSHghCkwmoF3vSxZFw9MlQqzYuDXaXwNVDyYeOZvTsMp4Le2qulxWJCd0EEWgvYcXhW/ddhO2rL8WYZqhrZ6AEHitclAeCBYVUVxahpkbgmMe8ESADCU7gH2lT+PehXeir3DRJGDleua988WwGAH8tdzHNPdHpMn3EqRa+tLzO0xUvMoniWumoBYSXikkYYjPvrwXt/7bf+LSNw8gHE2RLulA5xfmIbygCIiA1mP0pUEMPn4Ug5yDF+Z8Abs6b0QmIQKOgZMO8LRhUNRplj688YHCjSRFZOLmKc1oM0T4yd1PdhZU+35l9Fxay1Oj4sSg5eBGSkUU0xSXvvYTXP/fr+CWT70HfV4RqLsTWikli317FuCu7V/HcDQHBZdC4KYACyDpjS4q5+o/duXoU5s3S5bXnBODNvGTu7sFAApS6hKgRE4uZacAXgnaRusw3uOpS1fgwBcvgZ4DuJGTFi6ewLBg8fJjOGf+EHSaQcnUYOVGCSEcCDnb9KMw/VGyWGxJQehFgQQ6fYIrhvsAy5+9jQCEhpERXND1FjIXtL79dM505mHd3QSAMFUDJBOZSj7lAYYKKAi4fwxDfQTDDxuYKQyPtUFaVCqQoEBDRB095z2k0wesceOXL798EJB9YkyjsdpcGxYAGCmYA6MobzmMro0H8OzTEURpKCGsF3gKMq8g4RiOHp+H1396EQomnUgGM5HHoNYA6V/viSVlE/6rWZNkhdQQ8SLYLoUQlCYqf+an0Qiix99Dxz1vwbw8hLbAYtehudj87GKIcTBRBlWwCEopBkYibNlxE4aSMrRyLWl0EMw7Gkq2A0D3muba5s21d+LGWMMx9iOjd4hATfgpGtl7W/wOijuOgZEGIwV4oGgcNj+/CK++U8Y1Fx1DV2TxVn8Rj7x2LlQyF/Mih4zSAtdJKmiVpEkKyEMAgG3NDWaav0OtptDdzaUv7nrCtJevc8PD7oxDWRIsKJQefhfRU/8Llht9sVNgKwGGUw0SCDSRWg1jEswrno9PlK6BY4apIiNoi2HR1JPk/k3fj748mf5Y806huxsQIUzwh0ySVIIAOF2O4QkWNcJXhhA9cwxsM4D//97PEyiHFu0Fi4Lx6IxSlIxGf3oIx9ODMFLAVKZ0pPdaGZ2mYwNKUJtsv19Nwmt69Pbq/7nsMy8yS76po0hDKY8PK5O0QOoOpaeOgoqnjROeucMnAddw/gLBoWQ3EnccWsJJQSO9F1HQSov3/vaNW6P9tRpkMt3XyYWdatWht1fvXfmLd2fHj39LRZGWwCgC9me0zQMsaIQ/GoY+VAfCZlvUhBKN1I9g/+g2jLmhhqZxggGaJL01pqCMDlU6Vv/GPd8vPVipUE+2VS1T9qEi/uI9O79iwvBOVSqe5YdHQOccRSiEMBBpv/+wCl8cBEs6t71JXNMzQ0G3Y1F0FTrNQnh4kK6hPUIyfxbJFZT51o/RYWCQWXs4c+6OzVuLD011GNKawCPil+185udYjP5IwKpuayuLUqC3wGiG9jtfh+rPADOVbS4BYSFQmBteiHPCi1FUnQhMAAhwokskgFJ5hyizaT+A+0czd+eWfyq93YrJUcvHbMv2bF8MLdeLmM9QeKE5kszv2HhwKWwrTssbJo4ZtBR8Z7hQdekLds4Jlxx2fuyTeSNT+hX0G6R/wUn46OYH5AjQujFb62YTebqRB4VTZPWN/7BKnGw/2SJsBTYB4TMdloLR0Xf+ePdjX//25z73aKG9/Xr7fiiVCnVvDC8tGuS2blWgp8dDxKNWU2t+8AOzctOmAACMdZYtXqtkg7tGgMjMKQKUev15Nw6rUqGuraEhKHEsrlWwWgvsFHDbrrnG7unrcwBkTMt7AmYtq55Pxj/lfAZL/y4gHB5eII2VV4ljcT3bxLYS1PQBOwGumwA4FLb1gXIoLwZad38R0c6NQVF+BADr1/e58fYkplGmcd1JWKn06r1xNaXwh1oXyMaCSgvEi9KEc32mVNidK3bPjGxTz8xuKPmgd2k++mmNOVLrokDkX7bF1eHGutNHH1gcVx1JWffIhqecS39ogqIi6aaKS5QRm43UxfFuAFi+vDJju/rTrmHVajWf+6ngm95lqVJa8rRysrzEmiBSoP+L5x7b8DpqtSlv5MxOHnYaqVR6dRxX3er1990ehG0bbTbmSC8izZgoCYg1YTlIx4YeDof2f/Hccy9hHFf8dDv6GQeWQ6voOI7d6hvu+wMdRH9FenifWQE0Tp9zkIATQJugLDYb/XdK8hs7Hv7N4fHgghmUmf1vtkqvRlx1q27Y8utah3+jg+IibxN4b3HSt43DywehopTSughrEw/hd5LDo3+yZ89Xm5olfnSBnQLtis/fNz/Uwe8AvEVELVYmBLzH+PKwKAP6DN6mQxD1KOm/u+ORDTvHHdlswJodYKf4NABY8yv3dWVOr1UKq0guIVWHwKcQeZvAK8j8Ezsev3VfXq5S9fTIRJth0yL/B1S3GLbGiUHXAAAAAElFTkSuQmCC";

// Stanford Digital Economy Lab / ADP Research, Canaries Dashboard (Dec 2026 release).
// Ages 22-25, employment vs. a year earlier (%). "Most" = most AI-exposed fifth of
// occupations; "least" = least exposed fifth. YoY computed from the dashboard's
// published index levels (By Age and Exposure Quintile); Nov 26 matches the published -4.2 / -1.3.
const DATA = [
  { month: "Dec 22", most: 9.1, least: 12.9 },
  { month: "Jan 23", most: 7.6, least: 13.6 },
  { month: "Feb 23", most: 6.7, least: 13.7 },
  { month: "Mar 23", most: 7.0, least: 13.4 },
  { month: "Apr 23", most: 5.2, least: 10.9 },
  { month: "May 23", most: 4.9, least: 11.1 },
  { month: "Jun 23", most: 4.0, least: 10.6 },
  { month: "Jul 23", most: 1.5, least: 7.6 },
  { month: "Aug 23", most: 0.5, least: 7.8 },
  { month: "Sep 23", most: 0.4, least: 7.2 },
  { month: "Oct 23", most: -0.8, least: 6.9 },
  { month: "Nov 23", most: -0.9, least: 7.6 },
  { month: "Dec 23", most: -2.3, least: 6.2 },
  { month: "Jan 24", most: -1.9, least: 6.4 },
  { month: "Feb 24", most: -1.8, least: 4.6 },
  { month: "Mar 24", most: -2.3, least: 5.3 },
  { month: "Apr 24", most: -2.7, least: 3.7 },
  { month: "May 24", most: -2.0, least: 5.2 },
  { month: "Jun 24", most: -3.3, least: 2.8 },
  { month: "Jul 24", most: -3.8, least: 2.8 },
  { month: "Aug 24", most: -2.4, least: 4.9 },
  { month: "Sep 24", most: -4.1, least: 1.5 },
  { month: "Oct 24", most: -3.7, least: 2.1 },
  { month: "Nov 24", most: -3.3, least: 3.8 },
  { month: "Dec 24", most: -3.1, least: 3.2 },
  { month: "Jan 25", most: -3.4, least: 2.7 },
  { month: "Feb 25", most: -3.9, least: 2.7 },
  { month: "Mar 25", most: -4.2, least: 0.6 },
  { month: "Apr 25", most: -4.4, least: 1.1 },
  { month: "May 25", most: -4.4, least: 0.5 },
  { month: "Jun 25", most: -4.7, least: 0.3 },
  { month: "Jul 25", most: -4.2, least: 0.6 },
  { month: "Aug 25", most: -4.5, least: 0.6 },
  { month: "Sep 25", most: -4.4, least: 0.3 },
  { month: "Oct 25", most: -3.6, least: 1.1 },
  { month: "Nov 25", most: -4.2, least: -1.5 },
  { month: "Dec 25", most: -3.8, least: -1.0 },
  { month: "Jan 26", most: -3.3, least: 0.0 },
  { month: "Feb 26", most: -3.4, least: -0.5 },
  { month: "Mar 26", most: -3.7, least: 0.2 },
  { month: "Apr 26", most: -3.3, least: 0.5 },
  { month: "May 26", most: -3.9, least: -0.3 },
  { month: "Jun 26", most: -3.4, least: 0.3 },
  { month: "Jul 26", most: -2.7, least: 2.2 },
  { month: "Aug 26", most: -3.8, least: -0.6 },
  { month: "Sep 26", most: -3.4, least: 0.7 },
  { month: "Oct 26", most: -4.0, least: -0.9 },
  { month: "Nov 26", most: -4.2, least: -1.3 },
];

const SERIES = [
  { key: "most", name: "Most exposed" },

  { key: "least", name: "Least exposed" },
] as const;

function LineChart({
  colors,
  grid,
  zero,
  axis,
}: {
  colors: string[];
  grid: string;
  zero: string;
  axis: string;
}) {
  const width = 480;
  const height = 270;
  const left = 36;
  const right = 100;
  const top = 12;
  const bottom = 30;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const yMin = -6;
  const yMax = 15;
  const n = DATA.length;
  const xAt = (i: number) => left + (i / (n - 1)) * plotW;
  const yAt = (v: number) => top + plotH - ((v - yMin) / (yMax - yMin)) * plotH;
  const yTicks = [-5, 0, 5, 10, 15];
  const xTicks = DATA.map((d, i) => ({ d, i })).filter(({ d }) =>
    d.month.startsWith("Dec"),
  );

  const last = DATA[n - 1];
  const ends = SERIES.map((s, si) => ({
    name: s.name,
    value: last[s.key],
    color: colors[si],
    y: yAt(last[s.key]),
  })).sort((a, b) => a.y - b.y);
  const gap = 28;
  for (let i = 1; i < ends.length; i++) {
    if (ends[i].y - ends[i - 1].y < gap) ends[i].y = ends[i - 1].y + gap;
  }
  const fmt = (v: number) => `${v > 0 ? "+" : "\u2212"}${Math.abs(v).toFixed(1)}%`;

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      width="100%"
      role="img"
      aria-label="Year-over-year employment change for ages 22 to 25 in the most and least AI-exposed occupations, December 2022 to November 2026"
    >
      {yTicks.map((t) => (
        <g key={t}>
          <line
            x1={left}
            x2={width - right}
            y1={yAt(t)}
            y2={yAt(t)}
            stroke={t === 0 ? zero : grid}
            strokeWidth={t === 0 ? 1.5 : 1}
          />
          <text x={left - 6} y={yAt(t) + 4} textAnchor="end" fill={axis} fontSize={11}>
            {t}%
          </text>
        </g>
      ))}
      {xTicks.map(({ d, i }) => (
        <text
          key={d.month}
          x={xAt(i)}
          y={height - 10}
          textAnchor={i === 0 ? "start" : "middle"}
          fill={axis}
          fontSize={11}
        >
          {d.month}
        </text>
      ))}
      <text x={xAt(n - 1)} y={height - 10} textAnchor="end" fill={axis} fontSize={11}>
        Nov 26
      </text>
      {SERIES.map((s, si) => (
        <polyline
          key={s.key}
          fill="none"
          stroke={colors[si]}
          strokeWidth={2.5}
          strokeLinejoin="round"
          strokeLinecap="round"
          points={DATA.map((d, i) => `${xAt(i)},${yAt(d[s.key])}`).join(" ")}
        />
      ))}
      {SERIES.map((s, si) => (
        <circle key={s.key} cx={xAt(n - 1)} cy={yAt(last[s.key])} r={4} fill={colors[si]} />
      ))}
      {ends.map((e) => (
        <g key={e.name}>
          <text x={width - right + 10} y={e.y - 2} fill={e.color} fontSize={12} fontWeight={600}>
            {e.name}
          </text>
          <text x={width - right + 10} y={e.y + 12} fill={e.color} fontSize={12}>
            {fmt(e.value)}
          </text>
        </g>
      ))}
    </svg>
  );
}

export default function AiExposedEntryLevelEmployment() {
  const theme = useHostTheme();
  const colors = [theme.chart.sequence[0], theme.chart.sequence[2]];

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
        <H1>Entry-level employment in AI-exposed jobs keeps shrinking</H1>
        <Text tone="secondary">
          Employment change from a year earlier, ages 22 to 25.
        </Text>
      </Stack>

      <LineChart
        colors={colors}
        grid={theme.stroke.tertiary}
        zero={theme.stroke.secondary}
        axis={theme.text.tertiary}
      />

      <Text tone="tertiary" size="small">
        Source: Stanford Digital Economy Lab and ADP Research, Canaries
        Dashboard, Dec 2026. Sample of ADP firms; exposure groups are the top and
        bottom fifth of occupations.
      </Text>
    </Stack>
  );
}
