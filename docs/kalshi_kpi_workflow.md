# Kalshi company KPI — publish & consumers

Single writer, multiple static readers. **No Kalshi or Carbon Arc calls from web repos.**

## Production path (paid product)

**Theme data is not hosted as a standalone site.** Published JSON on R2 is consumed by **paid stockthemes** (`mosaicbot_stockthemes`) at build/sync time — same pattern as other packs: **data repo publishes → product site reads**.

What stockthemes will use (when wired):

- Packs on R2 under `themedata/<pack>/` (incl. `kalshi_company_kpi/latest.json`)
- Editorial: `themedata/series_attachments.json`, `themedata/boards.json`, `themedata/scores/…`
- Theme slugs aligned with `config/themes.json` (stockthemes join keys)

Kalshi on theme/ticker pages: **attachments + default boards** (`*_cc_monthly` / `*_ft_monthly` / `*_pos_monthly` / `*_app_monthly` multi-line compare; score chips today use anchor `*_cc_index` only).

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
   Entity match: `config/kalshi_prism_entities.json` registry first, then substring fuzzy only (no token-overlap).
   Regenerate registry: `python scripts/seed_kalshi_prism_entities.py`; audit: `scripts/audit_kalshi_prism_matches.py`.
3. Merged monthly series: Prisms history → Kalshi settlement overrides → open month estimate.

Optional: `KALSHI_SKIP_CARBON_PRISMS=1` to skip Prisms (settlements + consensus only).

**Web copy (themedata_web):** Kalshi `*_cc_monthly` (and ft/pos/app) compare cards show a single footnote — solid months = settled, dashed = open-period estimate. YoY % tabs default to settled-only; **Open month** toggles the estimate bar/point. No second backdrop chip.

### Theme backdrop scores

Anchor components use settled index signal (`*_cc_index` / monthly tail); recompute via `lib.theme_score.recompute_and_publish` at end of pack run.

**Editorial:** Reported metrics (FRED, FMP, MTA, …) **outweigh** alt data on the chip. Carbon **`_cc_index`** (+ light **`_cc_atm`**) is a **~10–20%** weight overlay per theme when a **member-revenue stack** (or private-only story) supports it — not a substitute for missing FMP. **Chart-only** when the theme has no FMP revenue or the merchant already has reported revenue on the chip. Foot / POS / app stay **board-only** until explicitly scored at low weight. See `AGENTS.md` and `scripts/patch_kalshi_cc_scores.py` (seed + audit).

## Dev-only UIs (not product hosting)

| Repo | Purpose |
|------|---------|
| **`mosaicbot_themedata_web`** | Local preview of theme/ticker charts + boards (`npm run sync` + `npm run dev`, port 3002). **Do not deploy** as a public themedata product. |
| **`mosaicbot_kpi_predictions_web`** | Internal Kalshi company KPI dashboard (`npm run sync` + `npm run dev`, port 3003). Optional; not required for stockthemes. CI workflow = **build/sync smoke test** only. |

## Editorial maps (attachments + boards)

| Map | Metrics |
|-----|---------|
| `config/kalshi_cc_theme_map.json` | Credit-card spend |
| `config/kalshi_ft_theme_map.json` | Foot traffic |
| `config/kalshi_pos_theme_map.json` | Point-of-sale scans |
| `config/kalshi_app_theme_map.json` | App downloads |

Apply: `python3 scripts/apply_kalshi_carbon_metric_maps.py --write`  
Boards: `python3 scripts/patch_kalshi_carbon_metric_boards.py --write`

New theme or pack builds should scan this catalog and wire a Kalshi series onto a theme only when it is useful and the merchant/brand belongs on that theme. Company charts stay on the ticker page. Do not `--write` apply after a manual unmap.

## Operator checklist

1. **VPS/cron (Wednesday):** dispatcher runs `kalshi_company_kpi` → R2 (primary).
2. Push editorial when changed: attachments / boards / scores recipe to R2 (admin hub or publish scripts).
3. **Stockthemes (when integrating):** sync themedata from R2 in that repo’s build — no new live APIs.
4. **Local review:** `npm run sync` in dev UIs above; `KPI_SYNC_PREFER_LOCAL=1` while iterating on the pack job.

Local pack iteration: `python3 jobs/kalshi_company_kpi.py --skip-r2`, then `KPI_SYNC_PREFER_LOCAL=1 npm run sync` in KPI web.

## Do not

- Host `mosaicbot_themedata_web` as a separate public site (stockthemes owns paid presentation).
- Add Kalshi/Prisms clients to consumer repos.
- Split monthly merge logic into a second ETL — extend `lib/kalshi_carbon_monthly.py` and the pack job instead.
- Treat stacked sums of index levels as additive (use `multi_line` compare on themes).