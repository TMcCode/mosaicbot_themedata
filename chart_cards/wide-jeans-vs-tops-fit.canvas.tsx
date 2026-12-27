import { H1, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAEwAAAAyCAYAAAD2vz2aAAAMYElEQVR42t2be4xc1X3Hv79zzr0zd3b2YfOwsTF2Ai22cQDFAWpHxQJjNQQ3pU1nRAORiaoSlDakatSHqiqzqz7SlqhSCJWx1YKrgkP3tqiiFCiPBgf8gNogKDENYMcGe02g9nqfc/fec863f9xZ26Fg7+zO7gp+0v6zM7Pn3M/83r/fCmZBWKloiWMHAK9Wlodn9S1abZ1bbZRaTI8OEYw5oE+DLwHYdt7OJ999/+dmS2TGYaGmBD3+tdWr2+eg/bcEvJWUZZHWRgHwIAQCATDqHRz5UwH+Nct49wW7n3yV+csQgB97YOMacvAX1l5X1uauSJlliXdIvAdIx8aFTpAQ0aEI2rTBsLUjXvjt+Tue+PMcPGQ2oMnMaVZFC2J38Mprv1oywUYtSurOWQiVQNSHfw4E4bSI6TAGA6ndOn/o7a9g714LgDMNTc2cGcbuwFXrbukICvd4gHVnnQjM6WA1vlERgXEgj9ss6wrNlw61L7hXAB9XKoozbCXTDoy13GcdWbVuRUmpezJ6WnqIiG7SFARA0G+zbG5YuPnwquu+UY1jF1cq6mOnYQDgiO9EWrel3vszadUZRI8464XqTw9cue4T1Tj2rNXUxwIYKxUtPT2+b9W6qwtK/9KQs141qVkfdOfM03ca0x4ofA0AsXevfCyAxSfIyc0lpUHCtyhUqbr3BFA5vHJ9SeLYzZQvmzZgBKQax45r1hiAaxLvAEC3hhdUSi9aZDGM/XT+25p81DVMAKBvOFgAyOKMrdUBgq6kNUS4AgD2rHxEfzSBkVIhdXdvrwEpLjTzKAjZ4nRJID5QCk7U/EqlV58CUmpraCoV6jxNa62YVoJCHCuIuBhwyH8QXX41sqgwLTmygkKnfbcex1XX20hgBUJsgx1/T6VCHcfwgLBlZjNl6e3VqFYdACx9/smzJOpYa6y7argQLrn0zbcWfu+vN10ZeIpvITYP+A5x6tm2zz/9wILfe3NuOnSRFQOIDJDYZ8TsVBh4+nsPnD14Epy42dewBqyLn3tigZQ7f1eDX5agMF/aQkQkDi9eiMFyG87tH4A3umWFjIKounfY33n12k6DtRrtUMgLTBHAOcC5jre/dkv69/Sjd23cKv21GlVPj/jZ82ENWEt37/hV3TV3V9De/vvQZr6v1302OGhlcNAd18r/eMn5CDMLL6plHkzRYVR34aBe6G1ibWrrLrOJS7PEJWliM5t4UWZRGATdWrXtuu3mobU9PeJz3zYbwBqwlu3efocuRQ8JZJEdGLDMMkJECWAUqdMwVM9dtqylHsxDIWSCn0SX4XgwTwWwBlAaEA2IFogREeVcwmQssaLMzwe68B+33TS8IY7FTQWamqSDV7lmPbtBt5e/yzT1TFMvIgYiJ9g4JSjVEzyzcgXeOP88RGkKL9IC/SIyCfBfHTeAIpAPsXMRJSJirEscPVUQFO69/UvJ+qlAaxpYjVSAcPmru5ZLWPhbppmH94B8kL0JAudwrKOMLb98LYx14BSBeRiU/CBeaV+LN0orUfBj8Gd8DNHeOwqUEsHf/fZNIwviGL5Wo5oBDesGBGTKvzRR1ObTlB8Ma1zLFMr1BI99diX+ee1qzBkahtX69HFbPjicemgU/RCOhBfisbNvg26i0hJRyrrUFsLCPKt1bbJpRlNfd6W3V8fVqrvkxReuoMYukLl5nukQEk4pKBA9mx7E9dt3Y6DcBopAeX/yJgSYESCB3BOdSPEoCpEbwtFgIf5xwZ/hSHghCkwmoF3vSxZFw9MlQqzYuDXaXwNVDyYeOZvTsMp4Le2qulxWJCd0EEWgvYcXhW/ddhO2rL8WYZqhrZ6AEHitclAeCBYVUVxahpkbgmMe8ESADCU7gH2lT+PehXeir3DRJGDleua988WwGAH8tdzHNPdHpMn3EqRa+tLzO0xUvMoniWumoBYSXikkYYjPvrwXt/7bf+LSNw8gHE2RLulA5xfmIbygCIiA1mP0pUEMPn4Ug5yDF+Z8Abs6b0QmIQKOgZMO8LRhUNRplj688YHCjSRFZOLmKc1oM0T4yd1PdhZU+35l9Fxay1Oj4sSg5eBGSkUU0xSXvvYTXP/fr+CWT70HfV4RqLsTWikli317FuCu7V/HcDQHBZdC4KYACyDpjS4q5+o/duXoU5s3S5bXnBODNvGTu7sFAApS6hKgRE4uZacAXgnaRusw3uOpS1fgwBcvgZ4DuJGTFi6ewLBg8fJjOGf+EHSaQcnUYOVGCSEcCDnb9KMw/VGyWGxJQehFgQQ6fYIrhvsAy5+9jQCEhpERXND1FjIXtL79dM505mHd3QSAMFUDJBOZSj7lAYYKKAi4fwxDfQTDDxuYKQyPtUFaVCqQoEBDRB095z2k0wesceOXL798EJB9YkyjsdpcGxYAGCmYA6MobzmMro0H8OzTEURpKCGsF3gKMq8g4RiOHp+H1396EQomnUgGM5HHoNYA6V/viSVlE/6rWZNkhdQQ8SLYLoUQlCYqf+an0Qiix99Dxz1vwbw8hLbAYtehudj87GKIcTBRBlWwCEopBkYibNlxE4aSMrRyLWl0EMw7Gkq2A0D3muba5s21d+LGWMMx9iOjd4hATfgpGtl7W/wOijuOgZEGIwV4oGgcNj+/CK++U8Y1Fx1DV2TxVn8Rj7x2LlQyF/Mih4zSAtdJKmiVpEkKyEMAgG3NDWaav0OtptDdzaUv7nrCtJevc8PD7oxDWRIsKJQefhfRU/8Llht9sVNgKwGGUw0SCDSRWg1jEswrno9PlK6BY4apIiNoi2HR1JPk/k3fj748mf5Y806huxsQIUzwh0ySVIIAOF2O4QkWNcJXhhA9cwxsM4D//97PEyiHFu0Fi4Lx6IxSlIxGf3oIx9ODMFLAVKZ0pPdaGZ2mYwNKUJtsv19Nwmt69Pbq/7nsMy8yS76po0hDKY8PK5O0QOoOpaeOgoqnjROeucMnAddw/gLBoWQ3EnccWsJJQSO9F1HQSov3/vaNW6P9tRpkMt3XyYWdatWht1fvXfmLd2fHj39LRZGWwCgC9me0zQMsaIQ/GoY+VAfCZlvUhBKN1I9g/+g2jLmhhqZxggGaJL01pqCMDlU6Vv/GPd8vPVipUE+2VS1T9qEi/uI9O79iwvBOVSqe5YdHQOccRSiEMBBpv/+wCl8cBEs6t71JXNMzQ0G3Y1F0FTrNQnh4kK6hPUIyfxbJFZT51o/RYWCQWXs4c+6OzVuLD011GNKawCPil+185udYjP5IwKpuayuLUqC3wGiG9jtfh+rPADOVbS4BYSFQmBteiHPCi1FUnQhMAAhwokskgFJ5hyizaT+A+0czd+eWfyq93YrJUcvHbMv2bF8MLdeLmM9QeKE5kszv2HhwKWwrTssbJo4ZtBR8Z7hQdekLds4Jlxx2fuyTeSNT+hX0G6R/wUn46OYH5AjQujFb62YTebqRB4VTZPWN/7BKnGw/2SJsBTYB4TMdloLR0Xf+ePdjX//25z73aKG9/Xr7fiiVCnVvDC8tGuS2blWgp8dDxKNWU2t+8AOzctOmAACMdZYtXqtkg7tGgMjMKQKUev15Nw6rUqGuraEhKHEsrlWwWgvsFHDbrrnG7unrcwBkTMt7AmYtq55Pxj/lfAZL/y4gHB5eII2VV4ljcT3bxLYS1PQBOwGumwA4FLb1gXIoLwZad38R0c6NQVF+BADr1/e58fYkplGmcd1JWKn06r1xNaXwh1oXyMaCSgvEi9KEc32mVNidK3bPjGxTz8xuKPmgd2k++mmNOVLrokDkX7bF1eHGutNHH1gcVx1JWffIhqecS39ogqIi6aaKS5QRm43UxfFuAFi+vDJju/rTrmHVajWf+6ngm95lqVJa8rRysrzEmiBSoP+L5x7b8DpqtSlv5MxOHnYaqVR6dRxX3er1990ehG0bbTbmSC8izZgoCYg1YTlIx4YeDof2f/Hccy9hHFf8dDv6GQeWQ6voOI7d6hvu+wMdRH9FenifWQE0Tp9zkIATQJugLDYb/XdK8hs7Hv7N4fHgghmUmf1vtkqvRlx1q27Y8utah3+jg+IibxN4b3HSt43DywehopTSughrEw/hd5LDo3+yZ89Xm5olfnSBnQLtis/fNz/Uwe8AvEVELVYmBLzH+PKwKAP6DN6mQxD1KOm/u+ORDTvHHdlswJodYKf4NABY8yv3dWVOr1UKq0guIVWHwKcQeZvAK8j8Ezsev3VfXq5S9fTIRJth0yL/B1S3GLbGiUHXAAAAAElFTkSuQmCC";

// ASOS US women's jeans and tops pages, Internet Archive snapshots (3 to 12 per year per page, first page of ~70 listings), 2019 to Dec 2026.
// Wide/baggy: share of jeans styles naming a leg shape that are wide/baggy (barrel, balloon, loose, slouchy, wide leg and similar).
// Oversized/loose tops: share of all tops styles with oversized, relaxed, boxy, boyfriend, slouchy, loose, easy fit or baggy in the name.
// Fitted tops: share of all tops styles with fitted, slim fit, skinny fit, bodycon, form-fitting, contour, second skin or sculpting in the name.
// Styles naming both are excluded from both tops series; maternity excluded.
const YEARS = [2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026];
const SERIES: { key: string; name: string; dash?: string; values: (number | null)[] }[] = [
  { key: "wide", name: "Wide/baggy jeans", values: [0, 11, 17, 15, 22, 44, 62, 78] },
  { key: "loose", name: "Oversized/loose tops", values: [11.9, 13.4, 16.2, 17.5, 21.1, 20.9, 21.3, 11.4] },
  { key: "fit", name: "Fitted tops", dash: "5 4", values: [3.0, 1.8, 3.0, 8.9, 2.5, 3.2, 4.9, 4.5] },
];

function LineChart({
  colors,
  axis,
  grid,
  bg,
}: {
  colors: string[];
  axis: string;
  grid: string;
  bg: string;
}) {
  const width = 480;
  const height = 280;
  const left = 34;
  const right = 78;
  const top = 10;
  const bottom = 26;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const yMax = 80;
  const xAt = (i: number) => left + (i / (YEARS.length - 1)) * plotW;
  const yAt = (v: number) => top + plotH - (v / yMax) * plotH;

  // end labels with collision nudging
  const ends = SERIES.map((s, si) => {
    let li = s.values.length - 1;
    while (li > 0 && s.values[li] === null) li--;
    return { si, y: yAt(s.values[li] as number), v: s.values[li] as number };
  }).sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) {
    if (ends[i].y - ends[i - 1].y < 15) ends[i].y = ends[i - 1].y + 15;
  }

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Wide jeans, oversized tops and fitted tops as shares of ASOS listings, 2019 to 2026">
      {[0, 20, 40, 60, 80].map((t) => (
        <g key={t}>
          <line x1={left} x2={width - right} y1={yAt(t)} y2={yAt(t)} stroke={grid} strokeWidth={1} />
          <text x={left - 6} y={yAt(t) + 4} textAnchor="end" fill={axis} fontSize={11}>
            {t}%
          </text>
        </g>
      ))}
      {YEARS.map((y, i) => (
        <text key={y} x={xAt(i)} y={height - 8} textAnchor="middle" fill={axis} fontSize={11}>
          {y}
        </text>
      ))}
      {SERIES.map((s, si) => {
        const pts = s.values
          .map((v, i) => (v === null ? null : `${xAt(i)},${yAt(v)}`))
          .filter(Boolean)
          .join(" ");
        return (
          <g key={s.key}>
            <polyline points={pts} fill="none" stroke={colors[si]} strokeWidth={2.5} strokeDasharray={s.dash} strokeLinejoin="round" />
            {s.values.map((v, i) =>
              v === null ? null : <circle key={i} cx={xAt(i)} cy={yAt(v)} r={3} fill={colors[si]} stroke={bg} strokeWidth={1} />,
            )}
          </g>
        );
      })}
      {ends.map((e) => (
        <text key={e.si} x={width - right + 8} y={e.y + 4} fill={colors[e.si]} fontSize={12} fontWeight={600}>
          {Math.round(e.v)}%
        </text>
      ))}
    </svg>
  );
}

function Swatch({ color, name, dash }: { color: string; name: string; dash?: boolean }) {
  return (
    <Row gap={6} align="center">
      <span
        style={{
          width: 14,
          height: 0,
          borderTop: `3px ${dash ? "dashed" : "solid"} ${color}`,
          display: "inline-block",
        }}
      />
      <Text size="small" tone="secondary">
        {name}
      </Text>
    </Row>
  );
}

export default function WideJeansVsTops() {
  const theme = useHostTheme();
  const colors = [theme.chart.sequence[0], theme.chart.sequence[1], theme.chart.sequence[2]];

  return (
    <Stack gap={16} style={{ padding: 20, maxWidth: 520, background: theme.bg.editor }}>
      <Row gap={10} align="center">
        <img src={STOCKTHEMES_ICON} alt="stockthemes.ai" width={38} height={25} />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <Stack gap={6}>
        <H1>Oversized tops rose alongside wide jeans through 2025, and fitted tops did not gain share</H1>
        <Text tone="secondary">
          Share of ASOS jeans styles that are wide/baggy versus share of ASOS tops styles named oversized/loose or fitted.
        </Text>
      </Stack>

      <Row gap={14} justify="center">
        {SERIES.map((s, i) => (
          <Swatch key={s.key} color={colors[i]} name={s.name} dash={!!s.dash} />
        ))}
      </Row>

      <LineChart
        colors={colors}
        axis={theme.text.tertiary}
        grid={theme.stroke.tertiary}
        bg={theme.bg.editor}
      />

      <Text tone="tertiary" size="small">
        Source: stockthemes.ai analysis of asos.com/us women&apos;s jeans and tops pages (Internet Archive snapshots, 3 to 12
        per year, through Dec 2026). Classified by product name; most tops names state no fit and are in neither tops
        series. Multi-brand retailer, first page of listings only. The 2026 dip in oversized tops rests on 43 oversized/loose
        and 17 fitted styles, so it is a signal to watch, not a trend.
      </Text>
    </Stack>
  );
}
