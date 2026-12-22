# Retain (Phase 1 & Phase 2) — Executive Research Brief

> **Snapshot:** `21 December 2026` · Two-phase controlled local study on constructed tasks (not externally preregistered).  
> **Verification:** `75` unit tests pass; `35` result files (`23` Phase 1 + `12` Phase 2) reproduce byte-for-byte from `dist/retain-phase2-replay.zip`. Human adjudication (`research/review/`) has not been entered.  
> **Interactive Showcase:** Open `index.html?lang=en` locally for interactive plots, cohort toggles, and drill-downs.

---

## 1. Deduplicated Sample Ledger (`100` Constructed Tasks · `4,896` Local First Answers)

All runs used the same `6` local `Q4_K_M` models (`Qwen3-4B-Instruct-2507`, `Qwen3-8B`, `Mistral-7B-Instruct-v0.3`, `Phi-4-mini-instruct`, `Qwen3.5-9B`, `Qwen3-14B`), greedy non-thinking decoding, seed `2027`, `1,152`-token cap, isolated WASI guest execution. **Phase 1 (`40` tasks) and Phase 2 (`60` intentionally underspecified tasks) are separate strata; ratios are not pooled and do not extrapolate to production development.**

- **Phase 1:** `1,428` local first answers (`960` original 4-turn edits + `378` 3-arm repairs + `36` pre-edit clarifications + `54` dotted-notation repair diagnostics).
- **Phase 2 fresh:** **`3,468`** new local first answers (`882` Block A + `126` Block AX + `1,800` Block B [`1,440` 4-turn chain + `360` clarified first-edit forks] + `660` Block C [`55` transfer tasks × `12` arms]; `700,793` completion tokens).
- **Reused (not double-counted):** `378` Phase 1 repair answers reused in Block A. External SR-Eval pilot stays strictly separate.

---

## 2. Executive Summary (Phase 2 New Results & Non-Replication Alongside Phase 1)

1. **Strongest Phase 2 Finding — Specification Alignment (Block B, distinct `360` / `288` / `234` denominators):**
   - Across all **`360` paired first edits** (`60` tasks × `6` models), adding one clarifying sentence raised intended-convention full-suite pass (`clean`) from **`103 → 207`** (`28.6% → 57.5%`, **`+28.89 pp [+21.94, +35.83]`**, positive net gain on all 6 models). Prior-check loss changed little (`94 → 83`, `-3.06 pp [-8.61, +2.22]`), while new-OK-with-old-loss rose `16 → 27` (`20/27` in the boundary family).
   - Across the **`288` pairs** from the `48` non-dictionary tasks with precomputed alternate rules, intended-only pass rose **`80 → 159`** (`+27.43 pp [+19.44, +35.76]`), whereas satisfying **either complete convention** (all old checks preserved plus one coherent convention across all new inputs; no per-input mixing; matching only the alternate under explicit clarification still fails) moved only **`167 → 171`** (**`+1.39 pp [-4.51, +7.64]`**, difference uncertain; `61` of `87` original alternate passes shifted to intended).
   - Excluding `9` tasks where the unchanged seed already passed one convention (`8/9` tie-breaking) leaves **`234` pairs** (`39` tasks): intended-only **`68 → 122`** (`+23.08 pp [+14.10, +32.48]`) vs. either complete convention **`128 → 128`** (`0.00 pp [-6.41, +6.84]`, `21` wins each way).
   - *Post-hoc example (`t2-insert-mark`):* On `("ab", "*", {"pos": 1})`, 0-based gives `"a*b"` and 1-based gives `"*ab"`. All `6/6` original replies passed the 0-based suite; after 1-based clarification, `4/6` switched to 1-based while `2/6` stayed 0-based. Alternate labels are AI-authored, nonexhaustive, unreviewed by humans, and do not establish model intent.
2. **Feedback Decomposition (Block A+AX, `n = 126`) Did Not Replicate Broadly on New Tasks (Transfer C, `n = 55`):**
   - Primary contrast: **`I+E` (input + expected) vs. `I+E+O` (+ actual observed return or exception text)** under **strict restoration** (recover all lost prior passes + preserve all passes immediately before repair; stricter **entire-suite pass `clean`** requires every other active test too).
   - **Original Cohort A (`126` pairs across `35` tasks, `11` arms = full $2^3$ factorial + `kind`, `types`, length-matched `neutral`):** `I+E → I+E+O` lifted strict restoration **`14 → 33`** (**`+15.08 pp [+3.74, +27.21]`**, `21/2/103`; entire-suite `clean`: **`9 → 14`**, `+3.97 pp [-0.78, +9.65]`). Note: `14 → 33` coincidentally matches Phase 1's `generic → full` counts, but the pair and CI differ (`[+3.74, +27.21]` vs. `[+1.85, +29.33]`). Factorial main effects: `O = +12.50 pp [+1.35, +24.17]`, `I = +3.37 pp`, `E = -0.99 pp`. Dictionary `AttributeError` (`n = 16`, `4` tasks) drove **`14` of net `19`** gains (`1 → 15`); omitting all edits from those `4` tasks leaves **`12 → 17` of `100`** (`+5.00 pp [0.00, +11.39]`; `clean`: `8 → 10`).
   - **Transfer Cohort C (`55` tasks, max 1 earliest eligible failure per task from `199` eligible, `12` arms adding `Convention sentence`):** The same `I+E → I+E+O` contrast yielded only **`11 → 12`** strict restorations (**`+1.82 pp [-7.27, +10.91]`**, `4/3/48`; entire-suite `clean`: **`5 → 6`**; `Convention sentence`: `11` strict / `9` entire-suite). Omitting the `12` dictionary tasks gives **`7/43` vs. `7/43`** (`0.00 pp [-6.98, +6.98]`). Broad improvement was not confirmed, and because the interval spans harm and benefit, equivalence cannot be claimed. Cohort A and Transfer C also differ in model mix (Mistral-7B `29/55` in C), sampling, and task distribution.
3. **Low-Budget Regression Detection (`k = 3`, Phase 1 + Phase 2 Natural Chain):**
   - **Phase 1 (`960` edits, `901` eligible, `167` regressions, `11` silent / `210` new-green):** At `k = 3` (`18.7%` replay cost), `impact` `142`, `diverse` `137`, `random` `134.72`, `recent` `121` (`diverse − random = +1.37 pp [-3.90, +7.09]`; holdout reversed `75` vs. `77.77` random / `82` impact). Retained real case: `Qwen3-8B` on `word-wrap` Turn 1 (`6/6` new pass, `2/13` prior lost: empty input returned `[""]` instead of `[]`).
   - **Phase 2 Natural 4-Turn Chain (`1,440` edits, `1,359` eligible, `267` regressions [`19.65%`], `29` silent):** At `k = 3`, `diverse` detected **`222/267`** (`19/29` silent) vs. exact uniform random expectation **`232.98/267`** (`25.44/29` silent) — **`diverse − random = -4.11 pp [-10.83, +1.56]`**, reinforcing that coverage diversity shows no reliable lead over random.

---

## 3. Core Quantitative Tables

### A. Phase 2B Specification Alignment Across Distinct Denominators

| Denominator / Scope | Criterion | Original | Clarified | Paired Δ (pp) | 95% Task CI (pp) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **`360` pairs** (all 60 tasks, 5 families) | Intended all-active-tests (`clean`) | 103 | **207** | **+28.89** | `[+21.94, +35.83]` |
| **`288` pairs** (48 non-dict tasks) | Intended convention only | 80 | **159** | **+27.43** | `[+19.44, +35.76]` |
| **`288` pairs** (48 non-dict tasks) | **Either complete convention** | **167** | **171** | **+1.39** | **`[-4.51, +7.64]`** (uncertain) |
| **`234` pairs** (39 tasks, excl. 9 seed-pass) | Intended convention only | 68 | **122** | **+23.08** | `[+14.10, +32.48]` |
| **`234` pairs** (39 tasks, excl. 9 seed-pass) | **Either complete convention** | **128** | **128** | **0.00** | **`[-6.41, +6.84]`** (`21`/`21`) |

### B. Phase 2A Original (`n = 126`) vs. Phase 2C Transfer (`n = 55`) Feedback Primary Contrast (`I+E → I+E+O`)

| Cohort / Sensitivity Slice | `n` (Tasks) | Endpoint | `I+E` → `I+E+O` | W / L / T | Δ (pp) | 95% Task CI (pp) |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| **Cohort A — All original failures** | **126 (35)** | Strict restored | **14 → 33** | 21 / 2 / 103 | **+15.08** | `[+3.74, +27.21]` |
| Cohort A — Entire active suite | 126 (35) | All-green (`clean`) | 9 → 14 | 7 / 2 / 117 | +3.97 | `[-0.78, +9.65]` |
| Cohort A — Dict `AttributeError` | 16 (4) | Strict restored | 1 → 15 | 14 / 0 / 2 | +87.50 | `[+62.50, +100.00]` |
| Cohort A — Excl. those 4 tasks | 100 (31) | Strict restored | **12 → 17** | 7 / 2 / 91 | +5.00 | `[0.00, +11.39]` |
| **Transfer C — All new-task failures** | **55 (55)** | Strict restored | **11 → 12** | 4 / 3 / 48 | **+1.82** | **`[-7.27, +10.91]`** |
| Transfer C — Entire active suite | 55 (55) | All-green (`clean`) | 5 → 6 | 3 / 2 / 50 | +1.82 | `[-5.46, +9.09]` |
| Transfer C — Excl. 12 dictionary tasks | 43 (43) | Strict restored | **7 → 7** | 1 / 1 / 41 | **0.00** | **`[-6.98, +6.98]`** |

---

## 4. Retained Phase 1 Follow-Ups, Verification & Scope Boundaries

- **Retained Phase 1 controls:** Dotted-notation repair diagnostic (`n = 27` exposed: `1 → 15` generic+dict vs. `18` full+dict; `n = 99` unexposed: `13 / 11 / 15`, `+2.02 pp [-5.41, +9.71]`); pre-edit clarification (`n = 36`, regressions `14 → 3`); `1,920` base probes (`173/173` clean pass, `+5` unflagged regressions reported separately, P1 tightened strict repair `12 / 14 / 33`).
- **Verification (`75` tests, `35` exact files):** All `23` Phase 1 + `12` Phase 2 result files reproduce byte-for-byte from `dist/retain-phase2-replay.zip` in isolated guest replay, incorporating the documented `random.seed(2027)` guest initialization for 3 Mistral-7B `t2-spelling` tie-choice replies (unchanged summary bytes and endpoints).
- **Non-Claims & Next Step:** Constructed synthetic tasks only; no production-development extrapolation, no equivalence claim on Transfer C, no claim of identifying model intent. Specification alignment is ready for user-led human review (`research/review/`).
