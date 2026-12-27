import { H1, Row, Stack, Text, useHostTheme } from "cursor/canvas";

const STOCKTHEMES_ICON =
  "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAEwAAAAyCAYAAAD2vz2aAAAMYElEQVR42t2be4xc1X3Hv79zzr0zd3b2YfOwsTF2Ai22cQDFAWpHxQJjNQQ3pU1nRAORiaoSlDakatSHqiqzqz7SlqhSCJWx1YKrgkP3tqiiFCiPBgf8gNogKDENYMcGe02g9nqfc/fec863f9xZ26Fg7+zO7gp+0v6zM7Pn3M/83r/fCmZBWKloiWMHAK9Wlodn9S1abZ1bbZRaTI8OEYw5oE+DLwHYdt7OJ999/+dmS2TGYaGmBD3+tdWr2+eg/bcEvJWUZZHWRgHwIAQCATDqHRz5UwH+Nct49wW7n3yV+csQgB97YOMacvAX1l5X1uauSJlliXdIvAdIx8aFTpAQ0aEI2rTBsLUjXvjt+Tue+PMcPGQ2oMnMaVZFC2J38Mprv1oywUYtSurOWQiVQNSHfw4E4bSI6TAGA6ndOn/o7a9g714LgDMNTc2cGcbuwFXrbukICvd4gHVnnQjM6WA1vlERgXEgj9ss6wrNlw61L7hXAB9XKoozbCXTDoy13GcdWbVuRUmpezJ6WnqIiG7SFARA0G+zbG5YuPnwquu+UY1jF1cq6mOnYQDgiO9EWrel3vszadUZRI8464XqTw9cue4T1Tj2rNXUxwIYKxUtPT2+b9W6qwtK/9KQs141qVkfdOfM03ca0x4ofA0AsXevfCyAxSfIyc0lpUHCtyhUqbr3BFA5vHJ9SeLYzZQvmzZgBKQax45r1hiAaxLvAEC3hhdUSi9aZDGM/XT+25p81DVMAKBvOFgAyOKMrdUBgq6kNUS4AgD2rHxEfzSBkVIhdXdvrwEpLjTzKAjZ4nRJID5QCk7U/EqlV58CUmpraCoV6jxNa62YVoJCHCuIuBhwyH8QXX41sqgwLTmygkKnfbcex1XX20hgBUJsgx1/T6VCHcfwgLBlZjNl6e3VqFYdACx9/smzJOpYa6y7argQLrn0zbcWfu+vN10ZeIpvITYP+A5x6tm2zz/9wILfe3NuOnSRFQOIDJDYZ8TsVBh4+nsPnD14Epy42dewBqyLn3tigZQ7f1eDX5agMF/aQkQkDi9eiMFyG87tH4A3umWFjIKounfY33n12k6DtRrtUMgLTBHAOcC5jre/dkv69/Sjd23cKv21GlVPj/jZ82ENWEt37/hV3TV3V9De/vvQZr6v1302OGhlcNAd18r/eMn5CDMLL6plHkzRYVR34aBe6G1ibWrrLrOJS7PEJWliM5t4UWZRGATdWrXtuu3mobU9PeJz3zYbwBqwlu3efocuRQ8JZJEdGLDMMkJECWAUqdMwVM9dtqylHsxDIWSCn0SX4XgwTwWwBlAaEA2IFogREeVcwmQssaLMzwe68B+33TS8IY7FTQWamqSDV7lmPbtBt5e/yzT1TFMvIgYiJ9g4JSjVEzyzcgXeOP88RGkKL9IC/SIyCfBfHTeAIpAPsXMRJSJirEscPVUQFO69/UvJ+qlAaxpYjVSAcPmru5ZLWPhbppmH94B8kL0JAudwrKOMLb98LYx14BSBeRiU/CBeaV+LN0orUfBj8Gd8DNHeOwqUEsHf/fZNIwviGL5Wo5oBDesGBGTKvzRR1ObTlB8Ma1zLFMr1BI99diX+ee1qzBkahtX69HFbPjicemgU/RCOhBfisbNvg26i0hJRyrrUFsLCPKt1bbJpRlNfd6W3V8fVqrvkxReuoMYukLl5nukQEk4pKBA9mx7E9dt3Y6DcBopAeX/yJgSYESCB3BOdSPEoCpEbwtFgIf5xwZ/hSHghCkwmoF3vSxZFw9MlQqzYuDXaXwNVDyYeOZvTsMp4Le2qulxWJCd0EEWgvYcXhW/ddhO2rL8WYZqhrZ6AEHitclAeCBYVUVxahpkbgmMe8ESADCU7gH2lT+PehXeir3DRJGDleua988WwGAH8tdzHNPdHpMn3EqRa+tLzO0xUvMoniWumoBYSXikkYYjPvrwXt/7bf+LSNw8gHE2RLulA5xfmIbygCIiA1mP0pUEMPn4Ug5yDF+Z8Abs6b0QmIQKOgZMO8LRhUNRplj688YHCjSRFZOLmKc1oM0T4yd1PdhZU+35l9Fxay1Oj4sSg5eBGSkUU0xSXvvYTXP/fr+CWT70HfV4RqLsTWikli317FuCu7V/HcDQHBZdC4KYACyDpjS4q5+o/duXoU5s3S5bXnBODNvGTu7sFAApS6hKgRE4uZacAXgnaRusw3uOpS1fgwBcvgZ4DuJGTFi6ewLBg8fJjOGf+EHSaQcnUYOVGCSEcCDnb9KMw/VGyWGxJQehFgQQ6fYIrhvsAy5+9jQCEhpERXND1FjIXtL79dM505mHd3QSAMFUDJBOZSj7lAYYKKAi4fwxDfQTDDxuYKQyPtUFaVCqQoEBDRB095z2k0wesceOXL798EJB9YkyjsdpcGxYAGCmYA6MobzmMro0H8OzTEURpKCGsF3gKMq8g4RiOHp+H1396EQomnUgGM5HHoNYA6V/viSVlE/6rWZNkhdQQ8SLYLoUQlCYqf+an0Qiix99Dxz1vwbw8hLbAYtehudj87GKIcTBRBlWwCEopBkYibNlxE4aSMrRyLWl0EMw7Gkq2A0D3muba5s21d+LGWMMx9iOjd4hATfgpGtl7W/wOijuOgZEGIwV4oGgcNj+/CK++U8Y1Fx1DV2TxVn8Rj7x2LlQyF/Mih4zSAtdJKmiVpEkKyEMAgG3NDWaav0OtptDdzaUv7nrCtJevc8PD7oxDWRIsKJQefhfRU/8Llht9sVNgKwGGUw0SCDSRWg1jEswrno9PlK6BY4apIiNoi2HR1JPk/k3fj748mf5Y806huxsQIUzwh0ySVIIAOF2O4QkWNcJXhhA9cwxsM4D//97PEyiHFu0Fi4Lx6IxSlIxGf3oIx9ODMFLAVKZ0pPdaGZ2mYwNKUJtsv19Nwmt69Pbq/7nsMy8yS76po0hDKY8PK5O0QOoOpaeOgoqnjROeucMnAddw/gLBoWQ3EnccWsJJQSO9F1HQSov3/vaNW6P9tRpkMt3XyYWdatWht1fvXfmLd2fHj39LRZGWwCgC9me0zQMsaIQ/GoY+VAfCZlvUhBKN1I9g/+g2jLmhhqZxggGaJL01pqCMDlU6Vv/GPd8vPVipUE+2VS1T9qEi/uI9O79iwvBOVSqe5YdHQOccRSiEMBBpv/+wCl8cBEs6t71JXNMzQ0G3Y1F0FTrNQnh4kK6hPUIyfxbJFZT51o/RYWCQWXs4c+6OzVuLD011GNKawCPil+185udYjP5IwKpuayuLUqC3wGiG9jtfh+rPADOVbS4BYSFQmBteiHPCi1FUnQhMAAhwokskgFJ5hyizaT+A+0czd+eWfyq93YrJUcvHbMv2bF8MLdeLmM9QeKE5kszv2HhwKWwrTssbJo4ZtBR8Z7hQdekLds4Jlxx2fuyTeSNT+hX0G6R/wUn46OYH5AjQujFb62YTebqRB4VTZPWN/7BKnGw/2SJsBTYB4TMdloLR0Xf+ePdjX//25z73aKG9/Xr7fiiVCnVvDC8tGuS2blWgp8dDxKNWU2t+8AOzctOmAACMdZYtXqtkg7tGgMjMKQKUev15Nw6rUqGuraEhKHEsrlWwWgvsFHDbrrnG7unrcwBkTMt7AmYtq55Pxj/lfAZL/y4gHB5eII2VV4ljcT3bxLYS1PQBOwGumwA4FLb1gXIoLwZad38R0c6NQVF+BADr1/e58fYkplGmcd1JWKn06r1xNaXwh1oXyMaCSgvEi9KEc32mVNidK3bPjGxTz8xuKPmgd2k++mmNOVLrokDkX7bF1eHGutNHH1gcVx1JWffIhqecS39ogqIi6aaKS5QRm43UxfFuAFi+vDJju/rTrmHVajWf+6ngm95lqVJa8rRysrzEmiBSoP+L5x7b8DpqtSlv5MxOHnYaqVR6dRxX3er1990ehG0bbTbmSC8izZgoCYg1YTlIx4YeDof2f/Hccy9hHFf8dDv6GQeWQ6voOI7d6hvu+wMdRH9FenifWQE0Tp9zkIATQJugLDYb/XdK8hs7Hv7N4fHgghmUmf1vtkqvRlx1q27Y8utah3+jg+IibxN4b3HSt43DywehopTSughrEw/hd5LDo3+yZ89Xm5olfnSBnQLtis/fNz/Uwe8AvEVELVYmBLzH+PKwKAP6DN6mQxD1KOm/u+ORDTvHHdlswJodYKf4NABY8yv3dWVOr1UKq0guIVWHwKcQeZvAK8j8Ezsev3VfXq5S9fTIRJth0yL/B1S3GLbGiUHXAAAAAElFTkSuQmCC";

// Sources: PriceCharting (eBay-sold-derived chain-linked indices), PSA monthly grades, Census HS 9504.40 imports. Data through Dec 2026 (grades Nov, imports Oct).
type Panel = { title: string; unit: string; suffix: string; dec: number; pts: [string, number][] };
const PANELS: Panel[] = [{"title": "PSA 10 Pokemon card price index", "unit": "Feb 2021 = 100", "suffix": "", "dec": 0, "pts": [["2021-02", 100.0], ["2021-03", 124.53], ["2021-04", 169.92], ["2021-05", 168.87], ["2021-06", 160.16], ["2021-07", 169.31], ["2021-08", 169.22], ["2021-09", 169.17], ["2021-10", 175.16], ["2021-11", 132.9], ["2021-12", 109.11], ["2022-01", 169.95], ["2022-02", 140.37], ["2022-03", 141.56], ["2022-04", 136.64], ["2022-05", 138.94], ["2022-06", 127.37], ["2022-07", 126.09], ["2022-08", 131.95], ["2022-09", 136.45], ["2022-10", 163.7], ["2022-11", 141.91], ["2022-12", 141.43], ["2023-01", 138.89], ["2023-02", 143.45], ["2023-03", 145.76], ["2023-04", 167.17], ["2023-05", 175.64], ["2023-06", 172.46], ["2023-07", 178.96], ["2023-08", 155.59], ["2023-09", 150.67], ["2023-10", 147.0], ["2023-11", 137.2], ["2023-12", 133.23], ["2024-01", 129.14], ["2024-02", 123.25], ["2024-03", 129.57], ["2024-04", 131.37], ["2024-05", 134.54], ["2024-06", 132.36], ["2024-07", 123.78], ["2024-08", 123.48], ["2024-09", 135.63], ["2024-10", 146.58], ["2024-11", 166.39], ["2024-12", 196.36], ["2025-01", 234.35], ["2025-02", 214.14], ["2025-03", 216.08], ["2025-04", 215.7], ["2025-05", 221.26], ["2025-06", 234.64], ["2025-07", 259.22], ["2025-08", 265.24], ["2025-09", 343.33], ["2025-10", 345.85], ["2025-11", 309.18], ["2025-12", 282.7], ["2026-01", 316.62], ["2026-02", 334.76], ["2026-03", 378.05], ["2026-04", 444.17], ["2026-05", 466.71], ["2026-06", 463.26], ["2026-07", 457.8], ["2026-08", 391.47], ["2026-09", 425.8], ["2026-10", 568.82], ["2026-11", 557.92], ["2026-12", 549.66]]}, {"title": "Sealed trading card box price index", "unit": "Mar 2022 = 100", "suffix": "", "dec": 0, "pts": [["2022-03", 100.0], ["2022-04", 97.92], ["2022-05", 110.36], ["2022-06", 102.58], ["2022-07", 105.1], ["2022-08", 107.18], ["2022-09", 115.56], ["2022-10", 123.25], ["2022-11", 134.29], ["2022-12", 142.46], ["2023-01", 169.38], ["2023-02", 167.9], ["2023-03", 187.38], ["2023-04", 171.58], ["2023-05", 174.39], ["2023-06", 168.81], ["2023-07", 191.25], ["2023-08", 185.05], ["2023-09", 186.66], ["2023-10", 182.86], ["2023-11", 170.03], ["2023-12", 153.94], ["2024-01", 171.28], ["2024-02", 165.49], ["2024-03", 178.06], ["2024-04", 176.47], ["2024-05", 156.79], ["2024-06", 170.29], ["2024-07", 160.92], ["2024-08", 170.03], ["2024-09", 178.93], ["2024-10", 193.0], ["2024-11", 199.36], ["2024-12", 230.01], ["2025-01", 287.21], ["2025-02", 314.54], ["2025-03", 364.24], ["2025-04", 380.79], ["2025-05", 433.02], ["2025-06", 446.22], ["2025-07", 485.86], ["2025-08", 536.38], ["2025-09", 594.43], ["2025-10", 631.83], ["2025-11", 742.26], ["2025-12", 849.05], ["2026-01", 1025.75], ["2026-02", 1041.65], ["2026-03", 1081.6], ["2026-04", 1122.81], ["2026-05", 1175.06], ["2026-06", 1163.96], ["2026-07", 1141.7], ["2026-08", 1099.6], ["2026-09", 1075.61], ["2026-10", 966.06], ["2026-11", 1006.01], ["2026-12", 1017.42]]}, {"title": "Cards graded by PSA per month", "unit": "millions", "suffix": "M", "dec": 1, "pts": [["2021-03", 0.585], ["2021-04", 0.523], ["2021-05", 0.576], ["2021-06", 0.779], ["2021-07", 0.734], ["2021-08", 0.67], ["2021-09", 0.831], ["2021-10", 0.64], ["2021-11", 0.735], ["2021-12", 0.777], ["2022-01", 0.776], ["2022-02", 0.751], ["2022-03", 0.987], ["2022-04", 0.827], ["2022-05", 0.89], ["2022-06", 0.888], ["2022-07", 1.002], ["2022-08", 0.895], ["2022-09", 1.084], ["2022-10", 1.047], ["2022-11", 0.994], ["2022-12", 1.062], ["2023-01", 1.008], ["2023-02", 1.008], ["2023-03", 1.226], ["2023-04", 1.227], ["2023-05", 1.011], ["2023-06", 0.999], ["2023-07", 1.043], ["2023-08", 1.233], ["2023-09", 1.209], ["2023-10", 1.2], ["2023-11", 1.135], ["2023-12", 1.233], ["2024-01", 1.226], ["2024-02", 1.24], ["2024-03", 1.34], ["2024-04", 1.212], ["2024-05", 1.37], ["2024-06", 1.16], ["2024-07", 1.275], ["2024-08", 1.397], ["2024-09", 1.182], ["2024-10", 1.453], ["2024-11", 1.266], ["2024-12", 1.223], ["2025-01", 1.309], ["2025-02", 1.449], ["2025-03", 1.477], ["2025-04", 1.561], ["2025-05", 1.658], ["2025-06", 1.437], ["2025-07", 1.677], ["2025-08", 1.664], ["2025-09", 1.559], ["2025-10", 1.979], ["2025-11", 1.66], ["2025-12", 1.835], ["2026-01", 1.917], ["2026-02", 1.868], ["2026-03", 2.176], ["2026-04", 2.212], ["2026-05", 2.065], ["2026-06", 2.503], ["2026-07", 2.494], ["2026-08", 2.2], ["2026-09", 2.466], ["2026-10", 2.793], ["2026-11", 2.645]]}, {"title": "U.S. trading card imports, monthly", "unit": "$ millions", "suffix": "M", "dec": 0, "pts": [["2018-01", 8.872], ["2018-02", 10.709], ["2018-03", 6.246], ["2018-04", 6.023], ["2018-05", 8.748], ["2018-06", 8.972], ["2018-07", 10.442], ["2018-08", 10.486], ["2018-09", 16.902], ["2018-10", 32.523], ["2018-11", 25.014], ["2018-12", 11.703], ["2019-01", 9.347], ["2019-02", 9.161], ["2019-03", 5.15], ["2019-04", 8.334], ["2019-05", 8.053], ["2019-06", 12.009], ["2019-07", 14.324], ["2019-08", 12.663], ["2019-09", 20.731], ["2019-10", 30.682], ["2019-11", 22.067], ["2019-12", 9.802], ["2020-01", 13.659], ["2020-02", 7.408], ["2020-03", 6.221], ["2020-04", 8.743], ["2020-05", 13.683], ["2020-06", 20.342], ["2020-07", 23.778], ["2020-08", 21.472], ["2020-09", 28.255], ["2020-10", 50.774], ["2020-11", 47.913], ["2020-12", 21.745], ["2021-01", 12.926], ["2021-02", 15.499], ["2021-03", 15.453], ["2021-04", 13.872], ["2021-05", 16.44], ["2021-06", 18.963], ["2021-07", 22.583], ["2021-08", 27.874], ["2021-09", 30.233], ["2021-10", 46.823], ["2021-11", 41.946], ["2021-12", 35.144], ["2022-01", 24.187], ["2022-02", 22.018], ["2022-03", 25.595], ["2022-04", 22.564], ["2022-05", 27.936], ["2022-06", 31.246], ["2022-07", 37.813], ["2022-08", 47.388], ["2022-09", 47.862], ["2022-10", 41.874], ["2022-11", 26.025], ["2022-12", 26.21], ["2023-01", 21.741], ["2023-02", 20.443], ["2023-03", 16.932], ["2023-04", 18.947], ["2023-05", 22.988], ["2023-06", 30.748], ["2023-07", 32.716], ["2023-08", 33.881], ["2023-09", 46.861], ["2023-10", 52.933], ["2023-11", 34.798], ["2023-12", 22.9], ["2024-01", 31.764], ["2024-02", 26.867], ["2024-03", 20.247], ["2024-04", 27.119], ["2024-05", 35.865], ["2024-06", 30.806], ["2024-07", 45.614], ["2024-08", 39.086], ["2024-09", 50.405], ["2024-10", 56.473], ["2024-11", 49.061], ["2024-12", 47.356], ["2025-01", 46.434], ["2025-02", 34.356], ["2025-03", 31.136], ["2025-04", 40.269], ["2025-05", 22.514], ["2025-06", 34.912], ["2025-07", 40.511], ["2025-08", 33.812], ["2025-09", 49.99], ["2025-10", 49.995], ["2025-11", 36.614], ["2025-12", 37.248], ["2026-01", 33.572], ["2026-02", 36.824], ["2026-03", 38.34], ["2026-04", 40.418], ["2026-05", 47.537], ["2026-06", 51.316], ["2026-07", 60.15], ["2026-08", 50.453], ["2026-09", 76.425], ["2026-10", 96.307]]}];

function mIdx(d: string) {
  return parseInt(d.slice(0, 4), 10) * 12 + parseInt(d.slice(5, 7), 10) - 1;
}

function LinePanel({ p, color, label, axis, grid }: { p: Panel; color: string; label: string; axis: string; grid: string }) {
  const width = 240;
  const height = 140;
  const left = 6;
  const right = 46;
  const top = 14;
  const bottom = 20;
  const first = mIdx(p.pts[0][0]);
  const lastI = mIdx(p.pts[p.pts.length - 1][0]);
  const maxV = Math.max(...p.pts.map((q) => q[1]));
  const yMax = maxV * 1.12;
  const x = (i: number) => left + ((i - first) / (lastI - first)) * (width - left - right);
  const y = (v: number) => top + (1 - v / yMax) * (height - top - bottom);
  const d = p.pts.map((q, k) => (k ? "L" : "M") + x(mIdx(q[0])).toFixed(1) + " " + y(q[1]).toFixed(1)).join(" ");
  const last = p.pts[p.pts.length - 1];
  const peak = p.pts.reduce((a, b) => (b[1] > a[1] ? b : a));
  const fmt = (v: number) => v.toFixed(p.dec).replace(/\B(?=(\d{3})+(?!\d))/g, ",") + p.suffix;
  const y0 = parseInt(p.pts[0][0].slice(0, 4), 10);
  const y1 = parseInt(last[0].slice(0, 4), 10);
  const years: number[] = [];
  for (let yr = y0 + 1; yr <= y1; yr++) if ((yr - y0) % (y1 - y0 > 6 ? 2 : 1) === 0) years.push(yr);
  const showPeak = peak[0] !== last[0];
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label={p.title}>
      <line x1={left} x2={width - right} y1={y(0)} y2={y(0)} stroke={grid} strokeWidth={1} />
      {years.map((yr) => (
        <text key={yr} x={x(yr * 12)} y={height - 5} textAnchor="middle" fill={axis} fontSize={10}>
          {"'" + String(yr).slice(2)}
        </text>
      ))}
      <path d={d} fill="none" stroke={color} strokeWidth={2.2} />
      {showPeak ? (
        <g>
          <circle cx={x(mIdx(peak[0]))} cy={y(peak[1])} r={3} fill={color} />
          <text x={x(mIdx(peak[0]))} y={y(peak[1]) - 7} textAnchor="middle" fill={axis} fontSize={10}>
            {"Peak " + fmt(peak[1])}
          </text>
        </g>
      ) : null}
      <text x={width - right + 6} y={y(last[1]) + 4} fill={label} fontSize={11} fontWeight={700}>
        {fmt(last[1])}
      </text>
    </svg>
  );
}

export default function CardMarketCharts() {
  const theme = useHostTheme();
  const colors = [theme.chart.sequence[0], theme.chart.sequence[1], theme.chart.sequence[2], theme.chart.sequence[3]];
  return (
    <Stack gap={16} style={{ padding: 20, maxWidth: 520, background: theme.bg.editor }}>
      <Row gap={10} align="center">
        <img src={STOCKTHEMES_ICON} alt="stockthemes.ai" width={38} height={25} />
        <Text weight="semibold" style={{ color: theme.text.primary }}>
          stockthemes.ai
        </Text>
      </Row>

      <Stack gap={6}>
        <H1>Card collectible prices and activity are still near their highs</H1>
        <Text tone="secondary">Trading card market indicators, through late 2026.</Text>
      </Stack>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
        {PANELS.map((p, i) => (
          <Stack key={p.title} gap={2}>
            <Text weight="semibold" size="small" style={{ color: theme.text.primary }}>
              {p.title}
            </Text>
            <Text size="small" tone="tertiary">
              {p.unit}
            </Text>
            <LinePanel p={p} color={colors[i]} label={theme.text.primary} axis={theme.text.tertiary} grid={theme.stroke.tertiary} />
          </Stack>
        ))}
      </div>

      <Text tone="tertiary" size="small">
        Source: PriceCharting (eBay sold prices), PSA, U.S. Census (HS 9504.40). Price indices track small fixed baskets of cards and boxes.
      </Text>
    </Stack>
  );
}
