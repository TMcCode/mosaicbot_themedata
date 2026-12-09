# Theme context cache (local, gitignored)

Pulled for chart-blurb writing. Not published to R2.

## Files
- `_summary.json` — coverage counts
- `_all.json` — raw per-theme pulls (thesis, bull/bear, overview, seo)
- `_briefings.json` — thesis + board recipes + series metadata (best input for blurbs)
- `<slug>.json` — per-theme raw
- `<slug>.briefing.json` — per-theme briefing

## Source
`https://storage.stockthemes.ai/themes/<slug>.json` (`theme_thesis`)
+ `stockcontext/themes/<slug>/tables/overview.v0.json`

Regenerate: re-run the pull script from the agent session (or ask the agent).
