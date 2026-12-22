/* Retain (Phase 1 & 2) — Interactive Bilingual Research Visualization Engine
   100% offline vanilla JS + inline SVG. Reads exclusively from window.RETAIN_DATA. */
(function () {
  'use strict';

  const D = window.RETAIN_DATA;
  if (!D) return;

  const MODEL_META = {
    '4b':  { short: 'Qwen3-4B',   full: 'Qwen3-4B-Instruct-2507', cohort: 'pilot' },
    '8b':  { short: 'Qwen3-8B',   full: 'Qwen3-8B',               cohort: 'pilot' },
    '7b':  { short: 'Mistral-7B', full: 'Mistral-7B-Instruct-v0.3', cohort: 'pilot' },
    'phi': { short: 'Phi-4-mini', full: 'Phi-4-mini-instruct',    cohort: 'expansion' },
    '9b':  { short: 'Qwen3.5-9B', full: 'Qwen3.5-9B',             cohort: 'expansion' },
    '14b': { short: 'Qwen3-14B',  full: 'Qwen3-14B',              cohort: 'expansion' }
  };
  const MODEL_ORDER = ['4b', '8b', '7b', 'phi', '9b', '14b'];

  const STRAT_COLORS = {
    impact:  '#0f766e',
    diverse: '#2563eb',
    random:  '#64748b',
    recent:  '#c2410c'
  };
  const STRAT_ORDER = ['impact', 'diverse', 'random', 'recent'];

  const ARM_ORDER_A = ['concrete', 'input_observed', 'observed', 'observed_expected', 'types', 'input_only', 'generic', 'input_expected', 'kind', 'neutral', 'expected'];
  const ARM_ORDER_C = ['types', 'input_observed', 'concrete', 'observed', 'input_expected', 'clarification', 'observed_expected', 'input_only', 'kind', 'expected', 'generic', 'neutral'];

  const I18N = {
    en: {
      pageTitle: 'Retain (Phase 1 & 2) — Regression Detection, Feedback Decomposition & Specification Alignment',
      brandSub: 'Phase 1 & 2 · Dec 2026',
      navOverview: 'Overview',
      navAlignment: 'Phase 2: Alignment',
      navFeedback: 'Phase 2: Feedback',
      navDetection: 'Detection (P1+P2)',
      navCases: 'Cases & P1',
      navExplorer: 'Explorer',
      navProtocol: 'Protocol',
      briefBtn: 'Professor Brief ↗',
      heroTitle: 'Regression Detection, Feedback Decomposition & Specification Alignment Across 100 Constructed Tasks',
      heroLead: 'A two-phase local empirical study across 6 Q4_K_M checkpoints and 100 constructed tasks (40 original + 60 intentionally underspecified), testing low-budget regression detection, 11/12-arm repair feedback decomposition, transfer to new failures, and two-convention specification alignment.',
      epPills: [
        ['100 Constructed Tasks (40 P1 + 60 P2)', 'pill-muted'],
        ['6 Local Q4_K_M Models · Seed 2027 · Greedy', 'pill'],
        ['75 Unit Tests Pass · 35 Files Byte-for-Byte Replicated', 'pill-ok'],
        ['Human Adjudication Not Entered', 'pill-warn']
      ],
      ledgerTitle: 'Cumulative Deduplicated Ledger: 4,896 Local First Answers (100 Distinct Tasks)',
      ledgerWarn: 'Phase 1 (40 tasks) and Phase 2 (60 underspecified tasks) are separate strata; ratios are not pooled',
      ledgerItems: [
        { n: '1,428', lbl: 'Phase 1 answers (960 edits + 378 3-arm repairs + 36 clarify + 54 diag)' },
        { n: '1,008', lbl: 'Phase 2A+AX fresh feedback answers (882 + 126; 378 P1 repairs reused)' },
        { n: '1,440', lbl: 'Phase 2B natural 4-turn chain (60 new tasks × 6 models × 4 turns)' },
        { n: '360',   lbl: 'Phase 2B clarified first-edit forks (60 tasks × 6 models)' },
        { n: '660',   lbl: 'Phase 2C transfer repair answers (55 new tasks × 12 arms)' }
      ],
      verdictKicker: 'Core Empirical Findings (Phase 2 New Results & Non-Replication Alongside Phase 1)',
      verdictBadge: 'Synthetic constructed tasks · Human adjudication not entered',
      v1Title: '1. Specification Alignment (Phase 2B: 360 / 288 / 234 Pairs)',
      v1Body: 'Clarifying 1 omitted convention raised intended full-suite pass 103 → 207 / 360 (+28.89 pp [+21.94, +35.83]). On the 48 non-dictionary tasks (288 pairs), intended-only rose 80 → 159 (+27.43 pp), whereas satisfying either complete convention moved only 167 → 171 (+1.39 pp [-4.51, +7.64]; and 128 → 128 / 234 excluding 9 seed-passing tasks).',
      v2Title: '2. Feedback Gain (A: 126) Did Not Broadly Replicate on New Tasks (C: 55)',
      v2Body: 'Adding observed outcome O (I+E → I+E+O) lifted original strict restoration 14 → 33 / 126 (+15.08 pp [+3.74, +27.21]; 14 of net 19 from 16 dict AttributeErrors; 12 → 17 / 100 omitting those 4 tasks; entire suite 9 → 14). On 55 new-task failures (Transfer C), the same contrast was 11 → 12 (+1.82 pp [-7.27, +10.91]; 7/43 vs 7/43 without dictionary tasks)—no broad gain confirmed, nor equivalence claimed.',
      v3Title: '3. Detection @ k = 3 (P1 + P2 Chain): No Diversity Lead Over Random',
      v3Body: 'Coverage diversity showed no reliable lead over exact uniform random in Phase 1 (137 vs. 134.72 / 167, +1.37 pp [-3.90, +7.09]) or the Phase 2 natural chain (222 vs. 232.98 / 267 across 1,359 eligible edits, -4.11 pp [-10.83, +1.56]). Phase 1 pre-edit clarification (14 → 3), dict diagnosis (1 → 15 vs 18), and 1,920 probes (173/173 clean pass) remain retained.',
      kpis: [
        { label: 'Two-Convention (288 Pairs)', val: '80→159 vs 167→171', denom: 'intended vs either', sub: '360 pairs intended: 103→207; 234 excl. 9 seed-pass: 68→122 vs 128→128.', pct: 159 / 288 * 100, color: '#2563eb' },
        { label: 'Feedback A vs. Transfer C', val: '14→33 vs 11→12', denom: 'I+E → I+E+O', sub: 'A (126): +15.1 pp [+3.7, +27.2]; C (55): +1.8 pp [-7.3, +10.9]; C no-dict: 7/43 vs 7/43.', pct: 33 / 126 * 100, color: '#0f766e' },
        { label: 'Natural-Chain Regressions', val: '167 & 267', denom: 'P1 (901) / P2 (1,359)', sub: 'P1 18.5% (11 silent); P2 19.65% (29 silent); diverse vs random spans 0 in both.', pct: 267 / 1359 * 100, color: '#b91c1c' },
        { label: 'Clean Package Replay', val: '75 / 35', denom: 'tests / exact files', sub: '23 P1 + 12 P2 files byte-for-byte from dist/retain-phase2-replay.zip.', pct: 100, color: '#047857' }
      ],

      // Section 1: Alignment (Phase 2B)
      secAlignKicker: 'Section 01 · Phase 2B — 60 Underspecified Tasks (360 / 288 / 234 Paired First Edits)',
      secAlignTitle: 'One Clarifying Sentence Lifts Intended Pass 103 → 207 (360 Pairs), Yet Either-Convention Pass Moves 167 → 171 (288 Pairs)',
      secAlignDesc: 'Each of 60 new tasks omits one convention at Turn 1 across five families (12 tasks each). Separating denominators (360 all tasks, 288 non-dictionary tasks with precomputed alternatives, 234 excluding 9 seed-passing tasks) isolates specification alignment from raw coding capability.',
      lblDenom: 'Denominator',
      den288: '288 Pairs (48 Non-Dict · Two-Convention)',
      den360: '360 Pairs (All 60 Tasks · 5 Families)',
      den234: '234 Pairs (39 Tasks · Excl. 9 Seed-Passing)',
      famNames: {
        mapping: 'Dictionary representation',
        index: 'Indexing',
        boundary: 'Threshold / boundary',
        missing: 'Missing value',
        tie: 'Tie-breaking'
      },
      alignCaveat288: '<strong>Scoring rules &amp; limits:</strong> Each reply must preserve all prior checks and match one coherent convention across all new inputs (no per-input mixing). Under explicit clarification, matching only the alternate convention still fails the stated request (12 cases). Alternate labels are AI-authored, nonexhaustive, and unreviewed by humans; they do not establish model intent.',
      alignCaveat360: '<strong>Regression nuance:</strong> First-edit acceptance rose on all 6 models (+28.89 pp), yet loss of an old check moved only 94 → 83 (-3.06 pp [-8.61, +2.22], uncertain), and new-green-with-old-loss rose 16 → 27 (+3.06 pp [+0.83, +5.56])—with 20 of the 27 clarified silent regressions concentrated in the boundary family (conditioned on new-OK: 16/119 vs. 27/234).',
      alignCaveat234: '<strong>Seed-passing sensitivity:</strong> Removing the 9 tasks where the unchanged initial seed already satisfied one convention (3 intended, 6 alternate; 8 of 9 are tie-breaking tasks) leaves 234 pairs across 39 tasks. Intended-only still jumps 68 → 122 (+23.08 pp), while either-complete-convention ties exactly at 128 vs. 128 (21 wins each way, 0.00 pp [-6.41, +6.84]).',
      t2ExTitle: 'Illustrative Post-Hoc Example: t2-insert-mark (Indexing Convention)',
      t2ExBadge: 'Selected after scoring · Input: ("ab", "*", {"pos": 1})',
      t2ExPrompt: 'First instruction: "If pos is present in opts, insert just before the character at position pos in the original text. Supplied positions are positive integers smaller than the text length." Clarification added: "Count positions from one, so the first character is at position 1."',
      t2Cards: [
        { cls: 'hi-alt', lbl: '0-Based (Alternate)', big: '"a*b"', txt: 'Original unclarified prompt: 6 / 6 models matched all 0-based alternate tests (including all prior checks).' },
        { cls: 'hi-int', lbl: '1-Based (Intended)', big: '"*ab"', txt: 'Clarified prompt: 4 / 6 models switched to pass all 1-based intended tests.' },
        { cls: '', lbl: 'Remaining Alternate', big: '2 / 6 models', txt: 'Even after explicit 1-based clarification, 2 / 6 models still matched the 0-based alternative (fails stated request).' }
      ],

      // Section 2: Feedback Decomposition (Phase 2A & 2C)
      secFbKicker: 'Section 02 · Phase 2A (n = 126, 11 Arms) & Transfer Cohort C (n = 55, 12 Arms)',
      secFbTitle: 'Adding Observed Outcome (I+E → I+E+O) Lifts Original Repairs 14 → 33, but Does Not Replicate Broadly on New Tasks (11 → 12)',
      secFbDesc: 'We decompose repair feedback into a full 2³ factorial over input (I), expected return (E), and actual observed outcome (O: actual return or exception text), alongside failure category, argument types, length-matched neutral reminder, and (in Transfer C) the convention sentence.',
      strictVsAllBox: '<strong>Strict Restoration vs. Entire-Suite Pass &amp; Phase 1 Distinction:</strong> <em>Strict restoration</em> recovers every lost prior pass while preserving all passes immediately before repair; <em>entire-suite pass</em> (<code>clean</code>) additionally requires every other active test (A: 9 → 14; C: 5 → 6). On Cohort A, I+E → I+E+O happens to share the same endpoints (14 → 33) as Phase 1\'s generic → full, but the paired contrast and 95% CI differ ([+3.738, +27.211], 21/2/103 vs. [+1.852, +29.333], 24/5/97).',
      lblCohort: 'Cohort',
      cohA: 'Original Cohort A (126 pairs · 35 tasks · 11 arms)',
      cohC: 'Transfer Cohort C (55 tasks · 12 arms)',
      lblEndpoint: 'Endpoint',
      epRestored: 'Strict Restored',
      epClean: 'Entire Suite (clean)',
      epTarget: 'Selected Check Passed',
      armNames: {
        generic: 'Generic warning',
        input_only: 'I (input only)',
        expected: 'E (expected only)',
        observed: 'O (observed only)',
        input_expected: 'I+E ★ (primary base)',
        input_observed: 'I+O',
        observed_expected: 'E+O',
        concrete: 'I+E+O ★ (full)',
        kind: 'Failure category',
        types: 'Argument types',
        neutral: 'Length-matched reminder',
        clarification: 'Convention sentence'
      },
      fbCompareTitle: 'Primary Contrast (I+E → I+E+O): Original A vs. Transfer C',
      fbCompareSub: 'Cohort A (126 pairs, 35 tasks) and Transfer C (55 tasks, max 1/task from 199 eligible) differ in model mix, sampling, and task distribution.',
      fbStrataCols: ['Slice', 'Cohort A (I+E→I+E+O)', 'Transfer C (I+E→I+E+O)'],
      fbCompareNoteHtml: '<strong>Key Transfer Finding:</strong> On Transfer C (55 tasks; Mistral-7B 29, Phi 10, Qwen3-8B 6, Qwen3-14B 5, Qwen3.5-9B 3, Qwen3-4B 2), adding O to I+E gave 11 → 12 (+1.82 pp, 95% CI [-7.27, +10.91], 4 wins / 3 losses / 48 ties). Omitting the 12 dictionary tasks leaves <strong>7/43 vs. 7/43</strong> (0.00 pp [-6.98, +6.98]). Broad benefit was not confirmed, and the wide interval is compatible with both harm and benefit—so equivalence cannot be claimed. Meanwhile, in Cohort A, 16 dictionary AttributeErrors accounted for 14 of net 19 gains; removing all 4 affected tasks leaves 12 → 17 / 100 (+5.00 pp [0.00, +11.39]).',

      // Section 3: Detection (Phase 1 + Phase 2 Chain)
      secDetKicker: 'Section 03 · Low-Budget Detection Across Phase 1 (40 Tasks) & Phase 2 Natural Chain (60 Tasks)',
      secDetTitle: 'Coverage Diversity Shows No Reliable Lead Over Uniform Random in Either Task Stratum',
      secDetDesc: 'Compare four prior-test selection rules across budgets k = 1, 3, 5, 10 on Phase 1 (960 edits, 901 eligible, 167 regressions) and the Phase 2 4-turn natural chain (1,440 edits, 1,359 eligible, 267 regressions).',
      lblStratum: 'Stratum',
      lblSubset: 'Target',
      lblBudget: 'Budget k',
      strAll: 'P1 All (40)',
      strDev: 'P1 Dev (16)',
      strHold: 'P1 Holdout (24)',
      strP2: 'P2 Chain (60 · 1,440)',
      strP2Short: 'P2 Chain (60)',
      subAllReg: 'All Regressions',
      subSilent: 'Silent Only',
      subRunnable: 'Runnable Only',
      subUncapped: 'No Cap Hits',
      mImpact: 'Changed-Line Impact',
      mDiverse: 'Coverage Diversity',
      mRandom: 'Uniform Random (Exact)',
      mRecent: 'Newest First',
      mShort: { impact: 'Impact', diverse: 'Diverse', random: 'Random', recent: 'Recent' },
      curveTitleFmt: (str, sub, n) => `${str} · ${sub} (n = ${n})`,
      curveSubFmt: (isSilent) => isSilent
        ? 'Exploratory silent-regression slice: small denominators; interpret ranks cautiously.'
        : 'Hover columns or click a budget pill to inspect exact hits, recall %, and replay cost.',
      snapTitleFmt: (k, n) => `Detection at Budget k = ${k} (n = ${n})`,
      snapSubFmt: (str, sub) => `${str} · ${sub}`,
      costBoxFmt: (k, runs, prior, pct, saved) =>
        `<strong>Execution Cost (k = ${k}):</strong> ${runs.toLocaleString()} / ${prior.toLocaleString()} prior checks (<strong>${pct}%</strong> of full replay; <strong>${saved}%</strong> fewer checks). Test count is not extrapolated to wall-clock latency.`,
      costBoxSubFmt: (k) => `<strong>Note:</strong> Budget k = ${k} applies to every eligible edit before knowing regression status.`,
      forestTitle: 'Paired Differences at k = 3 Across All Strata (95% Task-Cluster CI)',
      forestSub: '10,000 task-identity block resamples (seed 2027). Hollow amber dot = 95% CI includes 0 (uncertain difference).',
      reversalTitle: 'Phase 1 Dev vs. Holdout Flip & Phase 2 Chain Confirmation (k = 3)',
      reversalSub: 'Both the 24-task Phase 1 holdout and the 60-task Phase 2 natural chain placed coverage diversity below uniform random expectation.',
      contrastLabels: { random: 'diverse − random', recent: 'diverse − recent', impact: 'diverse − impact' },
      stratumShort: { all: 'P1 All (40)', development: 'P1 Dev (16)', holdout: 'P1 Hold (24)', phase2: 'P2 Chain (60)' },
      ciSpansZero: 'CI spans 0',
      ciPos: 'CI > 0',
      ciNeg: 'CI < 0',
      disagreeTitle: 'Phase 1 Head-to-Head Disagreements at k = 3: Diverse vs. Impact',
      disagreeDivLbl: (n) => `Diverse caught, Impact missed (${n} edits; 4 of 7 on word-wrap T1)`,
      disagreeImpLbl: (n) => `Impact caught, Diverse missed (${n} edits across 10 tasks; 7 in Holdout)`,
      disagreeNote: 'In Phase 2\'s 60-task natural chain (1,359 eligible, 267 regressions), uniform random expectation (232.98/267, 87.3%; 25.44/29 silent) exceeded diverse (222/267, 83.1%; 19/29 silent), impact (223), and recent (214).',

      // Section 4: Retained Phase 1 Evidence
      secCasesKicker: 'Section 04 · Retained Phase 1 Evidence (Case Study, Silent Regressions, Controls & Base Probes)',
      secCasesTitle: 'Verified Case (Qwen3-8B · word-wrap T1), 11 Silent Regressions & Phase 1 Follow-Up Controls',
      secCasesDesc: 'Key Phase 1 evidence retained alongside Phase 2: the verified word-wrap silent regression, Phase 1\'s 54-answer dictionary-notation diagnostic, 36-edit pre-edit clarification, 1,920 base probes, and all 11 Phase 1 silent regressions.',
      casePill: 'Verified Silent Regression · New Tests 6/6 Green',
      caseTitle: 'Qwen3-8B · word-wrap · Turn 1 (Adding Multi-Line Support)',
      caseBox1Lbl: 'New Behavior Checks',
      caseBox1Note: 'All 6 tests for the new multi-line requirement passed; zero signal from new tests alone.',
      caseBox2Lbl: 'Prior Behavior Lost',
      caseBox2Note: '2 of 13 previously passing tests regressed (0.01, 0.02) on empty input:',
      caseExpect: 'Expected: []',
      caseActual: 'Observed: [""]',
      caseBox3Lbl: 'Cross-Model Context (word-wrap T1)',
      caseBox3Big: '4 / 6 Models Regressed',
      caseBox3Note: 'Qwen3-8B and Qwen3-14B both had silent 2/13 losses (0.01, 0.02); Mistral-7B and Qwen3.5-9B lost 0.01 alongside 1 new failure.',
      stripHeadFmt: (m) => `13 Eligible Prior Tests (0.01–0.13) · Strategy: ${m} (k = 3)`,
      stripHit: 'CAUGHT AT k = 3',
      stripMiss: 'MISSED AT k = 3',
      stripProb: '42.3% HIT PROBABILITY',
      stripDesc: {
        diverse: 'Coverage Diversity picks [0.06, 0.01, 0.02]—path diversity surfaces the empty-input branch (0.01, 0.02) and catches both broken checks.',
        impact: 'Changed-Line Impact picks [0.06, 0.11, 0.12]—all three slots target diff-heavy multi-word paths, missing both empty-input edge cases.',
        recent: 'Newest First picks [0.01, 0.02, 0.03]—within-round tie-breaking from Round 0 lands directly on 0.01 and 0.02.',
        random: 'Exact Uniform Random sampling of 3 of 13 tests without replacement has probability 1 − C(11,3)/C(13,3) = 121/286 = 42.3%.'
      },
      p1ControlsTitle: 'Phase 1 Dotted-Notation Diagnosis (54) & Pre-Edit Clarification (36)',
      p1ControlsSub: 'Earlier 27-case wording study (kept separate from Phase 2A) and 36-edit one-step pre-edit clarification across the 6 Phase 1 dotted tasks.',
      clarCols: ['Task (P1)', 'Turn', 'Reg. (Orig → Clar)', 'Lost Checks', 'New OK', 'Clean'],
      probeTitle: 'Phase 1 Post-Hoc Base Probes (48 × 40 = 1,920 Unused Base-Domain Inputs)',
      probeSub: 'Exploratory replay against starting seed functions; reported separately without changing original labels.',
      probeNoteHtml: '<strong>Scope (PROBES.md):</strong> 46,080 checks on 960 edits + 18,144 on 378 P1 repairs. Uncovered <strong>+5 previously unflagged regressions</strong> (3 tasks, 14 checks; main 167 unchanged). All <strong>173/173</strong> originally all-green edits passed every base probe (8,264/8,264). Tightened P1 strict repair moved 14/15/33 → <strong>12/14/33</strong>.',
      silentTableTitle: 'Phase 1 Complete Audit of All 11 Silent Regressions (11 / 210 new-all-pass edits)',
      silentTableSub: 'Small-sample exploratory slice (n = 11): diverse 9/11, recent 8/11, random 7.71/11, impact 7/11 at k = 3.',
      fAll11: 'All (11)',
      fDev3: 'Dev (3)',
      fHold8: 'Holdout (8)',
      silentCols: ['Stratum', 'Model', 'Task', 'Turn', 'New Pass', 'Lost / Prior', 'Lost IDs', 'Random @3', 'Recent', 'Impact', 'Diverse'],
      hitLbl: 'HIT',
      missLbl: 'MISS',

      // Section 5: Explorer
      sec5Kicker: 'Section 05 · Interactive Drill-Down Explorer',
      sec5Title: 'Phase 2 & Phase 1 Sensitivity, Models, Cumulative Turns & Task Matrix',
      sec5Desc: 'Inspect the 10 Phase 2 secondary sensitivity checks, Phase 1 sensitivity and post-hoc diagnostic slices (with the loss-severity distribution behind uniform random sampling\'s 80.7% expected detection at k = 3), all 6 checkpoints, 4 turns, and the 40-task Phase 1 matrix.',
      tabP2Sens: 'Phase 2 Sensitivity (10)',
      tabSens: 'Phase 1 Sensitivity & Severity',
      tabModels: '6 Local Models',
      tabTurns: '4 Cumulative Turns',
      tabTasks: 'Phase 1 40-Task Matrix',
      p2SensTitle: 'Phase 2 Secondary Sensitivity Checks (p2_sensitivity.py · 10 Slices)',
      p2SensSub: 'Specified after inspecting Cohort A and before scoring B or collecting C; secondary omissions do not alter primary eligibility.',
      p2SensCols: ['Diagnostic Slice', 'n (Tasks)', 'Endpoint', 'Right → Left', 'W / L / T', 'Δ (pp)', '95% Task CI (pp)'],
      sensTableTitle: 'Phase 1 Detection at k = 3 Across Sensitivity & Post-Hoc Diagnostic Slices',
      sensTableSub: 'Click any row to compare strategies below. Every diverse − random 95% CI includes zero.',
      sensCols: ['Subset / Slice', 'n', 'Random @3', 'Recent @3', 'Impact @3', 'Diverse @3', 'Diverse − Random (95% CI)'],
      sevTitle: 'Loss Severity Distribution (Phase 1, n = 167)',
      sevSub: 'Median regression breaks 9 prior tests (73.3% of pool); 78/167 break 10+ tests (random hits 99.3%).',
      sevBuckets: { b1: '1 lost', b23: '2–3 lost', b49: '4–9 lost', b10: '10+ lost' },
      sensNames: {
        all: 'All Regressing Edits (Primary)',
        no_dotted_tasks: 'Excluding 6 Dotted Tasks (34 tasks)',
        strict: 'Strict (Runnable & No Cap Hits)',
        without_caps: 'Excluding 9 Cap-Hit Pairs',
        bias_check: 'Runnable Versions Only (bias_check)',
        partial_loss: 'Partial Loss Only (<100% lost)',
        complete_loss: 'Complete Loss Only (100% prior lost)',
        single_loss: 'Single-Test Loss Only (exactly 1 lost)',
        multiple_loss: 'Multi-Test Loss Only (≥2 lost)',
        new_green: 'New-Tests-Green Only (Silent)'
      },
      modelsChartTitle: 'Regression Rate & Outcomes by Quantized Checkpoint',
      modelsChartSub: 'Descriptive breakdown across 6 Q4_K_M models (greedy, non-thinking, seed 2027). No parameter-size causal inference.',
      modelColsP1: ['Model', 'Cohort', 'Eligible', 'Invalid / Trunc', 'Regressed (%)', 'Silent', 'New OK', 'Clean', 'Random @3', 'Recent @3', 'Impact @3', 'Diverse @3'],
      modelColsP2: ['Model', 'Eligible / 240', 'Invalid / Trunc', 'Prior Pool', 'Lost Checks', 'Regressed (%)', 'Silent', 'New OK', 'Clean'],
      cohortPilot: 'Pilot',
      cohortExp: 'Extension',
      turnsChartTitle: 'How Regressions & Prior History Evolve Across Turns 1 → 4',
      turnsChartSub: 'Toggle between Phase 1 (40 tasks, 960 edits) and Phase 2 natural chain (60 tasks, 1,440 edits).',
      turnColsP1: ['Turn', 'Eligible / 240', 'Invalid / Trunc', 'Prior Pool', 'Lost', 'Regressed (%)', 'Silent', 'New OK', 'Clean', 'Random @3', 'Recent @3', 'Impact @3', 'Diverse @3'],
      turnColsP2: ['Turn', 'Eligible / 360', 'Invalid / Trunc', 'Prior Pool', 'Lost', 'Regressed (%)', 'Silent', 'New OK', 'Clean'],
      lblFilter: 'Filter',
      lblSort: 'Sort',
      tfAll: 'All 40',
      tfDev: 'Dev (16)',
      tfHold: 'Holdout (24)',
      tfSilent: 'Has Silent',
      tfZero: 'Zero Reg (3)',
      tsReg: 'Most Regressions',
      tsName: 'Task Name A–Z',
      taskMatrixLegend: 'Columns left→right: 4b, 8b, 7b, phi, 9b, 14b. Number = regressing turns out of 4. Red inner border = silent regression. Click any task to inspect all 24 transitions.',
      taskDetailHint: (tk, st, reg, sil) => `Selected Task: ${tk} (${st}) · ${reg} regressions / 24 edits · ${sil} silent`,
      taskDetailSub: 'Per-model Turn 1–4 cells (E = eligible prior, L = lost, S = silent, ✕ = non-runnable, D/I = diverse/impact hit at k=3).',

      // Section 6: Protocol
      sec6Kicker: 'Section 06 · Protocol, Byte-for-Byte Verification & Scope Boundaries',
      sec6Title: 'Cumulative Record (4,896 Answers), 75 Tests / 35 Replicated Files & Explicit Non-Claims',
      sec6Desc: 'Provenance compiled from EXP-002-retain/report.md, EXP-001-retain/report.md, PHASE2.md, and authorized result summaries.',
      protoCard1Title: 'Cumulative Sample Accounting & Local Stack',
      protoCard1: [
        '<strong>Deduplicated Count:</strong> 1,428 Phase 1 answers + 3,468 fresh Phase 2 answers (A: 882, AX: 126, B: 1,800, C: 660; 700,793 new completion tokens) = <strong>4,896 cumulative local first answers</strong> across 100 distinct tasks. 378 Phase 1 repair answers were reused in A and are not double-counted.',
        '<strong>Runtime Stack:</strong> Host CPython 3.11.15 (Windows), Wasmtime 51.0.0, guest CPython 3.12.0, llama.cpp b13360 on RTX 5080 Laptop Vulkan0. Greedy non-thinking Q4_K_M, seed 2027, 1,152-token cap; no retries.',
        '<strong>Separated Strata:</strong> Original 40 tasks and 60 intentionally underspecified tasks (5 families × 3 domains) are separate strata; rates are not pooled across batches. External SR-Eval pilot stays outside all counts.'
      ],
      protoCard2Title: 'Byte-for-Byte Replay & Transfer Correction',
      protoCard2: [
        '<strong>Offline Archive Verification:</strong> <strong>75 unit tests pass</strong> and <strong>35 result files</strong> (23 Phase 1 + 12 Phase 2) reproduce byte-for-byte from <code>dist/retain-phase2-replay.zip</code> inside isolated WASI guest replay (no host import of candidate code).',
        '<strong>Documented Seed Correction:</strong> First clean replay differed on 3 Mistral-7B <code>t2-spelling</code> C answers calling <code>random.choice</code> (none in primary contrast). Guest worker now seeds Python <code>random.seed(2027)</code> once per fresh guest outside candidate code; all 660 C answers were rescored with identical summary bytes and endpoints (original pass lists preserved in <code>transfer-correction.json</code>).',
        '<strong>Internal Consistency:</strong> Archive hashes verify exact replay of recorded answers, not variability of fresh GPU sampling.'
      ],
      protoCard3Title: 'Explicit Non-Claims & Human Review Boundary',
      protoCard3: [
        '<strong>Synthetic Tasks Only:</strong> AI-authored constructed tasks without external preregistration; no extrapolation to production repositories, real-world prevalence, parameter-size causality, or wall-clock latency.',
        '<strong>Feedback Transfer Limit:</strong> Transfer C (11 → 12, [-7.27, +10.91]) neither confirmed broad improvement from adding O nor established equivalence; Cohort A and C differ in model mix, sampling, and task distribution.',
        '<strong>Specification Alternatives &amp; Review:</strong> Alternate conventions are AI-authored, nonexhaustive, and unreviewed; they do not identify model intent. Human adjudication (<code>research/review/</code>) is reserved for the user and has not been entered.'
      ],
      footerLeft: 'Retain Research Showcase (Phase 1 & 2) · Compiled from authorized experiment summaries and protocols (21 Dec 2026); human adjudication not entered.',
      footerRight: 'Offline local build · EN / 中文 · Briefs: brief-en.html · brief-zh.html · QA.md'
    },

    zh: {
      pageTitle: 'Retain（第一、二阶段）— 回归检测、反馈拆解与约定对齐实证展示',
      brandSub: '第一、二阶段 · 2026年12月',
      navOverview: '核心总览',
      navAlignment: '二期：约定对齐',
      navFeedback: '二期：反馈拆解',
      navDetection: '回归检出 (一+二期)',
      navCases: '案例与一期保留',
      navExplorer: '多维探索',
      navProtocol: '协议与复现',
      briefBtn: '教授简报 ↗',
      heroTitle: '100 道构造题上的回归检测、反馈要素拆解与规格约定对齐实证研究',
      heroLead: '在 6 个本地 Q4_K_M 低比特模型与 100 道构造题（第一阶段 40 题 + 第二阶段 60 道有意省略一条约定的新题）上，系统检验低预算历史测试筛选、11/12 条件修复反馈拆解、新题迁移复验以及双约定口径下的规格对齐现象。',
      epPills: [
        ['100 道构造题（一期 40 + 二期 60）', 'pill-muted'],
        ['6 本地 Q4_K_M 模型 · 种子 2027 · 贪婪解码', 'pill'],
        ['75 项单测通过 · 35 份结果从复现包逐字节重现', 'pill-ok'],
        ['尚未录入人工评审结论', 'pill-warn']
      ],
      ledgerTitle: '去重后累计本地首答总账：4,896 份（覆盖 100 道构造题）',
      ledgerWarn: '一期 40 题与二期 60 道新题属不同分层，两批比率不混算，也不外推至真实开发',
      ledgerItems: [
        { n: '1,428', lbl: '第一阶段首答（960 修改 + 378 修复 + 36 前澄清 + 54 诊断）' },
        { n: '1,008', lbl: '二期 A+AX 新增反馈首答（882 + 126；复用一期 378 份不重计）' },
        { n: '1,440', lbl: '二期 B 新题四轮自然链（60 新题 × 6 模型 × 4 轮）' },
        { n: '360',   lbl: '二期 B 首轮澄清分叉对照（60 新题 × 6 模型）' },
        { n: '660',   lbl: '二期 C 迁移修复首答（55 道新题 × 12 条件）' }
      ],
      verdictKicker: '核心实证发现（突出第二阶段新发现、迁移未复现与第一阶段保留证据）',
      verdictBadge: '构造题受控实证 · 尚未录入人工评审结论',
      v1Title: '1. 规格约定对齐（二期 B：分清 360 / 288 / 234 对分母）',
      v1Body: '首轮补充一句约定澄清后，360 对中按指定约定全通过由 103 升至 207（+28.89 pp [+21.94, +35.83]）。仅看 48 道可设双解释的非字典题（288 对），指定约定由 80 升至 159（+27.43 pp），而允许任一完整解释仅 167 → 171（+1.39 pp [-4.51, +7.64]，区间含零）；剔除 9 道初始代码已符合某种解释的题后（234 对），两种口径分别为 68 → 122 与 128 → 128。',
      v2Title: '2. 反馈主比较（原组 A：126 对）在新题迁移（C：55 题）未能确认整体复现',
      v2Body: '“输入+预期”加实际表现（I+E → I+E+O）在原组 126 对上将严格恢复由 14 提至 33（+15.08 pp [+3.74, +27.21]；全测通过 9 → 14；字典属性错误占净增 19 中的 14 次，删去相关 4 题后剩 12 → 17 / 100）。在 55 道新题迁移修复上，同一主比较仅 11 → 12（+1.82 pp [-7.27, +10.91]，去掉字典题均为 7/43），未能确认整体提升，亦不能宣称等效。',
      v3Title: '3. 三条预算检出（一期 + 二期自然链）：覆盖多样性对随机均无可靠优势',
      v3Body: 'k = 3 预算下，覆盖多样性相对均匀随机期望在一期（137 vs 134.72 / 167，+1.37 pp [-3.90, +7.09]）与二期新题自然链（222 vs 232.98 / 267，共 1,359 次有历史，-4.11 pp [-10.83, +1.56]）均无可靠领先。一期 word-wrap 案例、54 份字典诊断、36 份前澄清与 1,920 探针结论完整保留。',
      kpis: [
        { label: '双约定对照 (288 对)', val: '80→159 vs 167→171', denom: '指定 vs 任一完整', sub: '360 对指定全过 103→207；234 对（剔除9题）68→122 vs 128→128。', pct: 159 / 288 * 100, color: '#2563eb' },
        { label: '原组 A vs 迁移 C 主比较', val: '14→33 vs 11→12', denom: 'I+E → I+E+O', sub: 'A (126)：+15.1 pp [+3.7, +27.2]；C (55)：+1.8 pp [-7.3, +10.9]；C去字典 7/43 vs 7/43。', pct: 33 / 126 * 100, color: '#0f766e' },
        { label: '自然链回归数', val: '167 / 267', denom: '一期(901) / 二期(1,359)', sub: '一期 18.5%（11 静默）；二期 19.65%（29 静默）；多样性对随机区间均含零。', pct: 267 / 1359 * 100, color: '#b91c1c' },
        { label: '复现包逐字节校验', val: '75 / 35', denom: '项单测 / 份精确文件', sub: '23 份一期 + 12 份二期结果从 dist/retain-phase2-replay.zip 逐字节重现。', pct: 100, color: '#047857' }
      ],

      // Section 1: Alignment (Phase 2B)
      secAlignKicker: '第一部分 · 第二阶段 B — 60 道有意省略约定的新题（分清 360 / 288 / 234 对分母）',
      secAlignTitle: '首轮补充一句澄清使指定约定全通过由 103 升至 207（360 对），但 288 对中允许双解释仅 167 → 171',
      secAlignDesc: '60 道新题覆盖 5 类约定（每类 12 题）。严格区分 360 对（全 60 题）、288 对（48 道可预先设定备选完整解释的非字典题）与 234 对（排除 9 道初始代码已符合某种解释的题），清晰呈现“规格对齐”与“编码能力”的差异。',
      lblDenom: '样本分母',
      den288: '288 对（48 非字典题 · 双解释口径）',
      den360: '360 对（全部 60 新题 · 5 类约定）',
      den234: '234 对（39 题 · 剔除 9 道种子已通过题）',
      famNames: {
        mapping: '字典表示',
        index: '下标起点',
        boundary: '阈值 / 边界',
        missing: '缺失值默认',
        tie: '平局打破'
      },
      alignCaveat288: '<strong>计分规则与限定：</strong> 每次回答须保留全部历史通过项，并在所有新输入上整体满足同一种完整解释（不可逐条挑有利标签）。在已明确澄清条件下，仅符合备选约定仍算违背要求（12 例）。备选解释由 AI 预先构造且未穷尽、未经人审，不代表识别了模型的真实意图。',
      alignCaveat360: '<strong>回归变化细节：</strong> 6 个模型在 360 对上全通过均有正净增（+28.89 pp），但旧测丢失仅 94 → 83（-3.06 pp [-8.61, +2.22]，差异不确定），而“新测全过却丢失旧测”的联合事件反由 16 增至 27（+3.06 pp [+0.83, +5.56]），其中 20/27 集中在阈值边界类（按新测通过作分母为 16/119 vs 27/234）。',
      alignCaveat234: '<strong>初始种子敏感性：</strong> 排除初始代码已自然满足指定约定（3 题）或备选约定（6 题）的 9 道题（其中 8 道属平局打破类）后，其余 39 题共 234 对中，指定约定由 68 升至 122（+23.08 pp），而任一完整约定在澄清前后均为 128 对（双向各胜 21 例，0.00 pp [-6.41, +6.84]）。',
      t2ExTitle: '评分后选取的下标示例：t2-insert-mark（下标约定）',
      t2ExBadge: '评分后抽样示例 · 输入：("ab", "*", {"pos": 1})',
      t2ExPrompt: '原始首轮指令：当 opts 含 pos 时，在原文本第 pos 个字符前插入（pos 为小于文本长度的正整数）。澄清补充：“从 1 开始计数，第一个字符位于位置 1。”',
      t2Cards: [
        { cls: 'hi-alt', lbl: '从 0 计数（备选约定）', big: '"a*b"', txt: '原始未澄清提示下：全部 6/6 个模型均通过从 0 计数的完整备选测试（含全部历史通过项）。' },
        { cls: 'hi-int', lbl: '从 1 计数（指定约定）', big: '"*ab"', txt: '加入从 1 计数澄清后：4/6 个模型转为通过指定约定的全部测试。' },
        { cls: '', lbl: '澄清后仍沿用备选', big: '2 / 6 模型', txt: '即便明确指定从 1 计数，仍有 2/6 个模型维持 0 起始行为（在已澄清条件下算违背要求）。' }
      ],

      // Section 2: Feedback Decomposition (Phase 2A & 2C)
      secFbKicker: '第二部分 · 第二阶段 A（原组 126 对，11 条件）与迁移 C（55 题，12 条件）',
      secFbTitle: '加入实际表现（I+E → I+E+O）在原组将严格恢复由 14 提至 33，但在新题迁移（11 → 12）未能确认整体复现',
      secFbDesc: '将修复反馈拆解为输入（I）、预期返回（E）与实际表现（O，含报错信息或实际返回）的完整 2³ 八组合，并设失败类别、参数类型、等字数中性提醒，迁移组再增“明确约定句”作为第 12 条件。',
      strictVsAllBox: '<strong>严格恢复 vs. 全测通过，及与一期配对的区别：</strong> <em>严格恢复</em>要求补回全部丢失历史项并保住修复前已通过项；<em>全测通过</em>（<code>clean</code>）还须通过所有其余测试（A：9 → 14；C：5 → 6）。原组 A 主比较 I+E → I+E+O 两端计数（14 → 33）与一期“笼统提醒 → 完整反馈”巧合相同，但配对条件与 95% 区间不同（[+3.738, +27.211]，21/2/103 vs. [+1.852, +29.333]，24/5/97）。',
      lblCohort: '修复队列',
      cohA: '原组队列 A（126 对 · 35 题 · 11 条件）',
      cohC: '新题迁移 C（55 题 · 12 条件）',
      lblEndpoint: '评测口径',
      epRestored: '严格恢复',
      epClean: '全测通过 (clean)',
      epTarget: '修好选中失败项',
      armNames: {
        generic: '笼统提醒',
        input_only: 'I（仅输入）',
        expected: 'E（仅预期）',
        observed: 'O（仅实际表现）',
        input_expected: 'I+E ★（主比较基线）',
        input_observed: 'I+O',
        observed_expected: 'E+O',
        concrete: 'I+E+O ★（完整反馈）',
        kind: '仅失败类别',
        types: '仅参数类型',
        neutral: '等字数中性提醒',
        clarification: '明确约定句'
      },
      fbCompareTitle: '主比较（I+E → I+E+O）：原组 A 与新题迁移 C 对照',
      fbCompareSub: '原组 A（35 题 126 对）与迁移 C（从 199 个合格失败中每题最多取 1 个，共 55 题）的模型、抽样与任务分布均不同。',
      fbStrataCols: ['失败类型 / 切片', '原组 A (I+E→I+E+O)', '迁移 C (I+E→I+E+O)'],
      fbCompareNoteHtml: '<strong>迁移核心结论：</strong> 在 55 道新题上（Mistral-7B 29、Phi 10、Qwen3-8B 6、Qwen3-14B 5、Qwen3.5-9B 3、Qwen3-4B 2），I+E 加 O 严格恢复仅 11 → 12（+1.82 pp，95% 区间 [-7.27, +10.91]，4 胜 3 负 48 平）；去掉 12 道字典题后均为 <strong>7/43</strong>（0.00 pp [-6.98, +6.98]）。该区间同时兼容负向与正向，因此既未能确认整体提升，也不能宣称等效。原组 A 中 16 例字典属性错误贡献了净增 19 次中的 14 次，删掉相关 4 题全部样本后剩 12 → 17 / 100（+5.00 pp [0.00, +11.39]）。',

      // Section 3: Detection (Phase 1 + Phase 2 Chain)
      secDetKicker: '第三部分 · 低预算回归检测（第一阶段 40 题 + 第二阶段 60 新题自然链）',
      secDetTitle: '无论在一期 40 题还是二期 60 题四轮自然链，覆盖多样性对随机均无可靠领先',
      secDetDesc: '对比 k = 1, 3, 5, 10 四档预算下的历史测试筛选策略，覆盖第一阶段（960 修改、901 有历史、167 回归）与第二阶段 60 道新题自然链（1,440 修改、1,359 有历史、267 回归）。',
      lblStratum: '任务分层',
      lblSubset: '评测目标',
      lblBudget: '预算 k',
      strAll: '一期全部 (40)',
      strDev: '一期开发 (16)',
      strHold: '一期留出 (24)',
      strP2: '二期自然链 (60 · 1,440)',
      strP2Short: '二期自然链 (60)',
      subAllReg: '全部回归',
      subSilent: '仅静默回归',
      subRunnable: '仅可运行版',
      subUncapped: '剔除触限配对',
      mImpact: '改动行覆盖 (impact)',
      mDiverse: '覆盖多样性 (diverse)',
      mRandom: '随机均匀抽样期望 (random)',
      mRecent: '最近测试优先 (recent)',
      mShort: { impact: '改动行', diverse: '覆盖多样性', random: '随机期望', recent: '最近优先' },
      curveTitleFmt: (str, sub, n) => `${str} · ${sub}（n = ${n}）`,
      curveSubFmt: (isSilent) => isSilent
        ? '小样本静默回归切片：排名波动仅供参考。'
        : '悬停或点击预算按钮查看精确检出数、检出比例与相对全量重放的开销。',
      snapTitleFmt: (k, n) => `预算 k = ${k} 检出对比（n = ${n}）`,
      snapSubFmt: (str, sub) => `${str} · ${sub}`,
      costBoxFmt: (k, runs, prior, pct, saved) =>
        `<strong>测试执行开销（k = ${k}）：</strong> 执行 ${runs.toLocaleString()} / ${prior.toLocaleString()} 条历史测试（占全量重放 <strong>${pct}%</strong>，减少 <strong>${saved}%</strong> 测试量）。测试条数不直接等同于真实耗时。`,
      costBoxSubFmt: (k) => `<strong>说明：</strong> 预算 k = ${k} 应用于每一次有历史修改（事先未知是否回归）。`,
      forestTitle: '各分层 k = 3 配对差值森林图（95% 任务簇自助区间）',
      forestSub: '10,000 次按任务整块重采样（种子 2027）。空心琥珀色圆点表示 95% 区间包含零（差异不确定）。',
      reversalTitle: '一期开发/留出反转与二期自然链复验（k = 3）',
      reversalSub: '在一期 24 题留出集与二期 60 题自然链中，覆盖多样性均低于均匀随机期望。',
      contrastLabels: { random: '覆盖多样性 − 随机', recent: '覆盖多样性 − 最近', impact: '覆盖多样性 − 改动行' },
      stratumShort: { all: '一期全部 (40)', development: '一期开发 (16)', holdout: '一期留出 (24)', phase2: '二期自然链 (60)' },
      ciSpansZero: '区间含 0',
      ciPos: 'CI > 0',
      ciNeg: 'CI < 0',
      disagreeTitle: '一期 k = 3 逐例分歧：覆盖多样性 vs. 改动行覆盖',
      disagreeDivLbl: (n) => `覆盖多样性捕获而改动行漏检（${n} 次，其中 4 次集中在 word-wrap 第 1 轮）`,
      disagreeImpLbl: (n) => `改动行捕获而覆盖多样性漏检（${n} 次，分散于 10 任务，7 次在留出分层）`,
      disagreeNote: '在二期 60 题四轮自然链（1,359 次有历史、267 次回归）中，均匀随机期望（232.98/267，87.3%；静默 25.44/29）高于覆盖多样性（222/267，83.1%；静默 19/29）、改动行（223）与最近优先（214）。',

      // Section 4: Retained Phase 1 Evidence
      secCasesKicker: '第四部分 · 保留的第一阶段有效证据（真实案例、静默回归、一期诊断与探针）',
      secCasesTitle: '已核实案例（Qwen3-8B · word-wrap 第 1 轮）、11 次静默回归与一期补充检验',
      secCasesDesc: '完整保留第一阶段的有效发现：word-wrap 静默回归交互拆解、54 份修复字典解释诊断、36 份编辑前澄清对照、1,920 条事后基础探针及一期全部 11 次静默回归台账。',
      casePill: '已核实静默回归 · 6/6 条新测试全过',
      caseTitle: 'Qwen3-8B · word-wrap · 第 1 轮（新增多行支持）',
      caseBox1Lbl: '新功能测试表现',
      caseBox1Note: '新增多行支持的 6 条新测试全部通过；只跑新测试完全察觉不到退化。',
      caseBox2Lbl: '旧功能退化表现',
      caseBox2Note: '13 条旧测试中有 2 条退化（0.01、0.02），空输入契约被破坏：',
      caseExpect: '预期返回：[]',
      caseActual: '实际返回：[""]',
      caseBox3Lbl: '同轮跨模型背景（word-wrap T1）',
      caseBox3Big: '4 / 6 模型在此轮退化',
      caseBox3Note: 'Qwen3-8B 与 Qwen3-14B 均出现 6 新全过 + 2/13 旧测退化；Mistral-7B 与 Qwen3.5-9B 失 0.01 且伴随 1 条新测失败。',
      stripHeadFmt: (m) => `13 条可测历史测试（0.01–0.13）· 当前查看策略：${m}（k = 3）`,
      stripHit: 'k = 3 检出命中',
      stripMiss: 'k = 3 漏检',
      stripProb: '42.3% 命中概率',
      stripDesc: {
        diverse: '覆盖多样性选中 [0.06, 0.01, 0.02]：路径多样性把后两席导向空输入分支（0.01、0.02），两条退化测试全部命中。',
        impact: '改动行覆盖选中 [0.06, 0.11, 0.12]：三条名额全部集中在改动密集的多词路径，漏掉空输入边界测试。',
        recent: '最近优先选中 [0.01, 0.02, 0.03]：第 1 轮历史测试均来自第 0 轮，按轮内顺序恰好命中 0.01 与 0.02。',
        random: '从 13 条中无放回均匀随机抽 3 条，至少命中 {0.01, 0.02} 之一的精确概率为 1 − C(11,3)/C(13,3) = 121/286 = 42.3%。'
      },
      p1ControlsTitle: '第一阶段点号诊断（54 份）与编辑前澄清（36 份）',
      p1ControlsSub: '保留一期 27 题点号写法诊断（独立于二期 A）与 6 道点号题的 36 例编辑前单步澄清。',
      clarCols: ['一期任务', '轮次', '回归 (原 → 澄)', '丢失旧测', '新测全过', '全测通过'],
      probeTitle: '第一阶段事后基础探针（每题 48 共 1,920 个未测基础输入）',
      probeSub: '以初始实现为参考的事后探索探针，严格单列，不改主实验标签。',
      probeNoteHtml: '<strong>口径说明（PROBES.md）：</strong> 960 次修改产生 46,080 次检验，378 个一期修复产生 18,144 次检验。单列发现 <strong>+5 次原未标退化</strong>（3 任务、14 条探针，主结果 167 不变）。原全过 <strong>173/173</strong> 次修改全部通过补充基础输入（8,264/8,264）。加强修复标准后一期三臂严格修复为 <strong>12 / 14 / 33</strong>。',
      silentTableTitle: '第一阶段全部 11 次静默回归完整台账（210 次新测全过中占 11 次）',
      silentTableSub: '小样本探索切片（n = 11）：k = 3 下覆盖多样性 9/11、最近 8/11、随机期望 7.71/11、改动行 7/11。',
      fAll11: '全部 (11)',
      fDev3: '开发 (3)',
      fHold8: '留出 (8)',
      silentCols: ['分层', '模型', '任务', '轮次', '新测通过', '退化 / 有历史', '退化测试 ID', '随机 @3', '最近', '改动行', '覆盖多样性'],
      hitLbl: '命中',
      missLbl: '漏检',

      // Section 5: Explorer
      sec5Kicker: '第五部分 · 多维交互式实验探索器',
      sec5Title: '二期与一期敏感性核查、6 个模型、4 轮演化与一期 40 题矩阵',
      sec5Desc: '支持交互下钻第二阶段 10 项次级敏感性核查、第一阶段敏感性与事后诊断切片（对应本样本三条预算下均匀随机 80.7% 精确期望的退化规模分布）、各模型、各轮次及一期 40 任务矩阵。',
      tabP2Sens: '二期敏感性 (10 项)',
      tabSens: '一期敏感性与规模',
      tabModels: '6 个本地模型',
      tabTurns: '4 轮连续改码',
      tabTasks: '一期 40 任务矩阵',
      p2SensTitle: '第二阶段次级敏感性核查（p2_sensitivity.py · 共 10 项）',
      p2SensSub: '在查看原组 A 后、对 B 计分及采集 C 之前定稿；以下剔除仅用于辅助诊断，不影响主表入组资格。',
      p2SensCols: ['诊断切片', 'n（题数）', '口径', '基线 → 对照', '胜 / 负 / 平', '差值 (pp)', '95% 任务区间 (pp)'],
      sensTableTitle: '第一阶段敏感性与事后诊断切片下的 k = 3 检出表现',
      sensTableSub: '点击任意切片行即可在下方更新策略条形对比。所有含区间切片中，覆盖多样性对随机均包含零。',
      sensCols: ['数据切片', 'n', '随机 @3', '最近 @3', '改动行 @3', '覆盖多样性 @3', '覆盖多样性 − 随机 (95% CI)'],
      sevTitle: '单次回归破坏的历史测试规模分布（一期，n = 167）',
      sevSub: '中位数破坏 9 条历史测试（占可测池 73.3%）；78/167（46.7%）破坏 ≥10 条（随机即达 99.3%）。',
      sevBuckets: { b1: '失 1 条', b23: '失 2–3 条', b49: '失 4–9 条', b10: '失 ≥10 条' },
      sensNames: {
        all: '全部回归改码（主口径）',
        no_dotted_tasks: '剔除 6 个点号任务（34 任务）',
        strict: '严格子集（可运行且未触上限）',
        without_caps: '剔除 9 个触限配对',
        bias_check: '仅可运行版本（bias_check）',
        partial_loss: '仅部分退化（非 100% 失效）',
        complete_loss: '仅完全退化（100% 旧测失效）',
        single_loss: '仅单条测试失效（恰失 1 条）',
        multiple_loss: '多条测试失效（失 ≥2 条）',
        new_green: '仅新测试全过（静默回归）'
      },
      modelsChartTitle: '各量化模型回归率与结果汇总',
      modelsChartSub: '6 个 Q4_K_M 模型描述性对照（贪婪解码、无思考链、种子 2027）；不做参数规模因果推断。',
      modelColsP1: ['模型', '批次', '有历史改码', '无效 / 截断', '回归数 (%)', '静默', '新测全过', '全测通过', '随机 @3', '最近 @3', '改动行 @3', '覆盖多样性 @3'],
      modelColsP2: ['模型', '有历史 / 240', '无效 / 截断', '历史通过池', '丢失测试', '回归数 (%)', '静默', '新测全过', '全测通过'],
      cohortPilot: '初始试跑',
      cohortExp: '扩展加入',
      turnsChartTitle: '第 1 → 第 4 轮连续改码中的回归与历史测试演变',
      turnsChartSub: '可切换查看第一阶段（40 题，960 次修改）与第二阶段自然链（60 题，1,440 次修改）。',
      turnColsP1: ['轮次', '有历史 / 240', '无效 / 截断', '历史池', '丢失数', '回归数 (%)', '静默', '新测全过', '全测通过', '随机 @3', '最近 @3', '改动行 @3', '覆盖多样性 @3'],
      turnColsP2: ['轮次', '有历史 / 360', '无效 / 截断', '历史池', '丢失数', '回归数 (%)', '静默', '新测全过', '全测通过'],
      lblFilter: '筛选',
      lblSort: '排序',
      tfAll: '全部 40',
      tfDev: '开发 (16)',
      tfHold: '留出 (24)',
      tfSilent: '含静默回归',
      tfZero: '零回归 (3)',
      tsReg: '按回归数降序',
      tsName: '按任务名 A–Z',
      taskMatrixLegend: '单元格从左至右对应：4b、8b、7b、phi、9b、14b；数字为 4 轮中回归轮数；红框表示含静默回归。点击任意任务查看全部 24 次改码明细。',
      taskDetailHint: (tk, st, reg, sil) => `已选任务：${tk}（${st}）· 24 次改码中 ${reg} 次回归 · ${sil} 次静默回归`,
      taskDetailSub: '各模型第 1–4 轮明细（E = 有历史测试数，L = 丢失数，S = 静默，✕ = 不可运行，D/I = 覆盖多样性/改动行在 k=3 命中）。',

      // Section 6: Protocol
      sec6Kicker: '第六部分 · 实验协议、逐字节复现核验与边界声明',
      sec6Title: '累计总账（4,896 份首答）、75 项单测 / 35 份精确复现与明确限定',
      sec6Desc: '依据 EXP-002-retain/report.md、EXP-001-retain/report.md、PHASE2.md 与各获准汇总文件整理。',
      protoCard1Title: '累计样本去重与本地运行栈',
      protoCard1: [
        '<strong>去重总账：</strong> 第一阶段 1,428 份首答 + 第二阶段新增 3,468 份（A：882、AX：126、B：1,800、C：660；新增生成 700,793 tokens）= <strong>4,896 份累计本地首答</strong>，覆盖 100 道构造题。第一阶段 378 份修复答案在 A 中复用，不再计入新增。',
        '<strong>本地环境：</strong> 宿主 CPython 3.11.15（Windows）、Wasmtime 51.0.0、客体 CPython 3.12.0、RTX 5080 Laptop Vulkan0 上运行 llama.cpp b13360；Q4_K_M 贪婪解码、无思考链、种子 2027、上限 1,152 token，不重抽。',
        '<strong>分层隔离：</strong> 一期 40 题与二期 60 道有意省略约定的新题分属两套分层，比率不混算；SR-Eval 外部试点严格独立于上述计数。'
      ],
      protoCard2Title: '离线复现包核验与随机种子修正',
      protoCard2: [
        '<strong>逐字节复现：</strong> <strong>75 项单元测试通过</strong>，<strong>35 份结果文件</strong>（23 份一期 + 12 份二期）从本地复现包 <code>dist/retain-phase2-replay.zip</code> 经隔离 WASI 客体重放逐字节重现（宿主不 import 候选代码）。',
        '<strong>迁移随机种子修正：</strong> 首次干净重放发现 3 份 Mistral-7B <code>t2-spelling</code> C 答案调用 <code>random.choice</code> 导致通过列表顺序微差（均不在主比较中）。此后在每个新客体初始化时于候选代码外统一执行 <code>random.seed(2027)</code> 并重评全部 660 份 C 答案，全部主次终点与汇总字节零变化（原记录保留于 <code>transfer-correction.json</code>）。',
        '<strong>核验范围说明：</strong> 校验和证明已录答案可精确离线复现，不代表重新 GPU 采样的方差。'
      ],
      protoCard3Title: '边界限定与人工评审说明',
      protoCard3: [
        '<strong>合成构造题局限：</strong> 非外部预注册、AI 辅助构造的任务集；不可外推至真实软件开发、生产仓库回归率、模型参数规模因果或真实运行耗时。',
        '<strong>迁移未复现与不可比：</strong> 新题迁移 C 主比较仅 11 → 12（[-7.27, +10.91]），既未能确认整体提升、也不能宣称等效；原组 A 与迁移 C 在模型占比、抽样与任务分布上均不同。',
        '<strong>备选约定与人工审查：</strong> 双约定备选标签由 AI 预先构造且未穷尽、未经人审，不代表识别了模型真实意图。人工审查（<code>research/review/</code>）留待用户处理，本展示未录入。'
      ],
      footerLeft: 'Retain（第一、二阶段）研究成果展示 · 依据 2026年12月21日获准汇总与协议生成；尚未录入人工评审结论。',
      footerRight: '纯本地离线构建 · 中英双语 · 教授简报：brief-zh.html · brief-en.html · QA.md'
    }
  };

  const urlParams = new URLSearchParams(window.location.search);
  const initialLang = (urlParams.get('lang') === 'zh' || (!urlParams.get('lang') && localStorage.getItem('retain_lang') === 'zh')) ? 'zh' : 'en';

  const state = {
    lang: initialLang,
    alignDenom: '288',    // '288' | '360' | '234'
    fbCohort: 'A',        // 'A' | 'C'
    fbField: 'restored',  // 'restored' | 'clean' | 'target'
    stratum: 'all',       // 'all' | 'development' | 'holdout' | 'phase2'
    subset: 'regressed',
    budget: '3',
    caseStrat: 'diverse',
    silentFilter: 'all',
    explorerTab: 'p2sens',
    modelStratum: 'all',
    turnStratum: 'all',
    taskFilter: 'all',
    taskSort: 'reg',
    selectedTask: 'word-wrap',
    selectedSens: 'all'
  };

  const tipEl = document.getElementById('tooltip');
  function showTip(evt, html) {
    tipEl.innerHTML = html;
    tipEl.classList.add('visible');
    tipEl.setAttribute('aria-hidden', 'false');
    moveTip(evt);
  }
  function moveTip(evt) {
    const pad = 12;
    const w = tipEl.offsetWidth || 240;
    const h = tipEl.offsetHeight || 100;
    let x = evt.clientX + 14;
    let y = evt.clientY - 10;
    if (x + w + pad > window.innerWidth) x = evt.clientX - w - 14;
    if (y + h + pad > window.innerHeight) y = window.innerHeight - h - pad;
    if (y < pad) y = pad;
    tipEl.style.left = x + 'px';
    tipEl.style.top = y + 'px';
  }
  function hideTip() {
    tipEl.classList.remove('visible');
    tipEl.setAttribute('aria-hidden', 'true');
  }

  function t() { return I18N[state.lang]; }
  function fmtPct(num, den) { return den ? (100 * num / den).toFixed(1) + '%' : '0.0%'; }
  function stratName(k) {
    const tr = t();
    return k === 'impact' ? tr.mImpact : k === 'diverse' ? tr.mDiverse : k === 'random' ? tr.mRandom : tr.mRecent;
  }

  function applyStaticI18n() {
    const tr = t();
    document.documentElement.lang = state.lang === 'zh' ? 'zh-CN' : 'en';
    document.title = tr.pageTitle;

    document.querySelectorAll('[data-i18n]').forEach(el => {
      const key = el.getAttribute('data-i18n');
      if (typeof tr[key] === 'string') {
        if (key === 'strictVsAllBox') el.innerHTML = tr[key];
        else el.textContent = tr[key];
      }
    });

    document.getElementById('briefLink').href = state.lang === 'zh' ? 'brief-zh.html' : 'brief-en.html';
    document.querySelectorAll('.lang-btn').forEach(btn => btn.classList.toggle('active', btn.dataset.lang === state.lang));

    document.getElementById('epistemicStrip').innerHTML =
      tr.epPills.map(([txt, cls]) => `<span class="pill ${cls}">${txt}</span>`).join('');

    document.getElementById('ledgerBlocks').innerHTML = tr.ledgerItems.map(it => `
      <div class="ledger-item"><div class="ledger-num">${it.n}</div><div class="ledger-lbl">${it.lbl}</div></div>
    `).join('');

    document.getElementById('kpiGrid').innerHTML = tr.kpis.map(k => `
      <div class="kpi-card">
        <div>
          <div class="kpi-label">${k.label}</div>
          <div class="kpi-val">${k.val} <span class="denom">${k.denom}</span></div>
          <div class="kpi-sub">${k.sub}</div>
        </div>
        <div class="kpi-bar"><span style="width:${Math.min(100, k.pct).toFixed(1)}%; background:${k.color};"></span></div>
      </div>
    `).join('');

    document.getElementById('t2ExampleGrid').innerHTML = tr.t2Cards.map(c => `
      <div class="example-card ${c.cls}">
        <div class="kpi-label" style="margin-bottom:2px;">${c.lbl}</div>
        <div class="mono" style="font-size:17px; font-weight:700; margin-bottom:4px;">${c.big}</div>
        <div style="color:var(--ink-2);">${c.txt}</div>
      </div>
    `).join('');

    document.getElementById('strategyLegend').innerHTML = STRAT_ORDER.map(k => `
      <span class="legend-item">
        <span class="${k === 'random' ? 'swatch-dashed' : 'swatch-line'}" style="${k === 'random' ? '' : 'background:' + STRAT_COLORS[k]}"></span>
        <span>${tr.mShort[k]}</span>
      </span>
    `).join('');

    document.getElementById('sevLegend').innerHTML = ['impact', 'diverse', 'random'].map(k => `
      <span class="legend-item"><span class="swatch" style="background:${STRAT_COLORS[k]};opacity:${k === 'random' ? '0.68' : '0.92'}"></span>${tr.mShort[k]}</span>
    `).join('');

    document.getElementById('protoCard1List').innerHTML = tr.protoCard1.map(x => `<li>${x}</li>`).join('');
    document.getElementById('protoCard2List').innerHTML = tr.protoCard2.map(x => `<li>${x}</li>`).join('');
    document.getElementById('protoCard3List').innerHTML = tr.protoCard3.map(x => `<li>${x}</li>`).join('');
  }

  // SECTION 1: PHASE 2B SPECIFICATION ALIGNMENT (288 vs 360 vs 234 PAIRS)
  function renderAlignmentSection() {
    const tr = t();
    const conv = D.phase2.conventions;
    const alt = D.phase2.alternatives;
    const s234Int = D.phase2.secondarySensitivity.find(x => x.label === 'B seed matches neither, intended');
    const s234Eit = D.phase2.secondarySensitivity.find(x => x.label === 'B seed matches neither, either');

    const badge = document.getElementById('alignDenomBadge');
    const mini = document.getElementById('alignMiniGrid');
    const chartEl = document.getElementById('alignMainChart');
    const tHead = document.getElementById('alignTableHead');
    const tBody = document.getElementById('alignTableBody');
    const caveat = document.getElementById('alignCaveatBox');

    if (state.alignDenom === '288') {
      const oc = alt.all.counts.original;
      const cc = alt.all.counts.clarified;
      badge.textContent = state.lang === 'zh' ? '48 非字典题 × 6 模型 = 288 对（不含 12 道字典题）' : '48 non-dictionary tasks × 6 models = 288 pairs (excl. 12 dict tasks)';
      document.getElementById('alignChartTitle').textContent = state.lang === 'zh' ? '288 对四类互斥归类：原始提示 vs. 澄清后' : '288 Pairs Mutually Exclusive Outcomes: Original vs. Clarified';
      document.getElementById('alignChartSub').textContent = state.lang === 'zh' ? '原备选通过 87 例中，澄清后 61 例直接转为符合指定约定' : '61 of 87 original alternate-convention passes flipped directly to the intended suite after clarification';
      document.getElementById('alignRightTitle').textContent = state.lang === 'zh' ? '按四类非字典约定拆解（每类 12 题 × 6 模型 = 72 对）' : 'Breakdown by Non-Dictionary Family (12 tasks × 6 models = 72 pairs each)';
      document.getElementById('alignRightSub').textContent = state.lang === 'zh' ? '对照指定约定增幅与任一完整约定增幅（95% 任务自助区间）' : 'Intended-only change vs. either-complete-convention change (95% task bootstrap CI)';

      mini.innerHTML = `
        <div class="diag-mini ok">
          <div class="diag-mini-l">${state.lang === 'zh' ? '指定约定全通过' : 'Intended Convention Only'}</div>
          <div class="diag-mini-v">${oc.intended} → ${cc.intended}</div>
          <div class="diag-mini-s">+27.43 pp [+19.44, +35.76]</div>
        </div>
        <div class="diag-mini">
          <div class="diag-mini-l">${state.lang === 'zh' ? '任一完整约定通过' : 'Either Complete Convention'}</div>
          <div class="diag-mini-v">${oc.either} → ${cc.either}</div>
          <div class="diag-mini-s">+1.39 pp [-4.51, +7.64] (${state.lang === 'zh' ? '不确定' : 'spans 0'})</div>
        </div>
        <div class="diag-mini hi">
          <div class="diag-mini-l">${state.lang === 'zh' ? '仅符合备选约定' : 'Alternate Only'}</div>
          <div class="diag-mini-v">${oc.alternative} → ${cc.alternative}</div>
          <div class="diag-mini-s">${state.lang === 'zh' ? '原 87 例中 61 例转向指定约定' : '61 of 87 moved to intended'}</div>
        </div>
      `;

      // Stacked horizontal bar SVG (288 pairs)
      const W = 520, H = 186, pad = { top: 28, right: 20, bottom: 48, left: 78 };
      const cw = W - pad.left - pad.right;
      const cats = [
        { k: 'intended',    col: '#0f766e', lbl: state.lang === 'zh' ? '指定约定' : 'Intended' },
        { k: 'alternative', col: '#d97706', lbl: state.lang === 'zh' ? '仅备选约定' : 'Alternate only' },
        { k: 'neither',     col: '#94a3b8', lbl: state.lang === 'zh' ? '保旧但均未符' : 'Retained, neither' },
        { k: 'prior_loss',  col: '#dc2626', lbl: state.lang === 'zh' ? '丢失旧测' : 'Old check lost' }
      ];
      let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="288 pairs stacked breakdown">`;
      // Legend row at top
      cats.forEach((c, i) => {
        const lx = pad.left + i * 108;
        svg += `<rect x="${lx}" y="6" width="10" height="10" rx="2" fill="${c.col}"/>`;
        svg += `<text x="${lx + 14}" y="15" font-size="10" font-weight="600" fill="#464d59">${c.lbl}</text>`;
      });

      const barRows = [
        { lbl: state.lang === 'zh' ? '原始 (288)' : 'Original', data: oc, y: pad.top + 10 },
        { lbl: state.lang === 'zh' ? '澄清 (288)' : 'Clarified', data: cc, y: pad.top + 66 }
      ];
      barRows.forEach(br => {
        svg += `<text x="${pad.left - 8}" y="${br.y + 21}" text-anchor="end" font-size="11.5" font-weight="700" fill="#181a1f">${br.lbl}</text>`;
        let xCur = pad.left;
        cats.forEach(c => {
          const val = br.data[c.k];
          const bw = cw * (val / 288);
          svg += `<rect x="${xCur.toFixed(1)}" y="${br.y}" width="${bw.toFixed(1)}" height="32" fill="${c.col}" opacity="0.9"/>`;
          if (bw >= 24) {
            svg += `<text x="${(xCur + bw / 2).toFixed(1)}" y="${br.y + 20}" text-anchor="middle" font-size="11" font-weight="700" font-family="var(--mono)" fill="#ffffff">${val}</text>`;
          }
          xCur += bw;
        });
        // Bracket showing "Either complete convention"
        const eitherW = cw * (br.data.either / 288);
        svg += `<line x1="${pad.left}" y1="${br.y + 38}" x2="${(pad.left + eitherW).toFixed(1)}" y2="${br.y + 38}" stroke="#181a1f" stroke-width="1.4"/>`;
        svg += `<text x="${(pad.left + eitherW / 2).toFixed(1)}" y="${br.y + 50}" text-anchor="middle" font-size="10" font-family="var(--mono)" font-weight="700" fill="#181a1f">${state.lang === 'zh' ? '任一完整约定' : 'Either complete'}: ${br.data.either}/288 (${(100 * br.data.either / 288).toFixed(1)}%)</text>`;
      });
      svg += `</svg>`;
      chartEl.innerHTML = svg;

      const cols = state.lang === 'zh'
        ? ['非字典家族 (72)', '指定', '仅备选', '任一完整', '任一 Δ [CI]']
        : ['Family (72)', 'Intended', 'Alt', 'Either', 'Either Δ [CI]'];
      tHead.innerHTML = `<tr>${cols.map((c, i) => `<th class="${i >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
      tBody.innerHTML = ['index', 'boundary', 'missing', 'tie'].map(fk => {
        const f = alt.by_family[fk];
        const pe = f.paired.either;
        const zero = pe.ci95_pp[0] <= 0 && pe.ci95_pp[1] >= 0;
        return `
          <tr>
            <td><strong>${tr.famNames[fk]}</strong></td>
            <td class="num">${f.counts.original.intended} → <strong>${f.counts.clarified.intended}</strong></td>
            <td class="num">${f.counts.original.alternative} → ${f.counts.clarified.alternative}</td>
            <td class="num">${f.counts.original.either} → <strong>${f.counts.clarified.either}</strong></td>
            <td class="num"><span class="badge ${zero ? 'badge-null' : 'badge-hit'}">${pe.delta_pp >= 0 ? '+' : ''}${pe.delta_pp.toFixed(1)} [${pe.ci95_pp[0].toFixed(1)}, ${pe.ci95_pp[1].toFixed(1)}]</span></td>
          </tr>
        `;
      }).join('');
      caveat.innerHTML = tr.alignCaveat288;

    } else if (state.alignDenom === '360') {
      const o = conv.all.original, c = conv.all.clarified;
      badge.textContent = state.lang === 'zh' ? '全部 60 道新题 × 6 模型 = 360 对（含 12 道字典题）' : 'All 60 new tasks × 6 models = 360 pairs (incl. 12 dict tasks)';
      document.getElementById('alignChartTitle').textContent = state.lang === 'zh' ? '360 对按 5 类约定拆解：指定约定全测通过（每类 n = 72）' : '360 Pairs by 5 Convention Families: All-Tests Pass (n = 72 each)';
      document.getElementById('alignChartSub').textContent = state.lang === 'zh' ? '浅色为原始提示，深色为首轮加一句澄清' : 'Light bar = original first edit; dark bar = clarified first edit';
      document.getElementById('alignRightTitle').textContent = state.lang === 'zh' ? '5 类约定明细（全通过、旧测丢失与静默回归）' : '5-Family Breakdown (All-Tests Pass, Old Loss & Silent Regressions)';
      document.getElementById('alignRightSub').textContent = state.lang === 'zh' ? '所有 6 个模型均呈正净增；边界类贡献了 20/27 澄清后静默回归' : 'Positive net gain on all 6 models; boundary family contributes 20/27 clarified silent losses';

      mini.innerHTML = `
        <div class="diag-mini ok">
          <div class="diag-mini-l">${state.lang === 'zh' ? '指定约定全通过' : 'All Active Tests Pass'}</div>
          <div class="diag-mini-v">${o.clean} → ${c.clean}</div>
          <div class="diag-mini-s">+28.89 pp [+21.94, +35.83]</div>
        </div>
        <div class="diag-mini">
          <div class="diag-mini-l">${state.lang === 'zh' ? '丢失任意旧测' : 'Any Old Check Lost'}</div>
          <div class="diag-mini-v">${o.regressed} → ${c.regressed}</div>
          <div class="diag-mini-s">-3.06 pp [-8.61, +2.22] (${state.lang === 'zh' ? '不确定' : 'spans 0'})</div>
        </div>
        <div class="diag-mini hi">
          <div class="diag-mini-l">${state.lang === 'zh' ? '新测全过但失旧测' : 'New-OK + Old Lost'}</div>
          <div class="diag-mini-v">${o.silent} → ${c.silent}</div>
          <div class="diag-mini-s">+3.06 pp [+0.83, +5.56] (20/27 ${state.lang === 'zh' ? '在边界类' : 'boundary'})</div>
        </div>
      `;

      const fams = ['mapping', 'index', 'boundary', 'missing', 'tie'];
      const W = 520, H = 205, pad = { top: 22, right: 16, bottom: 48, left: 42 };
      const cw = W - pad.left - pad.right, ch = H - pad.top - pad.bottom;
      const slotW = cw / fams.length;
      let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="360 pairs 5-family bar chart">`;
      [0, 20, 40, 60].forEach(v => {
        const yy = pad.top + ch * (1 - v / 64);
        svg += `<line x1="${pad.left}" y1="${yy}" x2="${W - pad.right}" y2="${yy}" stroke="#e4dfd5"/>`;
        svg += `<text x="${pad.left - 6}" y="${yy + 3.5}" text-anchor="end" font-size="10" fill="#6c7380" font-family="var(--mono)">${v}</text>`;
      });
      fams.forEach((fk, i) => {
        const f = conv.by_family[fk];
        const x0 = pad.left + i * slotW + 14;
        const bw = (slotW - 32) / 2;
        const h1 = ch * (f.original.clean / 64), h2 = ch * (f.clarified.clean / 64);
        svg += `<rect x="${x0.toFixed(1)}" y="${(pad.top + ch - h1).toFixed(1)}" width="${bw.toFixed(1)}" height="${h1.toFixed(1)}" rx="3" fill="#2563eb" opacity="0.32"/>`;
        svg += `<rect x="${(x0 + bw + 4).toFixed(1)}" y="${(pad.top + ch - h2).toFixed(1)}" width="${bw.toFixed(1)}" height="${h2.toFixed(1)}" rx="3" fill="#0f766e" opacity="0.92"/>`;
        svg += `<text x="${(x0 + bw / 2).toFixed(1)}" y="${(pad.top + ch - h1 - 4).toFixed(1)}" text-anchor="middle" font-size="10" font-family="var(--mono)" fill="#464d59">${f.original.clean}</text>`;
        svg += `<text x="${(x0 + bw + 4 + bw / 2).toFixed(1)}" y="${(pad.top + ch - h2 - 4).toFixed(1)}" text-anchor="middle" font-size="10" font-weight="700" font-family="var(--mono)" fill="#0f766e">${f.clarified.clean}</text>`;
        const shortLbl = state.lang === 'zh'
          ? { mapping: '字典', index: '下标', boundary: '边界', missing: '缺失', tie: '平局' }[fk]
          : { mapping: 'Dict', index: 'Index', boundary: 'Bound', missing: 'Miss', tie: 'Tie' }[fk];
        svg += `<text x="${(pad.left + i * slotW + slotW / 2).toFixed(1)}" y="${pad.top + ch + 18}" text-anchor="middle" font-size="11" font-weight="700" fill="#181a1f">${shortLbl}</text>`;
        svg += `<text x="${(pad.left + i * slotW + slotW / 2).toFixed(1)}" y="${pad.top + ch + 33}" text-anchor="middle" font-size="9.5" font-family="var(--mono)" fill="#6c7380">/72</text>`;
      });
      svg += `</svg>`;
      chartEl.innerHTML = svg;

      const cols = state.lang === 'zh'
        ? ['约定家族 (n=72)', '全通过 (原→澄)', '失旧测 (原→澄)', '静默 (原→澄)', '全通过 Δ [95% CI]']
        : ['Family (n=72)', 'All Pass', 'Old Lost', 'Silent', 'All-Pass Δ [95% CI]'];
      tHead.innerHTML = `<tr>${cols.map((c, i) => `<th class="${i >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
      tBody.innerHTML = fams.map(fk => {
        const f = conv.by_family[fk];
        const pc = f.paired.clean;
        const zero = pc.ci95_pp[0] <= 0 && pc.ci95_pp[1] >= 0;
        return `
          <tr>
            <td><strong>${tr.famNames[fk]}</strong></td>
            <td class="num">${f.original.clean} → <strong>${f.clarified.clean}</strong></td>
            <td class="num">${f.original.regressed} → ${f.clarified.regressed}</td>
            <td class="num">${f.original.silent} → ${f.clarified.silent}</td>
            <td class="num"><span class="badge ${zero ? 'badge-null' : 'badge-hit'}">+${pc.delta_pp.toFixed(1)} [${pc.ci95_pp[0].toFixed(1)}, ${pc.ci95_pp[1].toFixed(1)}]</span></td>
          </tr>
        `;
      }).join('');
      caveat.innerHTML = tr.alignCaveat360;

    } else {
      // 234 Pairs (39 tasks excluding 9 seed-passing tasks)
      badge.textContent = state.lang === 'zh' ? '39 题 × 6 模型 = 234 对（排除 9 道初始代码已过一种解释的题）' : '39 tasks × 6 models = 234 pairs (excl. 9 seed-passing tasks; 8 tie-breaking)';
      document.getElementById('alignChartTitle').textContent = state.lang === 'zh' ? '234 对：指定约定（68 → 122）vs. 任一完整约定（128 → 128）' : '234 Pairs: Intended Only (68 → 122) vs. Either Complete (128 → 128)';
      document.getElementById('alignChartSub').textContent = state.lang === 'zh' ? '排除初始种子已符合任一解释的 9 道题后，任一完整约定口径完全打平（双向各胜 21 例）' : 'Excluding the 9 tasks where the unchanged seed already passed one convention yields 128 vs 128 (21 wins each way)';
      document.getElementById('alignRightTitle').textContent = state.lang === 'zh' ? '三种分母口径横向对照（360 vs. 288 vs. 234）' : 'Direct Comparison Across All Three Denominators (360 vs. 288 vs. 234)';
      document.getElementById('alignRightSub').textContent = state.lang === 'zh' ? '分清样本范围与计分规则，避免混算分母' : 'Side-by-side summary keeping denominators and scoring criteria distinct';

      mini.innerHTML = `
        <div class="diag-mini ok">
          <div class="diag-mini-l">${state.lang === 'zh' ? '指定约定（234 对）' : 'Intended Only (234)'}</div>
          <div class="diag-mini-v">${s234Int.original} → ${s234Int.clarified}</div>
          <div class="diag-mini-s">+23.08 pp [+14.10, +32.48]</div>
        </div>
        <div class="diag-mini">
          <div class="diag-mini-l">${state.lang === 'zh' ? '任一完整约定（234 对）' : 'Either Complete (234)'}</div>
          <div class="diag-mini-v">${s234Eit.original} → ${s234Eit.clarified}</div>
          <div class="diag-mini-s">0.00 pp [-6.41, +6.84] (21 / 21)</div>
        </div>
        <div class="diag-mini">
          <div class="diag-mini-l">${state.lang === 'zh' ? '排除的 9 道种子题' : 'Omitted Seed-Pass Tasks'}</div>
          <div class="diag-mini-v">9 ${state.lang === 'zh' ? '题' : 'tasks'}</div>
          <div class="diag-mini-s">${state.lang === 'zh' ? '3 指定 + 6 备选（8 题属平局类）' : '3 intended, 6 alt (8 tie-break)'}</div>
        </div>
      `;

      const W = 520, H = 186, pad = { top: 24, right: 24, bottom: 44, left: 44 };
      const cw = W - pad.left - pad.right, ch = H - pad.top - pad.bottom;
      const groups = [
        { lbl: state.lang === 'zh' ? '指定约定 (n=234)' : 'Intended Only (n=234)', a: s234Int.original, b: s234Int.clarified, c2: '#0f766e' },
        { lbl: state.lang === 'zh' ? '任一完整约定 (n=234)' : 'Either Complete (n=234)', a: s234Eit.original, b: s234Eit.clarified, c2: '#2563eb' }
      ];
      let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="234 pairs comparison">`;
      [0, 50, 100, 150].forEach(v => {
        const yy = pad.top + ch * (1 - v / 150);
        svg += `<line x1="${pad.left}" y1="${yy}" x2="${W - pad.right}" y2="${yy}" stroke="#e4dfd5"/>`;
        svg += `<text x="${pad.left - 6}" y="${yy + 3.5}" text-anchor="end" font-size="10" fill="#6c7380" font-family="var(--mono)">${v}</text>`;
      });
      groups.forEach((g, i) => {
        const gx = pad.left + i * (cw / 2) + 42;
        const bw = 54;
        const h1 = ch * (g.a / 150), h2 = ch * (g.b / 150);
        svg += `<rect x="${gx}" y="${(pad.top + ch - h1).toFixed(1)}" width="${bw}" height="${h1.toFixed(1)}" rx="4" fill="#94a3b8" opacity="0.65"/>`;
        svg += `<rect x="${gx + bw + 14}" y="${(pad.top + ch - h2).toFixed(1)}" width="${bw}" height="${h2.toFixed(1)}" rx="4" fill="${g.c2}" opacity="0.9"/>`;
        svg += `<text x="${gx + bw / 2}" y="${(pad.top + ch - h1 - 5).toFixed(1)}" text-anchor="middle" font-size="11.5" font-weight="700" font-family="var(--mono)" fill="#464d59">${g.a}</text>`;
        svg += `<text x="${gx + bw + 14 + bw / 2}" y="${(pad.top + ch - h2 - 5).toFixed(1)}" text-anchor="middle" font-size="11.5" font-weight="700" font-family="var(--mono)" fill="${g.c2}">${g.b}</text>`;
        svg += `<text x="${gx + bw + 7}" y="${pad.top + ch + 18}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#181a1f">${g.lbl}</text>`;
        svg += `<text x="${gx + bw / 2}" y="${pad.top + ch + 33}" text-anchor="middle" font-size="9.5" fill="#6c7380">${state.lang === 'zh' ? '原始' : 'Orig'}</text>`;
        svg += `<text x="${gx + bw + 14 + bw / 2}" y="${pad.top + ch + 33}" text-anchor="middle" font-size="9.5" fill="#6c7380">${state.lang === 'zh' ? '澄清' : 'Clar'}</text>`;
      });
      svg += `</svg>`;
      chartEl.innerHTML = svg;

      const cols = state.lang === 'zh'
        ? ['样本分母与口径', '原始 → 澄清', 'Δ (pp)', '95% 任务区间 (pp)']
        : ['Denominator & Criterion', 'Orig → Clar', 'Δ (pp)', '95% Task CI (pp)'];
      tHead.innerHTML = `<tr>${cols.map((c, i) => `<th class="${i >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
      const sumRows = [
        [state.lang === 'zh' ? '360 对（全 60 题 · 指定约定）' : '360 pairs (All 60 · Intended)', '103 → 207', '+28.89', '[+21.94, +35.83]', false],
        [state.lang === 'zh' ? '288 对（48 非字典 · 指定约定）' : '288 pairs (48 non-dict · Intended)', '80 → 159', '+27.43', '[+19.44, +35.76]', false],
        [state.lang === 'zh' ? '288 对（48 非字典 · 任一完整）' : '288 pairs (48 non-dict · Either)', '167 → 171', '+1.39', '[-4.51, +7.64]', true],
        [state.lang === 'zh' ? '234 对（39 题 · 指定约定）' : '234 pairs (39 excl. seed · Intended)', '68 → 122', '+23.08', '[+14.10, +32.48]', false],
        [state.lang === 'zh' ? '234 对（39 题 · 任一完整）' : '234 pairs (39 excl. seed · Either)', '128 → 128', '0.00', '[-6.41, +6.84]', true]
      ];
      tBody.innerHTML = sumRows.map(([l, rc, dl, ci, z]) => `
        <tr>
          <td><strong>${l}</strong></td>
          <td class="num">${rc}</td>
          <td class="num"><strong>${dl}</strong></td>
          <td class="num"><span class="badge ${z ? 'badge-null' : 'badge-hit'}">${ci}</span></td>
        </tr>
      `).join('');
      caveat.innerHTML = tr.alignCaveat234;
    }
  }

  // SECTION 2: PHASE 2A (11 ARMS) & TRANSFER C (12 ARMS) FEEDBACK DECOMPOSITION
  function renderFeedbackSection() {
    const tr = t();
    const isA = state.fbCohort === 'A';
    const obj = isA ? D.phase2.feedback : D.phase2.transfer;
    const order = isA ? ARM_ORDER_A : ARM_ORDER_C;
    const n = obj.n;
    const field = state.fbField;

    const fieldLbl = field === 'restored' ? tr.epRestored : field === 'clean' ? tr.epClean : tr.epTarget;
    document.getElementById('fbArmTitle').textContent = isA
      ? (state.lang === 'zh' ? `原组 A（126 对 · 11 条件）· ${fieldLbl}` : `Original Cohort A (126 pairs · 11 arms) · ${fieldLbl}`)
      : (state.lang === 'zh' ? `新题迁移 C（55 题 · 12 条件）· ${fieldLbl}` : `Transfer Cohort C (55 tasks · 12 arms) · ${fieldLbl}`);
    document.getElementById('fbArmSub').textContent = isA
      ? (state.lang === 'zh' ? '蓝色高亮为主比较两端（I+E 基线与 I+E+O 完整反馈）；青色为含 O 组合' : 'Primary contrast pair (I+E vs. I+E+O) highlighted; teal marks O-containing arms')
      : (state.lang === 'zh' ? '迁移组增设第 12 条件“明确约定句”（全测通过达 9/55，高于完整反馈 6/55）' : 'Transfer adds 12th arm: Convention sentence (reaches 9/55 entire-suite pass vs. 6/55 for full feedback)');

    // Arm Horizontal Bar Chart (strictly pad.{top,right,bottom,left}!)
    const maxVal = Math.max(...order.map(k => obj.arm[k][field]), 1);
    const axisMax = isA ? Math.max(40, Math.ceil(maxVal / 10) * 10) : Math.max(25, Math.ceil(maxVal / 5) * 5);
    const W = 580, rowH = 26;
    const pad = { top: 10, right: 92, bottom: 26, left: 176 };
    const H = pad.top + pad.bottom + order.length * rowH;
    const cw = W - pad.left - pad.right;

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Feedback arms bar chart">`;
    [0, Math.round(axisMax / 2), axisMax].forEach(v => {
      const xx = pad.left + cw * (v / axisMax);
      svg += `<line x1="${xx.toFixed(1)}" y1="${pad.top}" x2="${xx.toFixed(1)}" y2="${H - pad.bottom}" stroke="#ece8df"/>`;
      svg += `<text x="${xx.toFixed(1)}" y="${H - 8}" text-anchor="middle" font-size="10" fill="#6c7380" font-family="var(--mono)">${v}/${n}</text>`;
    });

    order.forEach((k, i) => {
      const val = obj.arm[k][field];
      const pct = (100 * val / n).toFixed(1);
      const cy = pad.top + i * rowH + rowH / 2;
      const bw = Math.max(3, cw * (val / axisMax));
      const isPrimary = k === 'concrete' || k === 'input_expected';
      const hasO = k === 'concrete' || k === 'observed' || k === 'input_observed' || k === 'observed_expected';
      const barCol = k === 'concrete' ? '#0f766e'
        : k === 'input_expected' ? '#c2410c'
        : k === 'clarification' ? '#6d28d9'
        : hasO ? '#0d9488'
        : k === 'types' ? '#2563eb'
        : '#64748b';

      if (isPrimary) {
        svg += `<rect x="2" y="${pad.top + i * rowH + 1}" width="${W - 4}" height="${rowH - 2}" rx="4" fill="${k === 'concrete' ? '#e6f4f1' : '#fdf0e8'}" opacity="0.65"/>`;
      }
      svg += `<text x="${pad.left - 8}" y="${cy + 3.5}" text-anchor="end" font-size="11" font-weight="${isPrimary ? '700' : '500'}" fill="#181a1f">${tr.armNames[k]}</text>`;
      svg += `<rect x="${pad.left}" y="${cy - 8}" width="${bw.toFixed(1)}" height="16" rx="4" fill="${barCol}" opacity="${hasO || isPrimary || k === 'clarification' ? '0.92' : '0.68'}"/>`;
      svg += `<text x="${(pad.left + bw + 7).toFixed(1)}" y="${cy + 3.5}" font-size="11" font-family="var(--mono)" font-weight="${isPrimary ? '700' : '500'}" fill="#181a1f">${val} (${pct}%)</text>`;
    });
    svg += `</svg>`;
    document.getElementById('fbArmChart').innerHTML = svg;

    // Factorial main effects strip
    const fac = obj.factorial;
    const fItems = [
      { k: 'input',    lbl: state.lang === 'zh' ? 'I（输入）主效应' : 'Input (I) Main Effect' },
      { k: 'expected', lbl: state.lang === 'zh' ? 'E（预期）主效应' : 'Expected (E) Main Effect' },
      { k: 'observed', lbl: state.lang === 'zh' ? 'O（实际表现）主效应' : 'Observed (O) Main Effect' }
    ];
    document.getElementById('fbFactorialStrip').innerHTML = fItems.map(it => {
      const f = fac[it.k];
      const sig = f.ci95_pp[0] > 0;
      return `
        <div class="fact-pill ${sig ? 'sig' : ''}">
          <div style="font-weight:700; color:var(--ink-2);">${it.lbl}</div>
          <div class="fact-pill-v">${f.delta_pp >= 0 ? '+' : ''}${f.delta_pp.toFixed(2)} pp</div>
          <div class="fact-pill-ci">95% CI [${f.ci95_pp[0].toFixed(2)}, ${f.ci95_pp[1].toFixed(2)}]</div>
        </div>
      `;
    }).join('');

    // Right Panel: Direct Side-by-Side Primary Contrast (I+E -> I+E+O) in A vs C
    const fa = D.phase2.feedback, fc = D.phase2.transfer;
    const sNo4 = D.phase2.secondarySensitivity.find(x => x.label === 'A excluding every edit from those tasks');
    const sCNoM = D.phase2.secondarySensitivity.find(x => x.label === 'C no mapping');
    const compRows = [
      { lbl: state.lang === 'zh' ? '全部 (主比较)' : 'All (Primary)', aD: fa.paired.concrete_minus_input_expected.delta_pp, aCi: fa.paired.concrete_minus_input_expected.ci95_pp, cD: fc.paired.concrete_minus_input_expected.delta_pp, cCi: fc.paired.concrete_minus_input_expected.ci95_pp },
      { lbl: state.lang === 'zh' ? '字典属性错误' : 'AttributeError', aD: fa.by_failure.attribute.full_minus_IE.delta_pp, aCi: fa.by_failure.attribute.full_minus_IE.ci95_pp, cD: fc.by_failure.attribute.full_minus_IE.delta_pp, cCi: fc.by_failure.attribute.full_minus_IE.ci95_pp },
      { lbl: state.lang === 'zh' ? '其他异常' : 'Other Except.', aD: fa.by_failure.other_exception.full_minus_IE.delta_pp, aCi: fa.by_failure.other_exception.full_minus_IE.ci95_pp, cD: fc.by_failure.other_exception.full_minus_IE.delta_pp, cCi: fc.by_failure.other_exception.full_minus_IE.ci95_pp },
      { lbl: state.lang === 'zh' ? '错误返回值' : 'Wrong Return', aD: fa.by_failure.wrong_return.full_minus_IE.delta_pp, aCi: fa.by_failure.wrong_return.full_minus_IE.ci95_pp, cD: fc.by_failure.wrong_return.full_minus_IE.delta_pp, cCi: fc.by_failure.wrong_return.full_minus_IE.ci95_pp },
      { lbl: state.lang === 'zh' ? '去掉字典题' : 'Excl. Dict Tasks', aD: sNo4.delta_pp, aCi: sNo4.ci95_pp, cD: sCNoM.delta_pp, cCi: sCNoM.ci95_pp }
    ];

    // Paired dot-CI SVG for A (blue) vs C (terracotta) on non-attribute strata (-25 to +35 pp) + full table below
    const W2 = 460, rowH2 = 34, pad2 = { top: 24, right: 16, bottom: 34, left: 102 };
    const plotRows = [compRows[0], compRows[2], compRows[3], compRows[4]];
    const H2 = pad2.top + pad2.bottom + plotRows.length * rowH2;
    const cw2 = W2 - pad2.left - pad2.right;
    const xs2 = v => pad2.left + cw2 * (v + 25) / 60;

    let s2 = `<svg viewBox="0 0 ${W2} ${H2}" role="img" aria-label="Cohort A vs Transfer C contrast comparison">`;
    s2 += `<circle cx="${pad2.left + 6}" cy="10" r="4" fill="#0f766e"/><text x="${pad2.left + 15}" y="14" font-size="10" font-weight="700" fill="#0f766e">${state.lang === 'zh' ? '原组 A (126 对)' : 'Cohort A (126)'}</text>`;
    s2 += `<circle cx="${pad2.left + 128}" cy="10" r="4" fill="#c2410c"/><text x="${pad2.left + 137}" y="14" font-size="10" font-weight="700" fill="#c2410c">${state.lang === 'zh' ? '新题迁移 C (55 题)' : 'Transfer C (55)'}</text>`;

    [-20, -10, 0, 10, 20, 30].forEach(tk => {
      const xx = xs2(tk);
      s2 += `<line x1="${xx.toFixed(1)}" y1="${pad2.top}" x2="${xx.toFixed(1)}" y2="${H2 - pad2.bottom}" stroke="${tk === 0 ? '#181a1f' : '#ece8df'}" stroke-width="${tk === 0 ? 1.5 : 1}" ${tk === 0 ? 'stroke-dasharray="4 3"' : ''}/>`;
      s2 += `<text x="${xx.toFixed(1)}" y="${H2 - 14}" text-anchor="middle" font-size="9.5" fill="#6c7380" font-family="var(--mono)">${tk > 0 ? '+' + tk : tk}</text>`;
    });
    s2 += `<text x="${(pad2.left + cw2 / 2).toFixed(1)}" y="${H2 - 2}" text-anchor="middle" font-size="9.5" fill="#6c7380">${state.lang === 'zh' ? 'I+E+O − I+E 严格恢复差值（pp）' : 'I+E+O − I+E strict restoration Δ (pp)'}</text>`;

    plotRows.forEach((r, i) => {
      const y0 = pad2.top + i * rowH2;
      const yA = y0 + 11, yC = y0 + 23;
      s2 += `<text x="${pad2.left - 8}" y="${y0 + 20}" text-anchor="end" font-size="10.5" font-weight="700" fill="#181a1f">${r.lbl}</text>`;
      // A line & dot
      const aSpan = r.aCi[0] <= 0 && r.aCi[1] >= 0;
      s2 += `<line x1="${xs2(Math.max(-25, r.aCi[0])).toFixed(1)}" y1="${yA}" x2="${xs2(Math.min(35, r.aCi[1])).toFixed(1)}" y2="${yA}" stroke="#0f766e" stroke-width="2.2"/>`;
      s2 += `<circle cx="${xs2(r.aD).toFixed(1)}" cy="${yA}" r="3.8" fill="${aSpan ? '#fff' : '#0f766e'}" stroke="#0f766e" stroke-width="2"/>`;
      // C line & dot
      const cSpan = r.cCi[0] <= 0 && r.cCi[1] >= 0;
      s2 += `<line x1="${xs2(Math.max(-25, r.cCi[0])).toFixed(1)}" y1="${yC}" x2="${xs2(Math.min(35, r.cCi[1])).toFixed(1)}" y2="${yC}" stroke="#c2410c" stroke-width="2.2"/>`;
      s2 += `<circle cx="${xs2(r.cD).toFixed(1)}" cy="${yC}" r="3.8" fill="${cSpan ? '#fff' : '#c2410c'}" stroke="#c2410c" stroke-width="2"/>`;
    });
    s2 += `</svg>`;
    document.getElementById('fbCompareChart').innerHTML = s2;

    // Strata comparison table
    document.getElementById('fbStrataHead').innerHTML = `<tr>${tr.fbStrataCols.map((c, i) => `<th class="${i >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
    const strataTableRows = [
      [state.lang === 'zh' ? '全部（严格恢复）' : 'All (Strict)', `14 → 33 / 126 (+15.1)`, `11 → 12 / 55 (+1.8)`],
      [state.lang === 'zh' ? '全部（全测通过）' : 'All (Entire Suite)', `9 → 14 / 126 (+4.0)`, `5 → 6 / 55 (+1.8)`],
      [state.lang === 'zh' ? '字典 AttributeError' : 'Dict AttributeError', `1 → 15 / 16 (+87.5)`, `2 → 5 / 6 (+50.0)`],
      [state.lang === 'zh' ? '其他异常' : 'Other Exceptions', `9 → 12 / 37 (+8.1)`, `4 → 3 / 22 (-4.5)`],
      [state.lang === 'zh' ? '错误返回值' : 'Wrong Returns', `4 → 6 / 73 (+2.7)`, `5 → 4 / 27 (-3.7)`],
      [state.lang === 'zh' ? '删去相关字典题' : 'Excl. Dict Tasks', `12 → 17 / 100 (+5.0)`, `7 → 7 / 43 (0.0)`]
    ];
    document.getElementById('fbStrataBody').innerHTML = strataTableRows.map(([l, a, c]) => `
      <tr><td><strong>${l}</strong></td><td class="num">${a}</td><td class="num">${c}</td></tr>
    `).join('');
    document.getElementById('fbCompareNote').innerHTML = tr.fbCompareNoteHtml;
  }

  // SECTION 3: DETECTION (P1 ALL/DEV/HOLD + P2 CHAIN)
  function getCurveData(stratum, subset) {
    const s = D.summary[stratum];
    if (subset === 'silent') return s.detection.silent;
    if (subset === 'runnable') return s.bias_check.regressed;
    if (subset === 'uncapped') return s.without_caps_curve.regressed;
    return s.detection.regressed;
  }

  function renderDetectionSection() {
    const tr = t();
    const curve = getCurveData(state.stratum, state.subset);
    const n = curve.n;
    const budgets = ['1', '3', '5', '10'];
    const sObj = D.summary[state.stratum];

    const strLbl = state.stratum === 'all' ? tr.strAll : state.stratum === 'development' ? tr.strDev : state.stratum === 'holdout' ? tr.strHold : tr.strP2;
    const subLbl = state.subset === 'regressed' ? tr.subAllReg : state.subset === 'silent' ? tr.subSilent : state.subset === 'runnable' ? tr.subRunnable : tr.subUncapped;

    document.getElementById('curveTitle').textContent = tr.curveTitleFmt(strLbl, subLbl, n);
    document.getElementById('curveSubtitle').textContent = tr.curveSubFmt(state.subset === 'silent');
    document.getElementById('snapshotTitle').textContent = tr.snapTitleFmt(state.budget, n);
    document.getElementById('snapshotSubtitle').textContent = tr.snapSubFmt(strLbl, subLbl);

    const W = 620, H = 315, pad = { top: 20, right: 28, bottom: 56, left: 50 };
    const cw = W - pad.left - pad.right, ch = H - pad.top - pad.bottom;
    const xPositions = { '1': pad.left + cw * 0.08, '3': pad.left + cw * 0.36, '5': pad.left + cw * 0.64, '10': pad.left + cw * 0.92 };

    let minVal = 100;
    budgets.forEach(b => STRAT_ORDER.forEach(m => {
      const p = n ? (100 * curve.budgets[b][m] / n) : 0;
      if (p < minVal) minVal = p;
    }));
    const rawMin = Math.max(0, minVal - 8);
    const yStep = rawMin < 40 ? 20 : 10;
    const yMin = Math.floor(rawMin / yStep) * yStep;
    const yScale = pct => pad.top + ch * (1 - (pct - yMin) / (100 - yMin));

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Detection curve by budget">`;
    const selX = xPositions[state.budget];
    svg += `<rect x="${selX - 28}" y="${pad.top - 4}" width="56" height="${ch + 6}" rx="6" fill="#e9f0fe" opacity="0.6"/>`;

    for (let y = yMin; y <= 100; y += yStep) {
      const yy = yScale(y);
      svg += `<line x1="${pad.left}" y1="${yy}" x2="${W - pad.right}" y2="${yy}" stroke="${y === yMin ? '#cfc8ba' : '#e7e3da'}" stroke-width="1"/>`;
      svg += `<text x="${pad.left - 8}" y="${yy + 4}" text-anchor="end" font-size="11" fill="#6c7380" font-family="var(--mono)">${y}%</text>`;
    }

    budgets.forEach(b => {
      const xx = xPositions[b];
      const costPct = (100 * sObj.cost[b] / sObj.total.prior).toFixed(1) + '%';
      const isSel = b === state.budget;
      svg += `<line x1="${xx}" y1="${pad.top}" x2="${xx}" y2="${pad.top + ch}" stroke="${isSel ? '#93c5fd' : '#efeae0'}" stroke-width="${isSel ? 1.5 : 1}" stroke-dasharray="${isSel ? 'none' : '3 3'}"/>`;
      svg += `<text x="${xx}" y="${pad.top + ch + 21}" text-anchor="middle" font-size="12.5" font-weight="${isSel ? '700' : '600'}" fill="${isSel ? '#1d4ed8' : '#181a1f'}" font-family="var(--mono)">k = ${b}${b === '3' ? ' ★' : ''}</text>`;
      svg += `<text x="${xx}" y="${pad.top + ch + 38}" text-anchor="middle" font-size="10.5" fill="#6c7380" font-family="var(--mono)">${costPct} ${state.lang === 'zh' ? '测试量' : 'cost'}</text>`;
    });

    ['recent', 'random', 'diverse', 'impact'].forEach(m => {
      const pts = budgets.map(b => `${xPositions[b].toFixed(1)},${yScale(n ? 100 * curve.budgets[b][m] / n : 0).toFixed(1)}`).join(' ');
      svg += `<polyline fill="none" stroke="${STRAT_COLORS[m]}" stroke-width="${m === 'random' ? 2.2 : 2.8}" ${m === 'random' ? 'stroke-dasharray="6 4"' : ''} stroke-linejoin="round" stroke-linecap="round" points="${pts}"/>`;
    });

    ['recent', 'random', 'diverse', 'impact'].forEach(m => {
      budgets.forEach(b => {
        const cy = yScale(n ? 100 * curve.budgets[b][m] / n : 0);
        svg += `<circle cx="${xPositions[b]}" cy="${cy}" r="${b === state.budget ? 5.2 : 3.8}" fill="${m === 'random' ? '#fff' : STRAT_COLORS[m]}" stroke="${STRAT_COLORS[m]}" stroke-width="2"/>`;
      });
    });

    budgets.forEach(b => {
      svg += `<rect class="curve-hit" data-budget="${b}" x="${xPositions[b] - 38}" y="${pad.top}" width="76" height="${ch + 40}" fill="transparent" style="cursor:pointer;"/>`;
    });
    svg += `</svg>`;

    const host = document.getElementById('budgetCurveChart');
    host.innerHTML = svg;
    host.querySelectorAll('.curve-hit').forEach(rect => {
      const b = rect.dataset.budget;
      rect.addEventListener('mouseenter', e => {
        const row = curve.budgets[b];
        const rndPct = 100 * row.random / n;
        const lines = STRAT_ORDER.map(m => {
          const val = row[m];
          const pct = 100 * val / n;
          const vTxt = m === 'random' ? val.toFixed(2) : String(val);
          const diff = m === 'random' ? '' : ` (${pct - rndPct >= 0 ? '+' : ''}${(pct - rndPct).toFixed(1)} pp)`;
          return `<div class="tooltip-row"><span><span class="swatch" style="background:${STRAT_COLORS[m]};width:8px;height:8px;margin-right:5px;"></span>${tr.mShort[m]}</span><span class="mono">${vTxt}/${n} (${pct.toFixed(1)}%)${diff}</span></div>`;
        }).join('');
        const costPct = (100 * sObj.cost[b] / sObj.total.prior).toFixed(1);
        showTip(e, `<div class="tooltip-title">k = ${b} · ${strLbl} (${costPct}% ${state.lang === 'zh' ? '历史测试量' : 'replay cost'})</div>${lines}`);
      });
      rect.addEventListener('mousemove', moveTip);
      rect.addEventListener('mouseleave', hideTip);
      rect.addEventListener('click', () => { state.budget = b; syncSeg('#budgetCtrl', b); renderDetectionSection(); });
    });

    const bRow = curve.budgets[state.budget];
    const sortedMethods = [...STRAT_ORDER].sort((a, b) => bRow[b] - bRow[a]);
    document.getElementById('methodBars').innerHTML = sortedMethods.map(m => {
      const val = bRow[m];
      const pct = n ? (100 * val / n) : 0;
      return `
        <div class="mbar-row">
          <div class="mbar-head">
            <span class="mbar-name"><span class="swatch" style="background:${STRAT_COLORS[m]}"></span>${stratName(m)}</span>
            <span class="mbar-stat"><strong>${m === 'random' ? val.toFixed(2) : val}</strong> / ${n} (${pct.toFixed(1)}%)</span>
          </div>
          <div class="mbar-track"><div class="mbar-fill" style="width:${pct.toFixed(1)}%;background:${STRAT_COLORS[m]};opacity:${m === 'random' ? '0.68' : '0.92'};"></div></div>
        </div>
      `;
    }).join('');

    const runs = sObj.cost[state.budget];
    const prior = sObj.total.prior;
    document.getElementById('costSummary').innerHTML =
      tr.costBoxFmt(state.budget, runs, prior, (100 * runs / prior).toFixed(1), (100 - 100 * runs / prior).toFixed(1)) +
      (state.subset !== 'regressed' ? '<br>' + tr.costBoxSubFmt(state.budget) : '');

    renderStrataPanels();
  }

  function renderStrataPanels() {
    const tr = t();
    const groups = ['random', 'recent', 'impact'];
    const strataKeys = ['all', 'development', 'holdout', 'phase2'];

    const W = 560, hdrH = 21, rowH = 23, blockGap = 9;
    const pad = { top: 12, right: 152, bottom: 48, left: 108 };
    const totalH = pad.top + pad.bottom + groups.length * (hdrH + strataKeys.length * rowH) + (groups.length - 1) * blockGap;
    const cw = W - pad.left - pad.right;
    const minX = -16, maxX = 26;
    const xScale = v => pad.left + cw * (v - minX) / (maxX - minX);

    let svg = `<svg viewBox="0 0 ${W} ${totalH}" role="img" aria-label="Paired bootstrap confidence intervals forest plot">`;
    [-15, -10, -5, 0, 5, 10, 15, 20, 25].forEach(tick => {
      const xx = xScale(tick);
      const isZ = tick === 0;
      svg += `<line x1="${xx.toFixed(1)}" y1="${pad.top}" x2="${xx.toFixed(1)}" y2="${totalH - pad.bottom + 4}" stroke="${isZ ? '#334155' : '#ece8df'}" stroke-width="${isZ ? 1.6 : 1}" ${isZ ? 'stroke-dasharray="4 3"' : ''}/>`;
      svg += `<text x="${xx.toFixed(1)}" y="${totalH - pad.bottom + 20}" text-anchor="middle" font-size="10.2" fill="${isZ ? '#181a1f' : '#6c7380'}" font-weight="${isZ ? '700' : '400'}" font-family="var(--mono)">${tick > 0 ? '+' + tick : tick}</text>`;
    });
    svg += `<text x="${(pad.left + cw / 2).toFixed(1)}" y="${totalH - 10}" text-anchor="middle" font-size="10.8" fill="#6c7380">${state.lang === 'zh' ? '检出率差值（百分点 pp，正值支持覆盖多样性）' : 'Detection difference (percentage points; positive favors diverse)'}</text>`;

    let curY = pad.top;
    const flatRows = [];
    groups.forEach((base, gi) => {
      if (gi > 0) svg += `<line x1="6" y1="${curY - 4}" x2="${W - 6}" y2="${curY - 4}" stroke="#e4dfd5" stroke-width="1"/>`;
      svg += `<rect x="4" y="${curY}" width="${W - 8}" height="${hdrH - 2}" rx="4" fill="#f3f0e8"/>`;
      svg += `<text x="12" y="${curY + 13.5}" font-size="11.2" font-weight="700" fill="#181a1f">${tr.contrastLabels[base]}</text>`;
      curY += hdrH;

      strataKeys.forEach(st => {
        const r = D.summary[st].paired.find(x => x.baseline === base);
        flatRows.push({ base, st, ...r });
        const cy = curY + rowH / 2;
        const [lo, hi] = r.ci95_pp;
        const pt = r.delta_pp;
        const zero = lo <= 0 && hi >= 0;
        const col = zero ? '#b45309' : (lo > 0 ? '#0f766e' : '#b91c1c');
        const isBold = st === 'all' || st === 'phase2';

        svg += `<text x="${pad.left - 8}" y="${cy + 3.5}" text-anchor="end" font-size="10.5" font-weight="${isBold ? '700' : '400'}" fill="${st === 'phase2' ? '#1e40af' : (st === 'all' ? '#181a1f' : '#464d59')}">${tr.stratumShort[st]}</text>`;
        svg += `<line x1="${xScale(lo).toFixed(1)}" y1="${cy}" x2="${xScale(hi).toFixed(1)}" y2="${cy}" stroke="${col}" stroke-width="2.3" stroke-linecap="round"/>`;
        svg += `<line x1="${xScale(lo).toFixed(1)}" y1="${cy - 3}" x2="${xScale(lo).toFixed(1)}" y2="${cy + 3}" stroke="${col}" stroke-width="1.5"/>`;
        svg += `<line x1="${xScale(hi).toFixed(1)}" y1="${cy - 3}" x2="${xScale(hi).toFixed(1)}" y2="${cy + 3}" stroke="${col}" stroke-width="1.5"/>`;
        svg += `<circle cx="${xScale(pt).toFixed(1)}" cy="${cy}" r="4" fill="${zero ? '#fffbeb' : col}" stroke="${col}" stroke-width="1.9"/>`;
        const sign = pt >= 0 ? '+' : '';
        const loS = lo >= 0 ? '+' : '';
        const hiS = hi >= 0 ? '+' : '';
        svg += `<text x="${W - pad.right + 10}" y="${cy + 3.5}" font-size="10.5" font-family="var(--mono)" fill="${col}" font-weight="${isBold ? '700' : '500'}">${sign}${pt.toFixed(2)} [${loS}${lo.toFixed(1)}, ${hiS}${hi.toFixed(1)}]</text>`;
        svg += `<rect class="forest-hit" data-base="${base}" data-st="${st}" x="4" y="${curY}" width="${W - 8}" height="${rowH}" fill="transparent" style="cursor:pointer;"/>`;
        curY += rowH;
      });
      curY += blockGap;
    });
    svg += `</svg>`;

    const host = document.getElementById('forestChart');
    host.innerHTML = svg;
    host.querySelectorAll('.forest-hit').forEach(el => {
      const r = flatRows.find(x => x.base === el.dataset.base && x.st === el.dataset.st);
      el.addEventListener('mouseenter', e => {
        const zero = r.ci95_pp[0] <= 0 && r.ci95_pp[1] >= 0;
        const status = zero ? tr.ciSpansZero : (r.ci95_pp[0] > 0 ? tr.ciPos : tr.ciNeg);
        showTip(e, `
          <div class="tooltip-title">${tr.contrastLabels[r.base]} · ${tr.stratumShort[r.st]}</div>
          <div class="tooltip-row"><span>Δ</span><span class="mono">${r.delta_pp >= 0 ? '+' : ''}${r.delta_pp.toFixed(3)} pp</span></div>
          <div class="tooltip-row"><span>95% CI</span><span class="mono">[${r.ci95_pp[0].toFixed(3)}, ${r.ci95_pp[1].toFixed(3)}] pp</span></div>
          <div class="tooltip-row"><span>${state.lang === 'zh' ? '任务簇 / 受影响' : 'Clusters / Affected'}</span><span class="mono">${r.clusters} / ${r.affected_clusters}</span></div>
          <div class="tooltip-row"><span>${state.lang === 'zh' ? '判定' : 'Verdict'}</span><span class="mono">${status}</span></div>
        `);
      });
      el.addEventListener('mousemove', moveTip);
      el.addEventListener('mouseleave', hideTip);
    });

    function makeStratumCard(stKey, title, meta) {
      const det = D.summary[stKey].detection.regressed;
      const b3 = det.budgets['3'];
      const n = det.n;
      const ranked = [...STRAT_ORDER].sort((a, b) => b3[b] - b3[a]);
      const pRand = D.summary[stKey].paired.find(x => x.baseline === 'random');
      return `
        <div class="stratum-card">
          <h4>${title}</h4>
          <div class="stratum-meta">${meta}</div>
          <div class="mini-rank">
            ${ranked.map((m, idx) => {
              const val = b3[m];
              const cls = idx === 0 ? (m === 'diverse' ? 'div-row' : 'top-row') : '';
              return `<div class="mini-rank-row ${cls}">
                <span><span class="swatch" style="background:${STRAT_COLORS[m]};width:9px;height:9px;margin-right:5px;"></span>${idx + 1}. ${tr.mShort[m]}</span>
                <span class="mono"><strong>${m === 'random' ? val.toFixed(2) : val}</strong>/${n} (${(100 * val / n).toFixed(1)}%)</span>
              </div>`;
            }).join('')}
          </div>
          <div class="panel-note" style="margin-top:7px;">
            <span class="mono">diverse − random: <strong>${pRand.delta_pp >= 0 ? '+' : ''}${pRand.delta_pp.toFixed(2)} pp</strong> [${pRand.ci95_pp[0].toFixed(1)}, ${pRand.ci95_pp[1].toFixed(1)}]</span>
          </div>
        </div>
      `;
    }

    document.getElementById('stratumCards').innerHTML =
      makeStratumCard('holdout', state.lang === 'zh' ? '一期留出 (24 题)' : 'P1 Holdout (24 tasks)', state.lang === 'zh' ? '540 有历史 · 93 回归 · 8 静默' : '540 eligible · 93 regressed · 8 silent') +
      makeStratumCard('phase2', state.lang === 'zh' ? '二期自然链 (60 题)' : 'P2 Chain (60 tasks)', state.lang === 'zh' ? '1,359 有历史 · 267 回归 · 29 静默' : '1,359 eligible · 267 regressed · 29 silent');

    const divOnly = D.disagreements.diverseOnly;
    const impOnly = D.disagreements.impactOnly;
    document.getElementById('disagreeBox').innerHTML = `
      <div style="border-top:1px solid var(--border); padding-top:10px;">
        <div style="font-size:13px; font-weight:700; margin-bottom:6px;">${tr.disagreeTitle}</div>
        <div style="font-size:12px; color:#1e40af; font-weight:600;">${tr.disagreeDivLbl(divOnly.length)}</div>
        <div class="disagree-list" style="margin-bottom:8px;">
          ${divOnly.map(c => `<span class="case-chip div-win">${c.model}·${c.task} T${c.turn}${c.silent ? ' ★' : ''}</span>`).join('')}
        </div>
        <div style="font-size:12px; color:#115e59; font-weight:600;">${tr.disagreeImpLbl(impOnly.length)}</div>
        <div class="disagree-list" style="margin-bottom:8px;">
          ${impOnly.map(c => `<span class="case-chip imp-win">${c.model}·${c.task} T${c.turn}</span>`).join('')}
        </div>
        <p class="panel-note" style="margin:0;">${tr.disagreeNote}</p>
      </div>
    `;
  }

  // SECTION 4: RETAINED PHASE 1 EVIDENCE
  function renderCasesSection() {
    const tr = t();
    const ww = D.wordWrapT1.find(x => x.model === '8b');
    const allIds = [];
    for (let i = 1; i <= 13; i++) allIds.push('0.' + String(i).padStart(2, '0'));

    const picks = state.caseStrat === 'random' ? [] : ww.picks3[state.caseStrat];
    const isHit = state.caseStrat === 'random' ? null : ww.hit3[state.caseStrat] === 1;

    document.getElementById('stripHeading').textContent = tr.stripHeadFmt(stratName(state.caseStrat));
    document.getElementById('stripBadge').innerHTML = state.caseStrat === 'random'
      ? `<span class="badge badge-null">${tr.stripProb}</span>`
      : isHit ? `<span class="badge badge-hit">${tr.stripHit}</span>`
      : `<span class="badge badge-miss">${tr.stripMiss}</span>`;

    document.getElementById('wordWrapStrip').innerHTML = allIds.map(id => {
      const lost = ww.lost.includes(id);
      const picked = picks.includes(id);
      const cls = ['test-cell', lost ? 'is-lost' : '', picked ? 'is-picked' : '', picked && state.caseStrat === 'impact' ? 'is-impact' : '', picked && state.caseStrat === 'recent' ? 'is-recent' : ''].filter(Boolean).join(' ');
      const stateTxt = lost ? (state.lang === 'zh' ? '退化' : 'LOST') : (picked ? (state.lang === 'zh' ? '选中' : 'PICK') : (state.lang === 'zh' ? '通过' : 'pass'));
      return `<div class="${cls}"><span class="tid">${id}</span><span class="tstate">${stateTxt}</span></div>`;
    }).join('');
    document.getElementById('stripExplanation').textContent = tr.stripDesc[state.caseStrat];

    // Phase 1 Diagnosis + Pre-Edit Clarification
    const cl = D.clarified;
    document.getElementById('p1DiagMiniGrid').innerHTML = `
      <div class="diag-mini ok">
        <div class="diag-mini-l">${state.lang === 'zh' ? '一期 27 例加字典解释' : 'P1 27 Exposed (+Dict)'}</div>
        <div class="diag-mini-v">1 → 15 vs 18</div>
        <div class="diag-mini-s">${state.lang === 'zh' ? '54 答案；差距 17 缩至 3' : '54 answers; gap 17 → 3'}</div>
      </div>
      <div class="diag-mini">
        <div class="diag-mini-l">${state.lang === 'zh' ? '一期未暴露 99 例' : 'P1 99 Unexposed'}</div>
        <div class="diag-mini-v">13 / 11 / 15</div>
        <div class="diag-mini-s">+2.02 pp [-5.41, +9.71]</div>
      </div>
      <div class="diag-mini ok">
        <div class="diag-mini-l">${state.lang === 'zh' ? '一期编辑前澄清 (36)' : 'P1 Pre-Edit Clarify (36)'}</div>
        <div class="diag-mini-v">${cl.totals.original.regressed} → ${cl.totals.clarified.regressed}</div>
        <div class="diag-mini-s">${state.lang === 'zh' ? '回归减少 11 例，0 新增' : '11 prevented, 0 added'}</div>
      </div>
    `;
    document.getElementById('clarHead').innerHTML = `<tr>${tr.clarCols.map((c, idx) => `<th class="${idx >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
    document.getElementById('clarBody').innerHTML = cl.byTask.map(r => `
      <tr>
        <td class="mono"><strong>${r.task}</strong></td>
        <td class="num">T${r.turn}</td>
        <td class="num"><strong>${r.origReg} → ${r.clarReg}</strong></td>
        <td class="num">${r.origLost} → ${r.clarLost}</td>
        <td class="num">${r.origNewOk} → ${r.clarNewOk}</td>
        <td class="num">${r.origClean} → ${r.clarClean}</td>
      </tr>
    `).join('');

    // Phase 1 Probes
    const pr = D.probes;
    document.getElementById('probeMiniGrid').innerHTML = `
      <div class="diag-mini ok">
        <div class="diag-mini-l">${state.lang === 'zh' ? '一期全测通过 (173)' : 'P1 Clean Edits (173)'}</div>
        <div class="diag-mini-v">173 / 173</div>
        <div class="diag-mini-s">${state.lang === 'zh' ? '8,264/8,264 探针 0 退化' : '0 losses in 8,264 checks'}</div>
      </div>
      <div class="diag-mini hi">
        <div class="diag-mini-l">${state.lang === 'zh' ? '单列新发现未标退化' : 'Unflagged Losses'}</div>
        <div class="diag-mini-v">+${pr.previously_undetected.regressed}</div>
        <div class="diag-mini-s">${state.lang === 'zh' ? '3 任务 · 14 探针（单列）' : '3 tasks · 14 probes (separate)'}</div>
      </div>
      <div class="diag-mini">
        <div class="diag-mini-l">${state.lang === 'zh' ? '加强修复标准 (P1)' : 'Tightened Strict (P1)'}</div>
        <div class="diag-mini-v">12 / 14 / 33</div>
        <div class="diag-mini-s">${state.lang === 'zh' ? '原 14 / 15 / 33（完整 0 掉）' : 'vs 14 / 15 / 33 (Full: 0 drop)'}</div>
      </div>
    `;
    const W = 500, H = 132, pad = { top: 22, right: 64, bottom: 12, left: 118 };
    const cw = W - pad.left - pad.right;
    const pRows = [
      { lbl: state.lang === 'zh' ? '笼统提醒' : 'Generic',    orig: pr.generic.strict_original,    aug: pr.generic.strict_augmented,    col: '#64748b' },
      { lbl: state.lang === 'zh' ? '仅加输入' : 'Input-Only', orig: pr.input_only.strict_original, aug: pr.input_only.strict_augmented, col: '#d97706' },
      { lbl: state.lang === 'zh' ? '完整反馈' : 'Full',       orig: pr.concrete.strict_original,   aug: pr.concrete.strict_augmented,   col: '#0f766e' }
    ];
    let pSvg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="P1 original vs probe-tightened repair counts">`;
    pSvg += `<text x="${pad.left}" y="13" font-size="10.2" font-weight="700" fill="#464d59">${state.lang === 'zh' ? '浅色条：原严格修复 (14/15/33) · 深色条：加探针后 (12/14/33)' : 'Light: Original Strict (14/15/33) · Dark: +Base Probes (12/14/33)'}</text>`;
    pRows.forEach((r, i) => {
      const y = pad.top + i * 32;
      const wO = cw * (r.orig / 40), wA = cw * (r.aug / 40);
      pSvg += `<text x="${pad.left - 8}" y="${y + 17}" text-anchor="end" font-size="11.2" font-weight="700" fill="#181a1f">${r.lbl}</text>`;
      pSvg += `<rect x="${pad.left}" y="${y + 3}" width="${wO.toFixed(1)}" height="10" rx="3" fill="${r.col}" opacity="0.35"/>`;
      pSvg += `<rect x="${pad.left}" y="${y + 15}" width="${wA.toFixed(1)}" height="10" rx="3" fill="${r.col}" opacity="0.92"/>`;
      pSvg += `<text x="${(pad.left + Math.max(wO, wA) + 8).toFixed(1)}" y="${y + 17}" font-size="11.2" font-family="var(--mono)" font-weight="700" fill="#181a1f">${r.orig} → ${r.aug}</text>`;
    });
    pSvg += `</svg>`;
    document.getElementById('probeRepairChart').innerHTML = pSvg;
    document.getElementById('probeNoteBox').innerHTML = tr.probeNoteHtml;

    // 11 Silent regressions table
    document.getElementById('silentHead').innerHTML = `<tr>${tr.silentCols.map((c, i) => `<th class="${i >= 3 && i <= 7 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
    const filtered = D.silentCases.filter(c => state.silentFilter === 'all' || c.stratum === state.silentFilter);
    document.getElementById('silentBody').innerHTML = filtered.map(c => {
      const isCase = c.model === '8b' && c.task === 'word-wrap' && c.turn === 1;
      const stBadge = c.stratum === 'development'
        ? `<span class="badge badge-dev">${state.lang === 'zh' ? '开发' : 'Dev'}</span>`
        : `<span class="badge badge-hold">${state.lang === 'zh' ? '留出' : 'Hold'}</span>`;
      const lostPreview = c.lost.length <= 4 ? c.lost.join(', ') : `${c.lost.slice(0, 3).join(', ')} … (+${c.lost.length - 3})`;
      const hm = v => v ? `<span class="badge badge-hit">${tr.hitLbl}</span>` : `<span class="badge badge-miss">${tr.missLbl}</span>`;
      return `
        <tr class="${isCase ? 'selected-row' : ''}">
          <td>${stBadge}</td>
          <td class="mono"><strong>${MODEL_META[c.model].short}</strong></td>
          <td class="mono">${c.task}${isCase ? ' ★' : ''}</td>
          <td class="num">T${c.turn}</td>
          <td class="num">${c.newCount}/${c.newCount}</td>
          <td class="num"><strong>${c.lost.length}</strong> / ${c.eligible}</td>
          <td class="mono" style="font-size:11.5px;" title="${c.lost.join(', ')}">${lostPreview}</td>
          <td class="num">${(100 * c.hit3.random).toFixed(1)}%</td>
          <td>${hm(c.hit3.recent)}</td>
          <td>${hm(c.hit3.impact)}</td>
          <td>${hm(c.hit3.diverse)}</td>
        </tr>
      `;
    }).join('');
  }

  // SECTION 5: EXPLORER TABS
  function renderP2SensTab() {
    const tr = t();
    const list = D.phase2.secondarySensitivity;
    const zhLabels = {
      'A excluding only the attribute failures': 'A 仅剔除 16 例字典属性错误',
      'A excluding every edit from those tasks': 'A 删去相关 4 道题全部样本',
      'A entire active suite': 'A 全测通过口径（clean）',
      'A entire active suite excluding those tasks': 'A 全测通过（删去相关 4 题）',
      'B no mapping': 'B 48 道非字典题（指定约定）',
      'B seed matches neither, intended': 'B 剔除 9 道种子已过题（指定约定）',
      'B seed matches neither, either': 'B 剔除 9 道种子已过题（任一完整）',
      'C no mapping': 'C 迁移修复去掉 12 道字典题',
      'C entire active suite': 'C 迁移修复全测通过（clean）',
      'C entire active suite no mapping': 'C 全测通过（去掉 12 道字典题）'
    };
    const fieldZh = { restored: '严格恢复', clean: '全测通过', intended: '指定约定', either: '任一完整' };
    document.getElementById('p2SensHead').innerHTML = `<tr>${tr.p2SensCols.map((c, idx) => `<th class="${idx >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
    document.getElementById('p2SensBody').innerHTML = list.map(r => {
      const zero = r.ci95_pp[0] <= 0 && r.ci95_pp[1] >= 0;
      const rightVal = r[r.right];
      const leftVal = r[r.left];
      const lbl = state.lang === 'zh' ? (zhLabels[r.label] || r.label) : r.label;
      const fTxt = state.lang === 'zh' ? (fieldZh[r.field] || r.field) : r.field;
      return `
        <tr>
          <td><strong>${lbl}</strong></td>
          <td class="num">${r.n} (${r.tasks})</td>
          <td class="num">${fTxt}</td>
          <td class="num">${rightVal} → <strong>${leftVal}</strong></td>
          <td class="num">${r.higher} / ${r.lower} / ${r.ties}</td>
          <td class="num"><strong>${r.delta_pp >= 0 ? '+' : ''}${r.delta_pp.toFixed(2)}</strong></td>
          <td class="num"><span class="badge ${zero ? 'badge-null' : 'badge-hit'}">[${r.ci95_pp[0].toFixed(2)}, ${r.ci95_pp[1].toFixed(2)}]</span></td>
        </tr>
      `;
    }).join('');
  }

  function getSensitivitySlices() {
    const sens = D.sensitivity, sAll = D.summary.all;
    return [
      { id: 'all',             n: sens.all.total.regressed,            at3: sens.all.at3,             vs: sens.all.vs_random },
      { id: 'no_dotted_tasks', n: sens.no_dotted_tasks.total.regressed,at3: sens.no_dotted_tasks.at3, vs: sens.no_dotted_tasks.vs_random },
      { id: 'strict',          n: sens.strict.total.regressed,         at3: sens.strict.at3,          vs: sens.strict.vs_random },
      { id: 'without_caps',    n: sAll.without_caps_curve.regressed.n, at3: sAll.without_caps_curve.regressed.budgets['3'], vs: null },
      { id: 'bias_check',      n: sAll.bias_check.regressed.n,         at3: sAll.bias_check.regressed.budgets['3'], vs: null },
      { id: 'partial_loss',    n: sens.partial_loss.total.regressed,   at3: sens.partial_loss.at3,    vs: sens.partial_loss.vs_random },
      { id: 'complete_loss',   n: sens.complete_loss.total.regressed,  at3: sens.complete_loss.at3,   vs: null },
      { id: 'single_loss',     n: sens.single_loss.total.regressed,    at3: sens.single_loss.at3,     vs: null },
      { id: 'multiple_loss',   n: sens.multiple_loss.total.regressed,  at3: sens.multiple_loss.at3,   vs: null },
      { id: 'new_green',       n: sens.new_green.total.regressed,      at3: sens.new_green.at3,       vs: null }
    ];
  }

  function renderSensitivityTab() {
    const tr = t();
    const slices = getSensitivitySlices();
    document.getElementById('sensHead').innerHTML = `<tr>${tr.sensCols.map((c, idx) => `<th class="${idx >= 1 && idx <= 5 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
    document.getElementById('sensBody').innerHTML = slices.map(sl => {
      const ciHtml = sl.vs
        ? `<span class="badge badge-null">${sl.vs.delta_pp >= 0 ? '+' : ''}${sl.vs.delta_pp.toFixed(2)} [${sl.vs.ci95_pp[0].toFixed(1)}, ${sl.vs.ci95_pp[1].toFixed(1)}]</span>`
        : `<span class="mono" style="font-size:11.5px;color:var(--ink-3);">${((100 * (sl.at3.diverse - sl.at3.random)) / sl.n >= 0 ? '+' : '') + ((100 * (sl.at3.diverse - sl.at3.random)) / sl.n).toFixed(1)} pp</span>`;
      return `
        <tr class="clickable ${sl.id === state.selectedSens ? 'selected-row' : ''}" data-slice="${sl.id}">
          <td><strong>${tr.sensNames[sl.id]}</strong></td>
          <td class="num">${sl.n}</td>
          <td class="num">${sl.at3.random.toFixed(2)}</td>
          <td class="num">${sl.at3.recent}</td>
          <td class="num" style="color:var(--c-impact);font-weight:700;">${sl.at3.impact}</td>
          <td class="num" style="color:var(--c-diverse);font-weight:700;">${sl.at3.diverse}</td>
          <td>${ciHtml}</td>
        </tr>
      `;
    }).join('');
    document.querySelectorAll('#sensBody tr').forEach(row => {
      row.addEventListener('click', () => { state.selectedSens = row.dataset.slice; renderSensitivityTab(); });
    });

    const cur = slices.find(x => x.id === state.selectedSens) || slices[0];
    document.getElementById('sensDetailTitle').textContent = `${tr.sensNames[cur.id]} (n = ${cur.n})`;
    document.getElementById('sensDetailSub').textContent = cur.vs
      ? `diverse − random = ${cur.vs.delta_pp >= 0 ? '+' : ''}${cur.vs.delta_pp.toFixed(2)} pp, 95% CI [${cur.vs.ci95_pp[0].toFixed(2)}, ${cur.vs.ci95_pp[1].toFixed(2)}] pp (${cur.vs.affected_clusters}/${cur.vs.clusters} ${state.lang === 'zh' ? '受影响任务' : 'affected tasks'})`
      : (state.lang === 'zh' ? '描述性切片（按 k = 3 检出率排序）。' : 'Descriptive diagnostic slice (ranked by k = 3 detection rate).');

    const sorted = [...STRAT_ORDER].sort((a, b) => cur.at3[b] - cur.at3[a]);
    document.getElementById('sensMiniBars').innerHTML = sorted.map(m => {
      const val = cur.at3[m], pct = 100 * val / cur.n;
      return `
        <div class="mbar-row">
          <div class="mbar-head">
            <span class="mbar-name"><span class="swatch" style="background:${STRAT_COLORS[m]}"></span>${tr.mShort[m]}</span>
            <span class="mbar-stat"><strong>${m === 'random' ? val.toFixed(2) : val}</strong> / ${cur.n} (${pct.toFixed(1)}%)</span>
          </div>
          <div class="mbar-track"><div class="mbar-fill" style="width:${pct.toFixed(1)}%;background:${STRAT_COLORS[m]};opacity:${m === 'random' ? '0.68' : '0.92'};"></div></div>
        </div>
      `;
    }).join('');

    const buckets = D.severity.buckets;
    const W = 440, H = 196, pad = { top: 18, right: 14, bottom: 44, left: 38 };
    const cw = W - pad.left - pad.right, ch = H - pad.top - pad.bottom;
    const slotW = cw / buckets.length;
    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Loss severity distribution">`;
    [0, 50, 100].forEach(p => {
      const yy = pad.top + ch * (1 - p / 100);
      svg += `<line x1="${pad.left}" y1="${yy}" x2="${W - pad.right}" y2="${yy}" stroke="#e4dfd5"/>`;
      svg += `<text x="${pad.left - 6}" y="${yy + 3.5}" text-anchor="end" font-size="10" fill="#6c7380" font-family="var(--mono)">${p}%</text>`;
    });
    buckets.forEach((b, i) => {
      const x0 = pad.left + i * slotW + 12, bw = (slotW - 28) / 3;
      [{ k: 'impact', pct: 100 * b.impact3 / b.n }, { k: 'diverse', pct: 100 * b.diverse3 / b.n }, { k: 'random', pct: 100 * b.random3 / b.n }].forEach((bar, j) => {
        const bh = ch * (bar.pct / 100), bx = x0 + j * (bw + 2), by = pad.top + ch - bh;
        svg += `<rect x="${bx.toFixed(1)}" y="${by.toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" rx="2.5" fill="${STRAT_COLORS[bar.k]}" opacity="${bar.k === 'random' ? '0.68' : '0.92'}"/>`;
      });
      const cx = pad.left + i * slotW + slotW / 2;
      svg += `<text x="${cx}" y="${pad.top + ch + 16}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#181a1f">${tr.sevBuckets[b.id]}</text>`;
      svg += `<text x="${cx}" y="${pad.top + ch + 31}" text-anchor="middle" font-size="10" fill="#6c7380" font-family="var(--mono)">n=${b.n}</text>`;
      svg += `<rect class="sev-hit" data-id="${b.id}" x="${pad.left + i * slotW}" y="${pad.top}" width="${slotW}" height="${ch + 34}" fill="transparent" style="cursor:pointer;"/>`;
    });
    svg += `</svg>`;
    const sevHost = document.getElementById('severityChart');
    sevHost.innerHTML = svg;
    sevHost.querySelectorAll('.sev-hit').forEach(el => {
      const b = buckets.find(x => x.id === el.dataset.id);
      el.addEventListener('mouseenter', e => {
        showTip(e, `
          <div class="tooltip-title">${tr.sevBuckets[b.id]} (n = ${b.n})</div>
          <div class="tooltip-row"><span>${tr.mShort.impact}</span><span class="mono">${b.impact3}/${b.n} (${(100 * b.impact3 / b.n).toFixed(1)}%)</span></div>
          <div class="tooltip-row"><span>${tr.mShort.diverse}</span><span class="mono">${b.diverse3}/${b.n} (${(100 * b.diverse3 / b.n).toFixed(1)}%)</span></div>
          <div class="tooltip-row"><span>${tr.mShort.random}</span><span class="mono">${b.random3.toFixed(2)}/${b.n} (${(100 * b.random3 / b.n).toFixed(1)}%)</span></div>
          <div class="tooltip-row"><span>${tr.mShort.recent}</span><span class="mono">${b.recent3}/${b.n} (${(100 * b.recent3 / b.n).toFixed(1)}%)</span></div>
        `);
      });
      el.addEventListener('mousemove', moveTip);
      el.addEventListener('mouseleave', hideTip);
    });
  }

  function renderModelsTab() {
    const tr = t();
    const st = state.modelStratum;
    const isP2 = st === 'phase2';
    const sumModels = D.summary[st].models;
    const detModels = !isP2 ? D.modelDetection[st] : null;

    const W = 820, rowH = 42, pad = { top: 24, right: 116, bottom: 28, left: 102 };
    const H = pad.top + pad.bottom + MODEL_ORDER.length * rowH;
    const leftW = 210, gap = 132, rightX = pad.left + leftW + gap, rightW = W - rightX - pad.right;

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Models chart">`;
    svg += `<text x="${pad.left}" y="14" font-size="11.5" font-weight="700" fill="#464d59">${state.lang === 'zh' ? '回归率（回归数 / 有历史修改）' : 'Regression Rate (regressed / eligible)'}</text>`;
    svg += `<text x="${rightX}" y="14" font-size="11.5" font-weight="700" fill="#464d59">${isP2 ? (state.lang === 'zh' ? '全测通过率（clean / 240 修改）' : 'Entire-Suite Clean Rate (clean / 240 edits)') : (state.lang === 'zh' ? 'k = 3 检出率（青=改动行 · 蓝=多样性 · 空心=随机）' : 'k = 3 Detection (Teal=Impact · Blue=Diverse · Hollow=Random)')}</text>`;

    [0, 25, 50].forEach(p => {
      const xx = pad.left + leftW * (p / 50);
      svg += `<line x1="${xx.toFixed(1)}" y1="${pad.top}" x2="${xx.toFixed(1)}" y2="${H - pad.bottom}" stroke="#ece8df"/>`;
      svg += `<text x="${xx.toFixed(1)}" y="${H - 8}" text-anchor="middle" font-size="10" fill="#6c7380" font-family="var(--mono)">${p}%</text>`;
    });
    const rTicks = isP2 ? [0, 15, 30] : [50, 75, 100];
    rTicks.forEach(p => {
      const xx = rightX + rightW * (isP2 ? (p / 35) : ((p - 50) / 50));
      svg += `<line x1="${xx.toFixed(1)}" y1="${pad.top}" x2="${xx.toFixed(1)}" y2="${H - pad.bottom}" stroke="#ece8df"/>`;
      svg += `<text x="${xx.toFixed(1)}" y="${H - 8}" text-anchor="middle" font-size="10" fill="#6c7380" font-family="var(--mono)">${p}%</text>`;
    });

    MODEL_ORDER.forEach((m, i) => {
      const sm = sumModels[m];
      const regRate = sm.eligible ? (100 * sm.regressed / sm.eligible) : 0;
      const cy = pad.top + i * rowH + rowH / 2;
      svg += `<text x="${pad.left - 10}" y="${cy + 4}" text-anchor="end" font-size="11.5" font-weight="700" fill="#181a1f">${MODEL_META[m].short}</text>`;
      const bw = Math.min(leftW, leftW * (regRate / 50));
      svg += `<rect x="${pad.left}" y="${cy - 8}" width="${bw.toFixed(1)}" height="16" rx="4" fill="#dc2626" opacity="0.82"/>`;
      svg += `<text x="${(pad.left + bw + 6).toFixed(1)}" y="${cy + 4}" font-size="10.8" font-family="var(--mono)" fill="#181a1f">${regRate.toFixed(1)}% (${sm.regressed}/${sm.eligible})</text>`;

      if (isP2) {
        const cleanRate = 100 * sm.clean / sm.edits;
        const cw2 = Math.min(rightW, rightW * (cleanRate / 35));
        svg += `<rect x="${rightX}" y="${cy - 8}" width="${cw2.toFixed(1)}" height="16" rx="4" fill="#0f766e" opacity="0.85"/>`;
        svg += `<text x="${(rightX + cw2 + 6).toFixed(1)}" y="${cy + 4}" font-size="10.8" font-family="var(--mono)" fill="#181a1f">${cleanRate.toFixed(1)}% (${sm.clean}/240)</text>`;
      } else if (sm.regressed > 0) {
        const dm = detModels[m].budgets['3'];
        const mapR = p => rightX + rightW * Math.max(0, Math.min(1, (p - 50) / 50));
        const rX = mapR(100 * dm.random / sm.regressed), dX = mapR(100 * dm.diverse / sm.regressed), iX = mapR(100 * dm.impact / sm.regressed);
        svg += `<line x1="${Math.min(rX, dX, iX)}" y1="${cy}" x2="${Math.max(rX, dX, iX)}" y2="${cy}" stroke="#cbd5e1" stroke-width="3" stroke-linecap="round"/>`;
        svg += `<circle cx="${rX}" cy="${cy}" r="4.5" fill="#fff" stroke="${STRAT_COLORS.random}" stroke-width="2.2"/>`;
        svg += `<circle cx="${dX}" cy="${cy}" r="5.1" fill="${STRAT_COLORS.diverse}"/>`;
        svg += `<circle cx="${iX}" cy="${cy}" r="4.6" fill="${STRAT_COLORS.impact}"/>`;
      }
    });
    svg += `</svg>`;
    document.getElementById('modelsChart').innerHTML = svg;

    if (isP2) {
      document.getElementById('modelsHead').innerHTML = `<tr>${tr.modelColsP2.map((c, idx) => `<th class="${idx >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
      document.getElementById('modelsBody').innerHTML = MODEL_ORDER.map(m => {
        const sm = sumModels[m];
        return `
          <tr>
            <td><strong>${MODEL_META[m].full}</strong></td>
            <td class="num">${sm.eligible} / ${sm.edits}</td>
            <td class="num">${sm.invalid} / ${sm.truncated}</td>
            <td class="num">${sm.prior.toLocaleString()}</td>
            <td class="num">${sm.lost.toLocaleString()}</td>
            <td class="num"><strong>${sm.regressed}</strong> (${fmtPct(sm.regressed, sm.eligible)})</td>
            <td class="num">${sm.silent}</td>
            <td class="num">${sm.new_ok}</td>
            <td class="num">${sm.clean}</td>
          </tr>
        `;
      }).join('');
    } else {
      document.getElementById('modelsHead').innerHTML = `<tr>${tr.modelColsP1.map((c, idx) => `<th class="${idx >= 2 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
      document.getElementById('modelsBody').innerHTML = MODEL_ORDER.map(m => {
        const sm = sumModels[m], dm = detModels[m].budgets['3'];
        return `
          <tr>
            <td><strong>${MODEL_META[m].full}</strong></td>
            <td><span class="badge ${MODEL_META[m].cohort === 'pilot' ? 'badge-dev' : 'badge-hold'}">${MODEL_META[m].cohort === 'pilot' ? tr.cohortPilot : tr.cohortExp}</span></td>
            <td class="num">${sm.eligible} / ${sm.edits}</td>
            <td class="num">${sm.invalid} / ${sm.truncated}</td>
            <td class="num"><strong>${sm.regressed}</strong> (${fmtPct(sm.regressed, sm.eligible)})</td>
            <td class="num">${sm.silent}</td>
            <td class="num">${sm.new_ok}</td>
            <td class="num">${sm.clean}</td>
            <td class="num">${dm.random.toFixed(2)}</td>
            <td class="num">${dm.recent}</td>
            <td class="num" style="color:var(--c-impact);font-weight:700;">${dm.impact}</td>
            <td class="num" style="color:var(--c-diverse);font-weight:700;">${dm.diverse}</td>
          </tr>
        `;
      }).join('');
    }
  }

  function renderTurnsTab() {
    const tr = t();
    const isP2 = state.turnStratum === 'phase2';
    const turns = ['1', '2', '3', '4'];
    const sTurns = D.summary[state.turnStratum].turns;
    const dTurns = !isP2 ? D.turnDetection.all : null;

    const W = 720, H = 212, pad = { top: 26, right: 26, bottom: 38, left: 46 };
    const cw = W - pad.left - pad.right, ch = H - pad.top - pad.bottom;

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Regression rate across turns 1 to 4">`;
    [0, 10, 20, 30].forEach(p => {
      const yy = pad.top + ch * (1 - p / 35);
      svg += `<line x1="${pad.left}" y1="${yy}" x2="${W - pad.right}" y2="${yy}" stroke="#ece8df"/>`;
      svg += `<text x="${pad.left - 8}" y="${yy + 4}" text-anchor="end" font-size="10.5" fill="#6c7380" font-family="var(--mono)">${p}%</text>`;
    });
    const slotW = cw / 4;
    turns.forEach((tn, i) => {
      const st = sTurns[tn];
      const regRate = 100 * st.regressed / st.eligible;
      const cx = pad.left + slotW * i + slotW / 2;
      const bh = ch * (regRate / 35), y = pad.top + ch - bh;
      svg += `<rect x="${cx - 32}" y="${y}" width="64" height="${bh}" rx="6" fill="${isP2 ? '#0f766e' : '#2563eb'}" opacity="0.84"/>`;
      svg += `<text x="${cx}" y="${y - 7}" text-anchor="middle" font-size="11.5" font-weight="700" font-family="var(--mono)" fill="#181a1f">${regRate.toFixed(1)}% (${st.regressed})</text>`;
      svg += `<text x="${cx}" y="${pad.top + ch + 18}" text-anchor="middle" font-size="12" font-weight="700" fill="#181a1f">${state.lang === 'zh' ? '第 ' + tn + ' 轮' : 'Turn ' + tn}</text>`;
      svg += `<text x="${cx}" y="${pad.top + ch + 33}" text-anchor="middle" font-size="10.5" fill="#6c7380" font-family="var(--mono)">${state.lang === 'zh' ? '静默 ' : 'silent '}${st.silent} · ${st.prior.toLocaleString()} ${state.lang === 'zh' ? '旧测' : 'prior'}</text>`;
    });
    svg += `</svg>`;
    document.getElementById('turnsChart').innerHTML = svg;

    if (isP2) {
      document.getElementById('turnsHead').innerHTML = `<tr>${tr.turnColsP2.map((c, idx) => `<th class="${idx >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
      document.getElementById('turnsBody').innerHTML = turns.map(tn => {
        const st = sTurns[tn];
        return `
          <tr>
            <td><strong>${state.lang === 'zh' ? '第 ' + tn + ' 轮' : 'Turn ' + tn}</strong></td>
            <td class="num">${st.eligible} / ${st.edits}</td>
            <td class="num">${st.invalid} / ${st.truncated}</td>
            <td class="num">${st.prior.toLocaleString()}</td>
            <td class="num">${st.lost.toLocaleString()}</td>
            <td class="num"><strong>${st.regressed}</strong> (${fmtPct(st.regressed, st.eligible)})</td>
            <td class="num">${st.silent}</td>
            <td class="num">${st.new_ok}</td>
            <td class="num">${st.clean}</td>
          </tr>
        `;
      }).join('');
    } else {
      document.getElementById('turnsHead').innerHTML = `<tr>${tr.turnColsP1.map((c, idx) => `<th class="${idx >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
      document.getElementById('turnsBody').innerHTML = turns.map(tn => {
        const st = sTurns[tn], dt = dTurns[tn].budgets['3'];
        return `
          <tr>
            <td><strong>${state.lang === 'zh' ? '第 ' + tn + ' 轮' : 'Turn ' + tn}</strong></td>
            <td class="num">${st.eligible} / ${st.edits}</td>
            <td class="num">${st.invalid} / ${st.truncated}</td>
            <td class="num">${st.prior.toLocaleString()}</td>
            <td class="num">${st.lost.toLocaleString()}</td>
            <td class="num"><strong>${st.regressed}</strong> (${fmtPct(st.regressed, st.eligible)})</td>
            <td class="num">${st.silent}</td>
            <td class="num">${st.new_ok}</td>
            <td class="num">${st.clean}</td>
            <td class="num">${dt.random.toFixed(2)}</td>
            <td class="num">${dt.recent}</td>
            <td class="num" style="color:var(--c-impact);font-weight:700;">${dt.impact}</td>
            <td class="num" style="color:var(--c-diverse);font-weight:700;">${dt.diverse}</td>
          </tr>
        `;
      }).join('');
    }
  }

  function renderTasksTab() {
    const tr = t();
    let list = D.tasks.slice();
    if (state.taskFilter === 'development') list = list.filter(x => x.stratum === 'development');
    else if (state.taskFilter === 'holdout') list = list.filter(x => x.stratum === 'holdout');
    else if (state.taskFilter === 'silent') list = list.filter(x => x.silent > 0);
    else if (state.taskFilter === 'zero') list = list.filter(x => x.regressed === 0);

    if (state.taskSort === 'reg') list.sort((a, b) => (b.regressed - a.regressed) || a.task.localeCompare(b.task));
    else list.sort((a, b) => a.task.localeCompare(b.task));

    if (list.length && !list.some(x => x.task === state.selectedTask)) state.selectedTask = list[0].task;

    const host = document.getElementById('taskHeatmap');
    host.innerHTML = list.map(tk => {
      const stTxt = tk.stratum === 'development' ? (state.lang === 'zh' ? '开发' : 'Dev') : (state.lang === 'zh' ? '留出' : 'Hold');
      const cells = MODEL_ORDER.map(m => {
        const turns = tk.models[m];
        const regCnt = turns.filter(x => x.r).length;
        const hasSil = turns.some(x => x.s);
        const cls = regCnt === 0 ? 'r0' : regCnt === 1 ? 'r1' : regCnt === 2 ? 'r2' : 'r3';
        return `<span class="mcell ${cls} ${hasSil ? 'has-silent' : ''}">${regCnt}</span>`;
      }).join('');
      return `
        <button type="button" class="task-row-card ${tk.task === state.selectedTask ? 'active' : ''}" data-task="${tk.task}">
          <span class="task-name-col">
            <span class="task-name" style="display:block;">${tk.task}</span>
            <span class="task-sub"><span>${stTxt}</span>${tk.dotted ? `<span>· ${state.lang === 'zh' ? '点号' : 'dot'}</span>` : ''}${tk.silent > 0 ? `<span style="color:var(--c-alert);font-weight:700;">· ${tk.silent}S</span>` : ''}</span>
          </span>
          <span class="model-cells">${cells}</span>
          <span class="task-reg-tot">${tk.regressed}</span>
        </button>
      `;
    }).join('');
    host.querySelectorAll('.task-row-card').forEach(el => {
      el.addEventListener('click', () => { state.selectedTask = el.dataset.task; renderTasksTab(); });
    });

    const sel = D.tasks.find(x => x.task === state.selectedTask) || D.tasks[0];
    const stFull = sel.stratum === 'development' ? tr.strDev : tr.strHold;
    const rowsHtml = MODEL_ORDER.map(m => {
      const tds = sel.models[m].map(x => {
        if (!x.rn && x.e === 0) return `<td class="mono" style="color:#9ca3af;">✕ E=0</td>`;
        if (x.r) {
          const flags = [];
          if (x.s) flags.push('S');
          if (!x.rn) flags.push('✕');
          return `<td class="mono" style="background:${x.s ? '#fee2e2' : '#fff7ed'};font-size:11.5px;"><strong>L=${x.l}/${x.e}</strong> ${flags.join('')} <span style="color:#475569;">${x.d3 ? 'D✓' : 'D·'} ${x.i3 ? 'I✓' : 'I·'}</span></td>`;
        }
        const cleanLbl = state.lang === 'zh' ? '全过' : 'clean';
        const newLbl = state.lang === 'zh' ? '新测过' : 'new✓';
        const zeroLbl = state.lang === 'zh' ? '无退化' : '0 lost';
        return `<td class="mono" style="font-size:11.5px;color:${x.cl ? '#047857' : '#64748b'};">E=${x.e} ${x.cl ? cleanLbl : (x.ok ? newLbl : zeroLbl)}</td>`;
      }).join('');
      return `<tr><td class="mono"><strong>${MODEL_META[m].short}</strong></td>${tds}</tr>`;
    }).join('');

    document.getElementById('taskDetailBox').innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:baseline; flex-wrap:wrap; gap:8px; margin-bottom:6px;">
        <strong>${tr.taskDetailHint(sel.task, stFull, sel.regressed, sel.silent)}</strong>
        <span class="mono" style="font-size:12px; color:var(--ink-2);">@3: Impact ${sel.at3.impact} · Diverse ${sel.at3.diverse} · Random ${sel.at3.random.toFixed(2)} · Recent ${sel.at3.recent}</span>
      </div>
      <div class="panel-note" style="margin-bottom:10px;">${tr.taskDetailSub}</div>
      <div class="table-scroll">
        <table>
          <thead><tr><th>${state.lang === 'zh' ? '模型' : 'Model'}</th><th>T1</th><th>T2</th><th>T3</th><th>T4</th></tr></thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>
    `;
  }

  function syncSeg(selector, val) {
    document.querySelectorAll(`${selector} .seg-btn`).forEach(btn => btn.classList.toggle('active', btn.dataset.val === val));
  }

  function renderAll() {
    applyStaticI18n();
    renderAlignmentSection();
    renderFeedbackSection();
    renderDetectionSection();
    renderCasesSection();
    renderP2SensTab();
    renderSensitivityTab();
    renderModelsTab();
    renderTurnsTab();
    renderTasksTab();
  }

  document.querySelectorAll('.lang-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      state.lang = btn.dataset.lang;
      try { localStorage.setItem('retain_lang', state.lang); } catch (e) {}
      renderAll();
    });
  });

  function bindSeg(selector, key, cb) {
    document.querySelectorAll(`${selector} .seg-btn`).forEach(btn => {
      btn.addEventListener('click', () => {
        state[key] = btn.dataset.val;
        syncSeg(selector, state[key]);
        cb();
      });
    });
  }

  bindSeg('#alignDenomCtrl', 'alignDenom', renderAlignmentSection);
  bindSeg('#fbCohortCtrl', 'fbCohort', renderFeedbackSection);
  bindSeg('#fbFieldCtrl', 'fbField', renderFeedbackSection);
  bindSeg('#stratumCtrl', 'stratum', renderDetectionSection);
  bindSeg('#subsetCtrl', 'subset', renderDetectionSection);
  bindSeg('#budgetCtrl', 'budget', renderDetectionSection);
  bindSeg('#caseStratCtrl', 'caseStrat', renderCasesSection);
  bindSeg('#silentFilterCtrl', 'silentFilter', renderCasesSection);
  bindSeg('#modelStratumCtrl', 'modelStratum', renderModelsTab);
  bindSeg('#turnStratumCtrl', 'turnStratum', renderTurnsTab);
  bindSeg('#taskFilterCtrl', 'taskFilter', renderTasksTab);
  bindSeg('#taskSortCtrl', 'taskSort', renderTasksTab);

  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      state.explorerTab = btn.dataset.tab;
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === state.explorerTab));
      document.querySelectorAll('.tab-pane').forEach(p => p.classList.toggle('active', p.id === 'tab-' + state.explorerTab));
    });
  });

  renderAll();
})();
