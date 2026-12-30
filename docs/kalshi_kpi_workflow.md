# Kalshi company KPI — publish & consumers

Single writer, multiple static readers. **No Kalshi or Carbon Arc calls from web repos.**

## Writer (this repo)

| Artifact | Path |
|----------|------|
| Job | `jobs/kalshi_company_kpi.py` |
| Schedule | `kalshi_company_kpi`: **weekly Wednesday**, **`hosts: ["vps"]` only** (Contabo dispatcher). On Mac Mini cutover, switch `hosts` to `["macmini"]` and disable on VPS — never run the same pack on two hosts. |
| Local output | `data/kalshi_company_kpi/latest.json` |
| R2 publish | `themedata/kalshi_company_kpi/latest.json`, `catalog.json`, `company_index.json`, `metrics_latest.json` |

### External sources (pack job only)

1. **Kalshi API** — ATM odds paths, settlements (`expiration_value`), open-month consensus.
2. **Carbon Arc public Prisms** — one GET per run; `hist_yoy` backfill for `*_cc_monthly` (and siblings).
3. Merged monthly series: Prisms history → Kalshi settlement overrides → open month estimate.

Optional: `KALSHI_SKIP_CARBON_PRISMS=1` to skip Prisms (settlements + consensus only).

### Theme backdrop scores

Anchor components use settled index signal (`*_cc_index` / monthly tail); recompute via `lib.theme_score.recompute_and_publish` at end of pack run.

## Consumers

| App | Sync | Uses |
|-----|------|------|
| **`mosaicbot_kpi_predictions_web`** | `scripts/sync-pack.mjs` → `.cache/pack/latest.json` | Primary KPI dashboard (`company_dashboard`, `kpi_view`, odds + `history_series_key`) |
| **`mosaicbot_themedata_web`** | `scripts/sync-themedata.mjs` → `.cache/themedata/kalshi_company_kpi/latest.json` | Theme/ticker charts via attachments + boards only |

Editorial (shared R2):

- `themedata/series_attachments.json` — `*_cc_monthly` wiring
- `themedata/boards.json` — theme multi-line compare, ticker monthly charts
- `themedata/scores/recipe.json` — anchor weights

## Operator checklist

1. Run pack (VPS/cron or manual): `python3 jobs/kalshi_company_kpi.py`
2. Push editorial if changed: attachments / boards / scores recipe to R2 (admin hub or publish scripts)
3. **KPI site**: `npm run sync` in `mosaicbot_kpi_predictions_web` (R2-first)
4. **Theme data site**: `npm run sync` in `mosaicbot_themedata_web` when theme charts need refresh

Local pack iteration: `python3 jobs/kalshi_company_kpi.py --skip-r2`, then `KPI_SYNC_PREFER_LOCAL=1 npm run sync` in KPI web.

## Do not

- Add Kalshi/Prisms clients to consumer repos.
- Split monthly merge logic into a second ETL — extend `lib/kalshi_carbon_monthly.py` and the pack job instead.
- Treat stacked sums of index levels as additive (use `multi_line` compare on themes).