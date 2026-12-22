# Retain (Phase 1 & Phase 2) — Research Showcase, Professor Briefs & QA Record

Local, offline-ready bilingual presentation suite for the **Retain** summer research project (`21 December 2026`; `100` constructed tasks = `40` Phase 1 + `60` Phase 2 underspecified tasks; `4,896` cumulative local first answers = `1,428` Phase 1 + `3,468` Phase 2 fresh, with `378` Phase 1 repair answers reused without double-counting; `75` unit tests passing; `35` result files = `23` Phase 1 + `12` Phase 2 reproduced byte-for-byte from `dist/retain-phase2-replay.zip`).

## Files in `retain/presentation/`

| File | Audience & Purpose |
| :--- | :--- |
| `index.html` | Interactive bilingual research showcase (**EN / 中文** toggle, `?lang=en` / `?lang=zh`) covering Phase 2 specification alignment (`360` / `288` / `234` pairs), Phase 2 feedback decomposition (`126` original pairs / `11` arms vs. `55` transfer tasks / `12` arms), Phase 1 & Phase 2 low-budget regression detection (`k = 1, 3, 5, 10`), verified cases (`t2-insert-mark` and `word-wrap` T1), Phase 1 controls & probes, and full sensitivity explorers. Zero external CDN dependencies. |
| `brief-en.html` | Print/PDF-ready English Executive Brief for rapid professor review (inline SVG two-convention alignment chart + Cohort A vs. Transfer C comparison chart + `@media print` styling). |
| `brief-zh.html` | 适合软件工程方向导师快速阅读的中文简报（HTML 打印版，内置双约定对齐图与原组/迁移组反馈主比较图，支持 `Ctrl+P` 打印/导出 PDF）。 |
| `brief-en.md` | Concise Markdown version of the English Professor Brief. |
| `brief-zh.md` | 精炼 Markdown 版中文教授简报。 |
| `data.js` | Programmatically generated non-sensitive data bundle compiled strictly from authorized Phase 1 & Phase 2 summary JSONs. |
| `styles.css` / `app.js` | Editorial styling and vanilla JS interactive visualization engine for `index.html`. |
| `QA.md` | Browser verification & audit record (desktop, mobile, language toggle, interactive controls, SVG labeling, print width, links, console, and environment limitations). |

## Authorized Read-Only Sources Used

- Phase 1: `PROTOCOL.md`, `EXPANSION.md`, `data-policy.md`, `REPAIR.md`, `INPUT_ONLY.md`, `PROBES.md`, `DIAGNOSIS.md`, `research/experiments/EXP-001-retain/report.md`, `results/{all,development,holdout,sensitivity.json,repair/summary.json,feedback/summary.json,clarified.json,probes/summary.json,diagnosis/summary.json}`
- Phase 2: `PHASE2.md`, `research/experiments/EXP-002-retain/{gemini-handoff.md,report.md,checked-aggregates.json}`, `results/phase2/{ledger.json,feedback/summary.json,edits/summary.json,conventions/summary.json,alternatives/summary.json,transfer/summary.json}`

Human adjudication (`research/review/`) is reserved exclusively for the user and has not been entered in this bundle.
