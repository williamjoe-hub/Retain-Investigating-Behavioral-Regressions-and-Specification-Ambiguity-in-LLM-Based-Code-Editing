# Retain (Phase 1 & Phase 2) — Presentation QA & Verification Record

- **Date:** `2026-12-21`
- **Scope:** Local static showcase and bilingual professor briefs strictly inside `retain/presentation/` (`0` external CDN/URLs, `0` edits outside `retain/presentation/`, `0` access to `runs/` or `research/review/`).

## 1. Automated Data, Syntax & Wording Checks

- **Numeric parity:** `27/27` Phase 2 assertions (against `research/experiments/EXP-002-retain/checked-aggregates.json` and `results/phase2/*/summary.json`, `ledger.json`) + `31/31` Phase 1 assertions passed (`data.js` built programmatically from authorized summary JSONs).
- **Syntax & offline integrity:** `node --check` exited `0` on `data.js` and `app.js`; `0` external `http://` / `https://` URLs across all deliverable files.
- **Terminology & academic tone audit:** Verified `0` occurrences of `泛化警告` (standardized to `笼统提醒`), `无上限` (clarified as having execution caps without cap hits), `null!` / `(null)` on uncertain CI-spanning-zero contrasts, `80.7% floor`, or exclamation marks in prose. Verified strict separation of denominators (`360` / `288` / `234` pairs; `1,440` ordinary edits; `126` Cohort A vs. `55` Transfer C; strict restoration vs. entire-suite pass `clean`; `4,896` cumulative answers = `1,428` P1 + `3,468` P2 fresh with `378` reused not double-counted).

## 2. Live Local Browser QA (`http://127.0.0.1:18473/`)

Full Phase 2 audit followed by targeted re-verification after fixing all 4 findings:

| Check Area | Viewports & Pages Tested | Final Status | Notes / Defects Caught & Fixed |
| :--- | :--- | :--- | :--- |
| **Console & Network** | `index.html` (EN & 中文), `brief-en.html`, `brief-zh.html` | **PASS** (`0` console errors, `0` failed requests) | Clean across all pages, tabs, and language toggles. |
| **Desktop Layout & Tables** | `1440×900` on all 3 HTML pages (EN & 中文) | **PASS** | Single-row `49.2px` sticky header; `scrollWidth <= innerWidth`; fixed right-column `.table-scroll` overflow in Section 1 (`529.3 <= 530.7px`) and Section 2 (`465.8 <= 467.1px`); stacked KPI `.denom` sublabels cleanly on 1 line (`14.4px`). |
| **Mobile Layout** | `390×844` on `index.html` (EN & 中文), `brief-en.html`, `brief-zh.html` | **PASS** | `0` document-level horizontal overflow (`bodyWidth = 374.67 <= 390`); all SVGs readable with `0` overlap/clipping; wide tables scroll inside `.table-scroll`/`.table-wrap` without breaking page layout. |
| **Language Toggle & i18n** | `index.html` `EN ↔ 中文` + `?lang=en`/`?lang=zh` | **PASS** | Caught & fixed residual English tokens (`dot` → `点号`, `0 lost`/`clean`/`new✓` → `无退化`/`全过`/`新测过`) in Section 5 Tab 5 (`一期 40 任务矩阵`). |
| **Interactive Controls** | Phase 2B Denominators (`288` / `360` / `234`), Phase 2A/2C Cohorts (`A` 11 arms / `C` 12 arms) & Endpoints (`Strict` / `Entire Suite` / `Target`), Detection Strata (`P1 All/Dev/Hold` + `P2 Chain 60`) & Budgets (`k = 1, 3, 5, 10`), `word-wrap` T1 switcher, Explorer 5 tabs (`P2 Sensitivity 10`, `P1 Sensitivity & Severity`, `6 Models P1/P2`, `4 Turns P1/P2`, `40-Task Matrix`) | **PASS** | All interactive updates verified live with exact numbers. |
| **SVG Labels & Geometry** | All inline SVGs across `index.html`, `brief-en.html`, `brief-zh.html` | **PASS** (`0` overlaps, `0` clipping) | Caught & fixed `6 Local Models → P2 Chain (60)` SVG overlap (`Mistral-7B` `41.6% (89/214)` now ends at `x=659.5`, well clear of right bars; `Qwen3.5-9B` `27.5% (66/240)` ends at `x=1166.5` inside `svgRight=1271.7`). |
| **Briefs, Links & Print Width** | `index.html` ↔ `brief-en.html` ↔ `brief-zh.html` at `1440×900`, `816×1056`, `390×844` + `@media print` CSS check | **PASS** | Relative links all `HTTP 200`; both brief SVGs have `0` clipping/overlap; summary tables fit inside `.sheet` at `816px` print width (`731.33 <= 764.67px`, `0` right-edge clip); `@media print` hides `.toolbar`, zeroes margins/shadows, compacts typography, and sets `break-inside: avoid`. |

## 3. Unverified Items & Environment Limitations

1. **Live Print-Media Emulation / Physical PDF Spooler:** `page.emulateMedia({ media: 'print' })` is unsupported in this local automated browser tool; print layout was verified via `@media print` stylesheet audit combined with live visual inspection at `816×1056` print width. A quick manual `Ctrl+P` preview in a desktop browser is recommended before distributing a printed/PDF copy.
2. **Mobile Summary Table Width on Briefs (`390×844`):** On `390px` narrow screens, the multi-column summary table in `brief-en.html` / `brief-zh.html` scrolls horizontally inside `.table-wrap` (`578px` EN / `451px` ZH inside `327px` wrapper) rather than overflowing the document; this is expected for multi-column quantitative tables on narrow phones.
3. **Human Review (`research/review/`):** Reserved exclusively for the user; intentionally not read, modified, or entered.

## 4. Deliverable Paths (`retain/presentation/`)

- `retain/presentation/index.html` (bilingual interactive Phase 1 & 2 showcase)
- `retain/presentation/styles.css`
- `retain/presentation/app.js`
- `retain/presentation/data.js`
- `retain/presentation/brief-en.html` & `retain/presentation/brief-en.md`
- `retain/presentation/brief-zh.html` & `retain/presentation/brief-zh.md`
- `retain/presentation/README.md`
- `retain/presentation/QA.md`
