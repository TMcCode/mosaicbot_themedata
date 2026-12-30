---
name: stockthemes-chart-cards
description: >-
  Builds stockthemes.ai-branded chart cards (logo, finding headline, subtitle, SVG chart, source caption) as Cursor canvases
  for the newsletter, X/tweets, the Outlook article, and other client-facing posts. Use when the user shares a table,
  screenshot, or numbers and asks to "make this chart", "build this", "chart this for the newsletter/tweet", or to make a
  chart "in the studio like the others".
---

# Stockthemes chart cards

Human-readable playbook (TimBot studio + daily/weekend + all franchises): `MosaicBotMain_Local_Dev/docs/MARKETING_PLAYBOOK.md` (§9 chart cards, §4–§5 daily/weekend).

## Where cards go

- Always a Cursor canvas: `~/.cursor/projects/<workspace-slug>/canvases/<kebab-name>.canvas.tsx`. Read Cursor's built-in `canvas` skill before writing.
- Never a Next.js page or component in `mosaicbot_stockthemes` unless the user explicitly asks to put the chart on the site or in the Outlook article.
- Start by copying [template.canvas.tsx](template.canvas.tsx). It carries the logo data URI and the house layout. Keep the logo, brand row, and caption.
- After writing, the tool result's `Canvas TypeScript check` must say no errors. In the reply, link the card with its full absolute path.

## Card anatomy (fixed order)

1. **Brand row:** logo `img` 38×25 plus `stockthemes.ai` in semibold `text.primary`.
2. **H1:** the finding as a plain-English sentence, sentence case, no period. Name the leader or takeaway and the time context when known.
   - "GLP-1 households spent more on wearables and apparel in year two"
   - "Meta Horizon led Christmas Day app download growth"
3. **Subtitle** (`Text tone="secondary"`): what is measured, unit, and period. Example: "Downloads % growth on Christmas Day, day-over-day. Apps stay in download-rank order."
4. **Legend row** (only with 2+ series): small swatches with the exact series names. Multi-panel cards get a semibold panel title above each chart.
5. **Chart:** hand-rolled SVG (below).
6. **Caption** (`Text tone="tertiary" size="small"`): `Source: <Org>, <Report> (<Mon YYYY>).` then caveats. Examples: "Index points vs. non-user households, not % changes in spending." / "Amazon figures are October median listing prices, not confirmed transaction prices." / "Spread calculated by stockthemes.ai."

## Layout and color

- Outer `Stack gap={16}`, `padding: 20`, `background: theme.bg.editor`, `maxWidth` 520 for most cards, up to 680 for 20+ rows.
- Colors come only from `useHostTheme()`: `chart.sequence[0]` = primary / positive / latest; `chart.sequence[1]` = comparison / negative / prior. Labels `text.primary`, ticks `text.tertiary`, grid `stroke.tertiary`.

## SVG conventions

- `viewBox` width 480–640, `width="100%"`.
- Category labels right-aligned at `left - 8..10`, `fontSize` 12 (11 for dense lists). Size `left` from the longest label (about 6.5px per character at 12px).
- Bars `rx={2}`. Value labels at the bar end, `fontSize` 11–12, `fontWeight` 600. Leave right padding for the widest value label.
- Ticks `fontSize` 10 in `text.tertiary`. Gridlines `strokeWidth` 0.5, `opacity` 0.5. Zero line `strokeWidth` 1.2, fully opaque.

## Picking the chart

| Data | Chart |
|------|-------|
| Values per category with gains and losses | Diverging horizontal bars around zero |
| A vs. B per item (list vs. street price, online vs. in-store) | Grouped horizontal bars plus legend |
| Time series | Line chart, end-value labels at the right edge, `'YY` year ticks |
| One or two outliers that would flatten the rest | Split into panels with separate scales and say so in the subtitle. No log scales |

Keep the source's order when it has one (download rank, survey order). Otherwise sort by value, largest first.

## Numbers and sourcing

- Use the user's numbers exactly, at the source's precision. Never invent figures, sources, or dates.
- No source given: caption starts "Figures as provided." and the reply asks for the source.
- Signed values use `+` and a Unicode minus (`\u2212`): `+143.25%`, `−1.9`, `$4.49`. Label index points as points, not percent.
- Put a short code comment above the data citing the source and the metric definition.
- Anything we computed (spreads, sums, YoY) gets "calculated by stockthemes.ai" in the caption.

## Copy

Brief and buttoned-up, in the Outlook voice. Never mention internal tooling, pack names, Stockcontext, or file names.

## New computer

Cards live in Cursor's per-machine canvases folder, so they are backed up in this repo's `chart_cards/`:

- `scripts/chart_cards.sh backup`: copy branded canvases into `chart_cards/`, then commit.
- `scripts/chart_cards.sh restore`: on the new machine, copy `chart_cards/` back into Cursor's canvases folder.
