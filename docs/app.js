/* Retain · Bilingual Interactive Research Visualization Engine
   Offline vanilla JS + inline SVG. Reads from frozen window.RETAIN_DATA. */
(function () {
  'use strict';

  const D = window.RETAIN_DATA;
  if (!D) return;

  const MODEL_META = {
    '4b':  { short: 'Qwen3-4B',   full: 'Qwen3-4B-Instruct-2507' },
    '8b':  { short: 'Qwen3-8B',   full: 'Qwen3-8B' },
    '7b':  { short: 'Mistral-7B', full: 'Mistral-7B-Instruct-v0.3' },
    'phi': { short: 'Phi-4-mini', full: 'Phi-4-mini-instruct' },
    '9b':  { short: 'Qwen3.5-9B', full: 'Qwen3.5-9B' },
    '14b': { short: 'Qwen3-14B',  full: 'Qwen3-14B' }
  };
  const MODEL_ORDER = ['4b', '8b', '7b', 'phi', '9b', '14b'];

  const STRAT_COLORS = {
    impact:  '#175c55',
    diverse: '#2f558c',
    random:  '#7c828c',
    recent:  '#b34a26'
  };
  const STRAT_ORDER = ['impact', 'diverse', 'random', 'recent'];

  const ARM_ORDER_A = ['concrete', 'input_observed', 'observed', 'observed_expected', 'types', 'input_only', 'generic', 'input_expected', 'kind', 'neutral', 'expected'];
  const ARM_ORDER_C = ['types', 'input_observed', 'concrete', 'observed', 'input_expected', 'clarification', 'observed_expected', 'input_only', 'kind', 'expected', 'generic', 'neutral'];

  const I18N = {
    en: {
      pageTitle: "Retain · The old tests pass. Did the edit work?",
      navExample: "Examples",
      navAlignment: "Conventions",
      navFeedback: "Repairs",
      navDetection: "Testing",
      navExplorer: "Data",
      navProtocol: "Methods",
      briefLinkText: "Brief",

      heroTitle: "The old tests pass. Did the edit work?",
      heroLead: "A formatter printed -,123 for -123. One model wrote four patches. Pick one and try a few inputs to see what it fixed and what it broke.",

      specTabInsert: "Where to insert a character",
      specTabWrap: "Wrapping empty text",
      insertPromptLbl: 'Prompt given to 6 local models',
      insertOrigBtn: 'Original prompt',
      insertClarBtn: "Specify the starting index",
      insertCallLbl: 'Test call',
      insertCallOpts: '0-based → "a*b"  ·  1-based → "*ab"',

      wrapIntro: "Qwen3-8B added support for multiple lines and passed all six new tests. Empty text now returned [\"\"] instead of [], breaking two old tests. Pick three checks and see if they catch the error.",
      wrapNewLbl: 'New tests',
      wrapOldLbl: 'Old tests broken',
      wrapDiffLbl: 'Empty input',

      sum1Title: "1. How many fixes worked?",
      sum1Body: "Using old tests to choose a patch avoided 50 regressions. Eight of those patches passed every check. In 40, every output still matched the old program.",
      sum2Title: "2. How far did the edit spread?",
      sum2Body: "When only one branch needed a change, the other broke in 123 of 720 edits with a shared return. With separate returns it broke in 54.",
      sum3Title: "3. Which old tests still apply?",
      sum3Body: "After a rule change, the old tests flagged 96 of 144 edits. When we checked only what still had to work, the count fell to 28.",

      secAlignTitle: "4. What changes when the request is clearer?",
      secAlignDesc: "The first request on 60 tasks left out one convention, such as how to count positions or break ties. Compare the same answers under different scoring rules.",
      lblDenom: 'Scope',
      den288: "48 tasks · two conventions",
      den360: "All 60 tasks",
      den234: "39 tasks · neither rule passed initially",
      famNames: {
        mapping: 'Dictionary access',
        index: 'Indexing',
        boundary: 'Threshold / boundary',
        missing: 'Missing value',
        tie: 'Tie-breaking'
      },
      alignment360: "Regressions fell from 94 to 83. The ones that passed all new tests rose from 16 to 27, including 20 on boundary cases.",
      alignment234: "On these 39 tasks, 21 answers gained a pass under either rule and 21 lost one.",

      secFbTitle: "5. Does seeing the actual error help?",
      secFbDesc: "Both prompts give the failing input and expected result. One also shows the actual output or exception. A strict repair fixes all newly broken tests and keeps the others that still passed.",
      lblCohort: 'Failure set',
      cohA: 'First 126 cases',
      cohC: '55 new cases',
      lblEndpoint: 'Scoring rule',
      epRestored: 'Strict restoration',
      epClean: 'Full test suite',
      epTarget: 'Single failing check',
      armNames: {
        generic: 'Generic reminder',
        input_only: 'Input only',
        expected: 'Expected only',
        observed: 'Actual output only',
        input_expected: 'Input + expected (base)',
        input_observed: 'Input + actual output',
        observed_expected: 'Actual + expected',
        concrete: 'Input + expected + actual',
        kind: 'Error category',
        types: 'Argument types',
        neutral: 'Length-matched reminder',
        clarification: 'Convention sentence'
      },
      fbCompareTitle: "How much did the error message help?",
      fbCompareSub: "The chart shows the change in strict repair rates in percentage points.",
      fbStrataCols: ['Subset', 'First set (126)', 'New tasks (55)'],
      fbCompareNote: "With the actual error, strict repairs rose from 14 to 33 in 126 cases. Dictionary lookup errors accounted for 14 of the 19 extra repairs. On 55 new cases, the count rose from 11 to 12.",

      secDetTitle: "6. Which three old tests would you run?",
      secDetDesc: "New checks passed in 11 of 167 regressions in the first set and 29 of 267 in the second. How many would a small sample of old tests catch?",
      lblStratum: 'Task set',
      lblSubset: 'Subset',
      lblBudget: 'Budget',
      strAll: 'First 40 tasks',
      strDev: 'Dev (16)',
      strHold: 'Holdout (24)',
      strP2: 'Second 60-task chain',
      strP2Short: 'Second 60 chain',
      subAllReg: 'All regressions',
      subSilent: 'New tests passed',
      subRunnable: 'Runnable code',
      subUncapped: 'No timeouts',
      mImpact: 'Changed lines',
      mDiverse: 'Coverage diversity',
      mRandom: 'Random',
      mRecent: 'Newest first',
      mShort: { impact: 'Changed lines', diverse: 'Diversity', random: 'Random', recent: 'Newest' },
      curveTitleFmt: (str, sub, n) => `${str} · ${sub} (n = ${n})`,
      curveSubFmt: () => 'Hover or click a budget column to inspect hits and share of tests run.',
      snapTitleFmt: (k, n) => `Caught at k = ${k} (n = ${n})`,
      snapSubFmt: (str, sub) => `${str} · ${sub}`,
      costBoxFmt: (k, runs, prior, pct, saved) =>
        `Runs ${runs.toLocaleString()} of ${prior.toLocaleString()} prior checks (${pct}% of the full suite, ${saved}% fewer checks).`,
      costBoxSubFmt: () => '',
      forestTitle: 'Paired differences at k = 3 across task sets',
      forestSub: '95% intervals resampled by task. Hollow dots span zero.',
      reversalTitle: 'Holdout and second-set rankings at k = 3',
      reversalSub: 'Both the 24-task holdout and the 60-task chain put coverage diversity below random sampling.',
      contrastLabels: { random: 'Diversity − Random', recent: 'Diversity − Newest', impact: 'Diversity − Changed lines' },
      stratumShort: { all: 'First 40', development: 'Dev (16)', holdout: 'Holdout (24)', phase2: 'Second 60' },
      ciSpansZero: 'Spans 0',
      ciPos: 'Above 0',
      ciNeg: 'Below 0',
      disagreeTitle: "Which regressions did only one method catch?",
      disagreeDivLbl: (n) => `Caught by diversity only (${n} edits, including 4 on word-wrap T1)`,
      disagreeImpLbl: (n) => `Caught by changed lines only (${n} edits across 10 tasks, including 7 in holdout)`,
      disagreeNote: 'Across the 60-task chain (267 regressions), random sampling (233.0) beat diversity (222), changed lines (223), and newest-first (214).',

      stripHeadFmt: (m) => `13 old tests · ${m} (k = 3)`,
      stripHit: 'Caught at k = 3',
      stripMiss: 'Missed at k = 3',
      stripProb: '42.3% chance of catching',
      stripDesc: {
        diverse: 'Picks [0.06, 0.01, 0.02] · covers the empty-input branch and catches both broken tests.',
        impact: 'Picks [0.06, 0.11, 0.12] · stays on edited multi-word lines and misses both empty-input checks.',
        recent: 'Picks [0.01, 0.02, 0.03] · round-0 ordering lands directly on 0.01 and 0.02.',
        random: 'Picking 3 of 13 tests at random catches 0.01 or 0.02 with probability 42.3%.'
      },

      secExpTitle: "More data from the four-turn study",
      secExpDesc: "Explore the first 40 tasks and the 60 follow-up tasks by model, turn and test budget.",
      tabControls: 'Earlier checks',
      tabP2Sens: 'New-task subsets',
      tabSens: 'First-set subsets',
      tabModels: '6 models',
      tabTurns: '4 turns',
      tabTasks: '40-task matrix',

      p1ControlsTitle: "Dictionary access and clarification before the edit",
      p1ControlsSub: "On 27 failures involving dictionary access, explaining the notation raised repairs from 1 to 15. On the same six tasks, giving that information up front cut regressions from 14 to 3 in 36 edits.",
      clarCols: ['Task', 'Turn', 'Reg. (orig → clar)', 'Lost checks', 'New OK', 'All pass'],
      probeTitle: 'Extra input check (1,920 base inputs)',
      probeSub: '48 additional base inputs per task run against the first 40 tasks.',
      probeNoteHtml: 'All 173 clean edits passed every extra input (8,264/8,264 checks). Across the remaining edits, extra inputs found 5 additional regressions (3 tasks, 14 checks). Under the stricter augmented check, first-set repair counts moved from 14 / 15 / 33 to 12 / 14 / 33.',
      silentTableTitle: 'All 11 regressions where every new test passed (first 40 tasks)',
      silentTableSub: 'Out of 210 edits where all new tests passed.',
      fAll11: 'All (11)',
      fDev3: 'Dev (3)',
      fHold8: 'Holdout (8)',
      silentCols: ['Split', 'Model', 'Task', 'Turn', 'New', 'Lost / Old', 'Lost IDs', 'Random @3', 'Newest', 'Changed', 'Diversity'],
      hitLbl: 'Hit',
      missLbl: 'Miss',

      p2SensTitle: 'New-task subset checks (10 comparisons)',
      p2SensSub: 'Omitting dictionary or seed-passing tasks and checking full-suite pass rates.',
      p2SensCols: ['Subset', 'n (tasks)', 'Scoring rule', 'Base → Treated', 'Better / Worse / Same', 'Δ (pp)', '95% CI'],

      sensTableTitle: 'First-set detection at k = 3 across subsets',
      sensTableSub: 'Click any row to compare selection rules below.',
      sensCols: ['Subset', 'n', 'Random @3', 'Newest @3', 'Changed @3', 'Diversity @3', 'Diversity − Random (95% CI)'],
      sevTitle: 'How many old tests break at once (first set, n = 167)',
      sevSub: "A regression broke a median of nine checks. In 78 of 167 cases, it broke at least ten.",
      sevBuckets: { b1: '1 lost', b23: '2 or 3 lost', b49: '4 to 9 lost', b10: '10+ lost' },
      sensNames: {
        all: 'All regressions',
        no_dotted_tasks: 'Excl. 6 dictionary-notation tasks (34)',
        strict: 'Runnable & no timeouts',
        without_caps: 'Excl. 9 timeout pairs',
        bias_check: 'Runnable code only',
        partial_loss: 'Partial loss (<100% lost)',
        complete_loss: 'Complete loss (100% lost)',
        single_loss: 'Single broken test',
        multiple_loss: '2+ broken tests',
        new_green: 'New tests all passed'
      },

      modelsChartTitle: 'Results by local model',
      modelsChartSub: 'Breakdown across the six local 4-bit models.',
      modelColsP1: ['Model', 'With prior', 'Invalid / Trunc', 'Regressed (%)', 'New green', 'New OK', 'All pass', 'Random @3', 'Newest @3', 'Changed @3', 'Diversity @3'],
      modelColsP2: ['Model', 'With prior / 240', 'Invalid / Trunc', 'Old tests', 'Lost', 'Regressed (%)', 'New green', 'New OK', 'All pass'],

      turnsChartTitle: 'Regressions across turns 1 to 4',
      turnsChartSub: 'Compare turn-by-turn trends on the first 40 tasks and the second 60-task chain.',
      turnColsP1: ['Turn', 'With prior / 240', 'Invalid / Trunc', 'Old tests', 'Lost', 'Regressed (%)', 'New green', 'New OK', 'All pass', 'Random @3', 'Newest @3', 'Changed @3', 'Diversity @3'],
      turnColsP2: ['Turn', 'With prior / 360', 'Invalid / Trunc', 'Old tests', 'Lost', 'Regressed (%)', 'New green', 'New OK', 'All pass'],

      lblFilter: 'Filter',
      lblSort: 'Sort',
      tfAll: 'All 40',
      tfDev: 'Dev (16)',
      tfHold: 'Holdout (24)',
      tfSilent: 'New tests green',
      tfZero: 'Zero reg (3)',
      tsReg: 'Most regressions',
      tsName: 'By name',
      taskMatrixLegend: "Models run from Qwen3-4B to Qwen3-14B in the order shown. Each number counts regressions over four turns. A dark border marks a regression that passed all new tests. Select a task to see its edits.",
      taskDetailHint: (tk, st, reg, sil) => `${tk} (${st}) · ${reg} regressions in 24 edits, ${sil} with new tests green`,
      taskDetailSub: 'Per-model results over four turns (E = old tests, L = lost, S = new tests green, × = non-runnable, D/I = diversity/changed-lines hit at k = 3).',

      secMethodTitle: "How we tested",
      methodLeftHtml: `<p>We tested six models on constructed Python functions. Two of them also edited 261 historical revisions from 30 repositories.</p>`,
      methodRightHtml: `<p>We checked the requested changes and the behavior that should stay the same on separate inputs.</p>`,
      footerLeft: "Retain · Python code editing",
      footerHtmlLbl: "Printable brief",
      footerMdLbl: 'Markdown'
    },

    zh: {
      pageTitle: "Retain · 旧功能保住了，新要求改对了吗？",
      navExample: "实例",
      navAlignment: "需求约定",
      navFeedback: "修复反馈",
      navDetection: "回归抽检",
      navExplorer: "更多数据",
      navProtocol: "实验说明",
      briefLinkText: "简报",

      heroTitle: "旧功能保住了，新要求改对了吗？",
      heroLead: "一个数字格式化函数把 -123 写成了 -,123。模型给了四份修改。选一份，再换几个数字，看看修好了哪些输入，又改坏了哪些。",

      specTabInsert: "字符插入位置",
      specTabWrap: "空文本换行",
      insertPromptLbl: '给 6 个本地模型的修改提示',
      insertOrigBtn: '原始提示',
      insertClarBtn: "写明下标从几开始",
      insertCallLbl: '测试输入',
      insertCallOpts: '0 起始 → "a*b"  ·  1 起始 → "*ab"',

      wrapIntro: "Qwen3-8B 给换行函数加上了多行支持，6 条新测试全过。可是一碰到空文本，原来的 [] 就变成了 [\"\"]。从 13 条旧测试里抽 3 条，能发现这个问题吗？",
      wrapNewLbl: '新增测试',
      wrapOldLbl: '弄坏旧测试',
      wrapDiffLbl: '空输入结果',

      sum1Title: "1. 避免了回归，问题修好了吗？",
      sum1Body: "参考旧测试挑答案后，有 50 组避免了回归。其中 8 组全部通过，40 组的输出和修改前完全一样，另有 2 组还有漏改。",
      sum2Title: "2. 只改一个分支，另一个也会变吗？",
      sum2Body: "只改一个分支时，如果两个分支共用一处返回逻辑，720 次修改里有 123 次误改了另一边。分开写后降到 54 次。",
      sum3Title: "3. 哪些旧测试该继续用？",
      sum3Body: "规则变了，原样沿用旧测试会把 144 份修改中的 96 份标成回归。只检查仍然有效的要求，数字就降到了 28。",

      secAlignTitle: "4. 补上一句说明，模型改对了什么？",
      secAlignDesc: "在 60 道题的第一轮要求里，我们各省掉一个约定，比如下标从几开始、平局时先选谁。给同一道题补上一句说明，换两种标准给修改结果打分。",
      lblDenom: '样本范围',
      den288: "48 题 · 两种约定",
      den360: "全部 60 题",
      den234: "39 题 · 初始代码两种都没通过",
      famNames: {
        mapping: '字典读写',
        index: '下标起点',
        boundary: '阈值边界',
        missing: '缺失值默认',
        tie: '平局规则'
      },
      alignment360: "回归从 94 次降到 83 次。其中，新测试全过的回归从 16 次增到 27 次，有 20 次出在边界题上。",
      alignment234: "在这 39 道题上，前后各有 128 份通过。有 21 份从未通过变成通过，另有 21 份相反。",

      secFbTitle: "5. 把实际报错告诉模型，能多修好几次？",
      secFbDesc: "两种提示都给出失败的输入和预期结果，其中一种再附上实际输出或报错。严格恢复指把这次改坏的测试都修好，同时保住修复前仍能通过的测试。",
      lblCohort: '失败样本',
      cohA: '先期 126 例',
      cohC: '新题 55 例',
      lblEndpoint: '评分标准',
      epRestored: '严格恢复',
      epClean: '全部通过',
      epTarget: '报错样例通过',
      armNames: {
        generic: '笼统提醒',
        input_only: '仅给失败输入',
        expected: '仅给预期结果',
        observed: '仅给实际输出/报错',
        input_expected: '输入 + 预期（基线）',
        input_observed: '输入 + 实际输出',
        observed_expected: '实际输出 + 预期',
        concrete: '输入 + 预期 + 实际输出',
        kind: '仅给错误类别',
        types: '仅给参数类型',
        neutral: '等字数中性提醒',
        clarification: '直接给约定句子'
      },
      fbCompareTitle: "补上报错后，两批题的结果差多少？",
      fbCompareSub: "图中比较补上实际结果前后，严格恢复率差了多少个百分点。",
      fbStrataCols: ['子类', '先期样本 (126)', '新题 (55)'],
      fbCompareNote: "先期多修好的 19 例里，14 例涉及字典取值报错。换到 55 个新例子，只多修好 1 例。",

      secDetTitle: "6. 只能再跑三条旧测试，你会挑哪三条？",
      secDetDesc: "先期 167 次回归中有 11 次通过了全部新测试，后续 267 次中有 29 次。抽几条旧测试，能找出多少这样的回归？",
      lblStratum: '题目集合',
      lblSubset: '关注范围',
      lblBudget: '预算',
      strAll: '先期 40 题',
      strDev: '开发集 (16)',
      strHold: '留出集 (24)',
      strP2: '后续 60 题链',
      strP2Short: '后续 60 题链',
      subAllReg: '全部回归',
      subSilent: '新测全过',
      subRunnable: '仅可运行代码',
      subUncapped: '排除超时截断',
      mImpact: '按改动行',
      mDiverse: '覆盖多样性',
      mRandom: '随机抽样',
      mRecent: '按最近测试',
      mShort: { impact: '改动行', diverse: '多样性', random: '随机', recent: '最近' },
      curveTitleFmt: (str, sub, n) => `${str} · ${sub}（n = ${n}）`,
      curveSubFmt: () => '悬停或点击任意预算列，可查看检出数与测试量占比。',
      snapTitleFmt: (k, n) => `k = ${k} 检出情况（n = ${n}）`,
      snapSubFmt: (str, sub) => `${str} · ${sub}`,
      costBoxFmt: (k, runs, prior, pct, saved) =>
        `共运行 ${runs.toLocaleString()} / ${prior.toLocaleString()} 条旧测试（占完整测试的 ${pct}%，省掉 ${saved}%）。`,
      costBoxSubFmt: () => '',
      forestTitle: 'k = 3 时各题目集合的差值对比',
      forestSub: '按题目重抽样的 95% 区间，空心圆点表示区间跨越零点。',
      reversalTitle: '留出集与后续 60 题的 k = 3 排序',
      reversalSub: '在 24 题留出集和 60 题四轮链上，覆盖多样性都低于随机抽样。',
      contrastLabels: { random: '覆盖多样性 − 随机抽样', recent: '覆盖多样性 − 最近测试', impact: '覆盖多样性 − 改动行' },
      stratumShort: { all: '先期 40 题', development: '开发集 (16)', holdout: '留出集 (24)', phase2: '后续 60 题' },
      ciSpansZero: '跨越零点',
      ciPos: '高于零',
      ciNeg: '低于零',
      disagreeTitle: "只被一种方法检出的回归",
      disagreeDivLbl: (n) => `仅多样性检出（${n} 次，其中 4 次在 word-wrap 第一轮）`,
      disagreeImpLbl: (n) => `仅改动行检出（${n} 次，分布在 10 题中）`,
      disagreeNote: '在后续 60 题四轮链（267 次回归）上，随机抽样（233.0）高于覆盖多样性（222）、改动行（223）与最近测试（214）。',

      stripHeadFmt: (m) => `13 条旧测试 · ${m}（k = 3）`,
      stripHit: 'k = 3 命中',
      stripMiss: 'k = 3 漏检',
      stripProb: '命中概率 42.3%',
      stripDesc: {
        diverse: '抽中 [0.06, 0.01, 0.02] · 路径多样性覆盖到空输入分支，命中两条退化测试。',
        impact: '抽中 [0.06, 0.11, 0.12] · 三条名额全落在多词改动行上，漏掉空输入边界。',
        recent: '抽中 [0.01, 0.02, 0.03] · 初始顺序恰好落在 0.01 与 0.02。',
        random: '从 13 条里随机抽 3 条，抽中 0.01 或 0.02 的概率为 42.3%。'
      },

      secExpTitle: "多轮修改的逐题结果",
      secExpDesc: "这里可以按模型、轮次和测试预算查看前两批题的结果，也可以点开最初 40 道题的逐题记录。",
      tabControls: '先期补充测试',
      tabP2Sens: '新题分组复核',
      tabSens: '先期分组复核',
      tabModels: '6 个模型',
      tabTurns: '四轮趋势',
      tabTasks: '40 题矩阵',

      p1ControlsTitle: "字典取值与修改前的提示",
      p1ControlsSub: "27 个失败样例涉及字典的点号写法。说明取值方式后，修好的从 1 个增加到 15 个。在同样的 6 道题上，提前说明取值方式，36 次修改里的回归就从 14 次降到 3 次。",
      clarCols: ['任务', '轮次', '回归 (原→澄)', '弄坏旧测', '新测全过', '全部通过'],
      probeTitle: '额外输入抽查（1,920 个输入）',
      probeSub: '给先期 40 题每题额外加跑 48 个基础输入。',
      probeNoteHtml: '原本全部通过的 173 次修改在 8,264 次额外测试里全部通过。在其余修改里新查出 5 次退化（3 题、14 条输入）。加上这批输入后，先期三组严格恢复为 12 / 14 / 33（原 14 / 15 / 33）。',
      silentTableTitle: '先期 40 题里新测全过却弄坏旧测的全部 11 例',
      silentTableSub: '占 210 次新测全过修改中的 11 次。',
      fAll11: '全部 (11)',
      fDev3: '开发集 (3)',
      fHold8: '留出集 (8)',
      silentCols: ['分组', '模型', '任务', '轮次', '新测', '退化 / 旧测', '退化编号', '随机 @3', '最近', '改动行', '多样性'],
      hitLbl: '命中',
      missLbl: '漏检',

      p2SensTitle: '新题分组复核（10 项对比）',
      p2SensSub: '去掉字典题或初始已过题，以及改用全部通过标准后的结果。',
      p2SensCols: ['分组', 'n（题数）', '标准', '对照前 → 后', '改好 / 变差 / 持平', '差值 (pp)', '95% 区间'],

      sensTableTitle: '先期 40 题 k = 3 不同子集下的检出',
      sensTableSub: '点击任意一行查看下方四种方法排序。',
      sensCols: ['子集', 'n', '随机 @3', '最近 @3', '改动行 @3', '多样性 @3', '多样性 − 随机 (95% CI)'],
      sevTitle: '每次回归同时弄坏几条旧测试（先期，n = 167）',
      sevSub: "每次回归弄坏的旧测试数中位数为 9 条。167 次回归中有 78 次弄坏了至少 10 条。",
      sevBuckets: { b1: '失 1 条', b23: '失 2 至 3 条', b49: '失 4 至 9 条', b10: '失 10+ 条' },
      sensNames: {
        all: '全部回归',
        no_dotted_tasks: '去掉 6 道字典点号题（34 题）',
        strict: '可运行且无超时',
        without_caps: '排除 9 组超时',
        bias_check: '仅可运行代码',
        partial_loss: '部分旧测退化',
        complete_loss: '全部旧测退化',
        single_loss: '只坏 1 条旧测',
        multiple_loss: '坏 2 条及以上',
        new_green: '新测试全过'
      },

      modelsChartTitle: '6 个本地模型的分项结果',
      modelsChartSub: '6 个本地 4-bit 量化模型的表现拆分。',
      modelColsP1: ['模型', '可测回归', '无效 / 截断', '回归 (%)', '新测全过', '新测过', '全部通过', '随机 @3', '最近 @3', '改动行 @3', '多样性 @3'],
      modelColsP2: ['模型', '可测 / 240', '无效 / 截断', '旧测总数', '弄坏条数', '回归 (%)', '新测全过', '新测过', '全部通过'],

      turnsChartTitle: '第 1 至第 4 轮的回归趋势',
      turnsChartSub: '切换查看先期 40 题与后续 60 题四轮链的逐轮变化。',
      turnColsP1: ['轮次', '可测 / 240', '无效 / 截断', '旧测总数', '弄坏', '回归 (%)', '新测全过', '新测过', '全部通过', '随机 @3', '最近 @3', '改动行 @3', '多样性 @3'],
      turnColsP2: ['轮次', '可测 / 360', '无效 / 截断', '旧测总数', '弄坏', '回归 (%)', '新测全过', '新测过', '全部通过'],

      lblFilter: '筛选',
      lblSort: '排序',
      tfAll: '全部 40 题',
      tfDev: '开发集 (16)',
      tfHold: '留出集 (24)',
      tfSilent: '含新测全过退化',
      tfZero: '零回归 (3)',
      tsReg: '按回归数降序',
      tsName: '按任务名',
      taskMatrixLegend: "六列依次是 Qwen3-4B、Qwen3-8B、Mistral-7B、Phi-4-mini、Qwen3.5-9B、Qwen3-14B。数字表示四轮中的回归次数。深色描边表示出现过新测试全过的回归。点题名可看明细。",
      taskDetailHint: (tk, st, reg, sil) => `${tk}（${st}）共 24 次修改，其中 ${reg} 次回归，${sil} 次新测全过`,
      taskDetailSub: '按模型列出四轮（E=旧测数，L=弄坏数，S=新测全过，×=不可运行，D/I=多样性或改动行在 k=3 命中）。',

      secMethodTitle: "实验说明",
      methodLeftHtml: `<p>构造题用了六个模型。另选两个模型，测试了 30 个仓库里的 261 次 Python 函数修改。</p>`,
      methodRightHtml: `<p>每次都分开检查两件事，要求改的地方有没有改对，该保留的地方有没有变。</p>`,
      footerLeft: "Retain · Python 代码修改实验",
      footerHtmlLbl: "可打印简报",
      footerMdLbl: 'Markdown'
    }
  };

  const urlParams = new URLSearchParams(window.location.search);
  let savedLang;
  try { savedLang = localStorage.getItem('retain_lang'); } catch (_) {}
  const initialLang = (urlParams.get('lang') || savedLang || 'en') === 'zh' ? 'zh' : 'en';

  const state = {
    lang: initialLang,
    specimen: 'formatter',
    insertMode: 'original',
    caseStrat: 'diverse',
    alignDenom: '288',
    fbCohort: 'A',
    fbField: 'restored',
    stratum: 'all',
    subset: 'regressed',
    budget: '3',
    explorerTab: 'controls',
    silentFilter: 'all',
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
      if (typeof tr[key] === 'string') el.textContent = tr[key];
    });

    const briefHtml = state.lang === 'zh' ? 'brief-zh.html' : 'brief-en.html';
    const briefMd = state.lang === 'zh' ? 'brief-zh.md' : 'brief-en.md';
    document.getElementById('briefLink').href = briefHtml;
    document.getElementById('footerBriefHtml').href = briefHtml;
    document.getElementById('footerBriefMd').href = briefMd;
    document.querySelectorAll('.lang-btn').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.lang === state.lang);
      btn.setAttribute('aria-pressed', String(btn.dataset.lang === state.lang));
    });

    document.getElementById('strategyLegend').innerHTML = STRAT_ORDER.map(k => `
      <span class="legend-item">
        <span class="${k === 'random' ? 'swatch-dashed' : 'swatch-line'}" style="${k === 'random' ? '' : 'background:' + STRAT_COLORS[k]}"></span>
        <span>${tr.mShort[k]}</span>
      </span>
    `).join('');

    document.getElementById('sevLegend').innerHTML = ['impact', 'diverse', 'random'].map(k => `
      <span class="legend-item"><span class="swatch" style="background:${STRAT_COLORS[k]};opacity:${k === 'random' ? '0.65' : '0.92'}"></span>${tr.mShort[k]}</span>
    `).join('');

    document.getElementById('methodLeft').innerHTML = tr.methodLeftHtml;
    document.getElementById('methodRight').innerHTML = tr.methodRightHtml;
  }

  function renderHeroWorkbench() {
    const tr = t();
    const ic = D.phase2.illustrativeCase;
    const isClar = state.insertMode === 'clarified';

    if (state.lang === 'zh') {
      document.getElementById('insertPromptBox').innerHTML =
        `“如果 <code>opts</code> 中包含 <code>pos</code>，则在原文本第 <code>pos</code> 个字符之前插入标记。传入的 <code>pos</code> 均为小于文本长度的正整数。”` +
        (isClar ? ` <span class="prompt-added">“位置从 1 开始计数，第一个字符的位置为 1。”</span>` : '');
    } else {
      document.getElementById('insertPromptBox').innerHTML =
        `“${ic.first_instruction}”` +
        (isClar ? ` <span class="prompt-added">“${ic.clarification}”</span>` : '');
    }

    const slots = isClar
      ? [
          { out: '"*ab"', cls: 'is-intended', sub: state.lang === 'zh' ? '1 起始' : '1-based' },
          { out: '"*ab"', cls: 'is-intended', sub: state.lang === 'zh' ? '1 起始' : '1-based' },
          { out: '"*ab"', cls: 'is-intended', sub: state.lang === 'zh' ? '1 起始' : '1-based' },
          { out: '"*ab"', cls: 'is-intended', sub: state.lang === 'zh' ? '1 起始' : '1-based' },
          { out: '"a*b"', cls: 'is-fail',     sub: state.lang === 'zh' ? '仍 0 起始' : '0-based' },
          { out: '"a*b"', cls: 'is-fail',     sub: state.lang === 'zh' ? '仍 0 起始' : '0-based' }
        ]
      : Array.from({ length: 6 }, () => ({
          out: '"a*b"', cls: 'is-alt', sub: state.lang === 'zh' ? '0 起始' : '0-based'
        }));

    const headline = isClar
      ? (state.lang === 'zh' ? '4 个模型改成了从 1 开始计数' : '4 of 6 models switch to 1-based and pass')
      : (state.lang === 'zh' ? '6 个模型都从 0 开始计数' : 'All six models counted from zero');
    const note = isClar
      ? (state.lang === 'zh'
        ? '四个模型把星号插在了开头，另外两个仍插在第二个位置。'
        : 'Four models put the star first. Two still put it second.')
      : (state.lang === 'zh'
        ? '六个模型都保住了旧功能，也都把星号插在了第二个位置。'
        : 'All six models kept the old tests passing and put the star second.');

    document.getElementById('insertOutcomeBox').innerHTML = `
      <div class="field-label">${state.lang === 'zh' ? '6 个本地模型的输出（t2-insert-mark）' : 'Output across 6 local models (t2-insert-mark)'}</div>
      <div class="model-dots">
        ${slots.map(s => `<div class="mdot ${s.cls}">${s.out}<span class="mdot-sub">${s.sub}</span></div>`).join('')}
      </div>
      <h3 class="outcome-headline">${headline}</h3>
      <p class="outcome-note">${note}</p>
    `;

    document.getElementById('insertTakeaway').textContent = state.lang === 'zh'
      ? '在 48 道题的 288 组对照里，写明约定后，按指定规则通过的从 80 份增到 159 份。两种规则都接受时，通过的从 167 份增到 171 份。'
      : 'Across 48 non-dictionary tasks like this (288 pairs), one sentence lifts intended-only passes from 80 to 159, while passing either complete rule moves only from 167 to 171.';

    const ww = D.wordWrapT1.find(x => x.model === '8b');
    const allIds = [];
    for (let i = 1; i <= 13; i++) allIds.push('0.' + String(i).padStart(2, '0'));
    const picks = state.caseStrat === 'random' ? [] : ww.picks3[state.caseStrat];
    const isHit = state.caseStrat === 'random' ? null : ww.hit3[state.caseStrat] === 1;

    document.getElementById('stripHeading').textContent = tr.stripHeadFmt(stratName(state.caseStrat));
    const stEl = document.getElementById('stripStatus');
    stEl.className = 'strip-status ' + (state.caseStrat === 'random' ? 'txt-muted' : (isHit ? 'txt-spruce' : 'txt-rust'));
    stEl.textContent = state.caseStrat === 'random' ? tr.stripProb : (isHit ? tr.stripHit : tr.stripMiss);

    document.getElementById('wordWrapStrip').innerHTML = allIds.map(id => {
      const lost = ww.lost.includes(id);
      const picked = picks.includes(id);
      const cls = ['test-cell', lost ? 'is-lost' : '', picked ? 'is-picked' : '', picked && state.caseStrat === 'impact' ? 'is-impact' : '', picked && state.caseStrat === 'recent' ? 'is-recent' : ''].filter(Boolean).join(' ');
      const stateTxt = lost ? (state.lang === 'zh' ? '退化' : 'lost') : (picked ? (state.lang === 'zh' ? '抽中' : 'pick') : (state.lang === 'zh' ? '通过' : 'pass'));
      return `<div class="${cls}"><span class="tid">${id}</span><span class="tstate">${stateTxt}</span></div>`;
    }).join('');
    document.getElementById('stripExplanation').textContent = tr.stripDesc[state.caseStrat];
  }

  function renderAlignmentSection() {
    const tr = t();
    const conv = D.phase2.conventions;
    const alt = D.phase2.alternatives;
    const s234Int = D.phase2.secondarySensitivity.find(x => x.label === 'B seed matches neither, intended');
    const s234Eit = D.phase2.secondarySensitivity.find(x => x.label === 'B seed matches neither, either');

    const noteEl = document.getElementById('alignDenomNote');
    const strip = document.getElementById('alignStatStrip');
    const chartEl = document.getElementById('alignMainChart');
    const tHead = document.getElementById('alignTableHead');
    const tBody = document.getElementById('alignTableBody');
    const summaryNote = document.getElementById('alignmentNote');
    summaryNote.hidden = state.alignDenom === '288';

    if (state.alignDenom === '288') {
      const oc = alt.all.counts.original;
      const cc = alt.all.counts.clarified;
      noteEl.textContent = state.lang === 'zh' ? '48 道非字典题 × 6 模型 = 288 对' : '48 non-dictionary tasks × 6 models = 288 pairs';
      document.getElementById('alignChartTitle').textContent = state.lang === 'zh' ? '写明约定前后的 288 组结果' : 'Outcome breakdown across 288 pairs';
      document.getElementById('alignChartSub').textContent = state.lang === 'zh' ? '原来遵循另一种约定的 87 份回答里，有 61 份改用了指定约定' : '61 of 87 replies that started on the alternate rule switched to the intended rule once told';
      document.getElementById('alignRightTitle').textContent = state.lang === 'zh' ? '不同约定下的通过次数' : 'Breakdown across four non-dictionary families (72 pairs each)';
      document.getElementById('alignRightSub').textContent = state.lang === 'zh' ? '每类各有 72 组修改，表中列出补充说明前后的通过次数。' : 'Each row compares passes before and after clarification.';

      strip.innerHTML = `
        <div class="stat-item">
          <div class="stat-lbl">${state.lang === 'zh' ? '指定规则' : 'Intended rule only'}</div>
          <div class="stat-val txt-spruce">${oc.intended} → ${cc.intended}</div>
          <div class="stat-sub">+27.4 pp [+19.4, +35.8]</div>
        </div>
        <div class="stat-item">
          <div class="stat-lbl">${state.lang === 'zh' ? '任一完整规则' : 'Either complete rule'}</div>
          <div class="stat-val">${oc.either} → ${cc.either}</div>
          <div class="stat-sub">+1.4 pp [−4.5, +7.6]</div>
        </div>
        <div class="stat-item">
          <div class="stat-lbl">${state.lang === 'zh' ? '仅符合备选规则' : 'Alternate rule only'}</div>
          <div class="stat-val">${oc.alternative} → ${cc.alternative}</div>
          <div class="stat-sub">${state.lang === 'zh' ? '原 87 例中 61 例转向指定规则' : '61 of 87 switched to intended'}</div>
        </div>
      `;

      const W = 500, H = 176, pad = { top: 26, right: 16, bottom: 26, left: 66 };
      const cw = W - pad.left - pad.right;
      const cats = [
        { k: 'intended',    col: '#175c55', lbl: state.lang === 'zh' ? '指定规则' : 'Intended' },
        { k: 'alternative', col: '#c97a2b', lbl: state.lang === 'zh' ? '仅备选' : 'Alt only' },
        { k: 'neither',     col: '#a6acb5', lbl: state.lang === 'zh' ? '均未通过' : 'Neither' },
        { k: 'prior_loss',  col: '#b34a26', lbl: state.lang === 'zh' ? '旧测试失败' : 'Old lost' }
      ];
      let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="288 pairs outcome distribution">`;
      cats.forEach((c, i) => {
        const lx = pad.left + i * 102;
        svg += `<rect x="${lx}" y="4" width="9" height="9" fill="${c.col}"/>`;
        svg += `<text x="${lx + 13}" y="12.5" font-size="10.2" fill="#484e58">${c.lbl}</text>`;
      });
      [[state.lang === 'zh' ? '原始' : 'Original', oc, pad.top + 8], [state.lang === 'zh' ? '补说明' : 'Clarified', cc, pad.top + 74]].forEach(([lbl, data, y]) => {
        svg += `<text x="${pad.left - 8}" y="${y + 19}" text-anchor="end" font-size="11.2" font-weight="600" fill="#1a1b1f">${lbl}</text>`;
        let xCur = pad.left;
        cats.forEach(c => {
          const val = data[c.k];
          const bw = cw * (val / 288);
          svg += `<rect x="${xCur.toFixed(1)}" y="${y}" width="${bw.toFixed(1)}" height="28" fill="${c.col}"/>`;
          if (bw >= 22) {
            svg += `<text x="${(xCur + bw / 2).toFixed(1)}" y="${y + 18}" text-anchor="middle" font-size="10.5" font-weight="600" font-family="var(--mono)" fill="#ffffff">${val}</text>`;
          }
          xCur += bw;
        });
        const eitherW = cw * (data.either / 288);
        svg += `<line x1="${pad.left}" y1="${y + 34}" x2="${(pad.left + eitherW).toFixed(1)}" y2="${y + 34}" stroke="#1a1b1f" stroke-width="1.1"/>`;
        svg += `<text x="${(pad.left + eitherW / 2).toFixed(1)}" y="${y + 47}" text-anchor="middle" font-size="10" font-family="var(--mono)" fill="#1a1b1f">${state.lang === 'zh' ? '任一完整规则' : 'Either rule'}  ${data.either}/288 (${(100 * data.either / 288).toFixed(1)}%)</text>`;
      });
      svg += `</svg>`;
      chartEl.innerHTML = svg;

      const cols = state.lang === 'zh'
        ? ['题型 (72 对)', '指定', '仅备选', '任一完整', '任一差值 [95% CI]']
        : ['Family (72)', 'Intended', 'Alt only', 'Either', 'Either Δ [95% CI]'];
      tHead.innerHTML = `<tr>${cols.map((c, i) => `<th class="${i >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
      tBody.innerHTML = ['index', 'boundary', 'missing', 'tie'].map(fk => {
        const f = alt.by_family[fk];
        const pe = f.paired.either;
        const zero = pe.ci95_pp[0] <= 0 && pe.ci95_pp[1] >= 0;
        return `
          <tr>
            <td>${tr.famNames[fk]}</td>
            <td class="num">${f.counts.original.intended} → ${f.counts.clarified.intended}</td>
            <td class="num">${f.counts.original.alternative} → ${f.counts.clarified.alternative}</td>
            <td class="num">${f.counts.original.either} → ${f.counts.clarified.either}</td>
            <td class="num ${zero ? 'txt-muted' : 'txt-spruce'}">${pe.delta_pp >= 0 ? '+' : ''}${pe.delta_pp.toFixed(1)} [${pe.ci95_pp[0].toFixed(1)}, ${pe.ci95_pp[1].toFixed(1)}]</td>
          </tr>
        `;
      }).join('');
      summaryNote.textContent = '';

    } else if (state.alignDenom === '360') {
      const o = conv.all.original, c = conv.all.clarified;
      noteEl.textContent = state.lang === 'zh' ? '全部 60 道新题 × 6 模型 = 360 对' : 'All 60 new tasks × 6 models = 360 pairs';
      document.getElementById('alignChartTitle').textContent = state.lang === 'zh' ? '五种约定下的通过次数（每类 72 组）' : 'All-tests pass across 5 families (72 pairs each)';
      document.getElementById('alignChartSub').textContent = state.lang === 'zh' ? '浅色为原始提示，深色为补一句说明后' : 'Light bars show the original request. Dark bars show the clarified request.';
      document.getElementById('alignRightTitle').textContent = state.lang === 'zh' ? '五类约定明细' : 'Five-family breakdown';
      document.getElementById('alignRightSub').textContent = state.lang === 'zh' ? '六个模型的通过次数都有增加' : 'All six models gained full passes';

      strip.innerHTML = `
        <div class="stat-item">
          <div class="stat-lbl">${state.lang === 'zh' ? '指定规则全部通过' : 'Intended full-suite pass'}</div>
          <div class="stat-val txt-spruce">${o.clean} → ${c.clean}</div>
          <div class="stat-sub">+28.9 pp [+21.9, +35.8]</div>
        </div>
        <div class="stat-item">
          <div class="stat-lbl">${state.lang === 'zh' ? '弄坏旧测试' : 'Old test broken'}</div>
          <div class="stat-val">${o.regressed} → ${c.regressed}</div>
          <div class="stat-sub">−3.1 pp [−8.6, +2.2]</div>
        </div>
        <div class="stat-item">
          <div class="stat-lbl">${state.lang === 'zh' ? '新测全过却弄坏旧测' : 'New green, old broken'}</div>
          <div class="stat-val txt-rust">${o.silent} → ${c.silent}</div>
          <div class="stat-sub">+3.1 pp [+0.8, +5.6] (20/27 ${state.lang === 'zh' ? '边界题' : 'boundary'})</div>
        </div>
      `;

      const fams = ['mapping', 'index', 'boundary', 'missing', 'tie'];
      const W = 500, H = 198, pad = { top: 20, right: 14, bottom: 44, left: 38 };
      const cw = W - pad.left - pad.right, ch = H - pad.top - pad.bottom;
      const slotW = cw / fams.length;
      let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="360 pairs 5-family bar chart">`;
      [0, 20, 40, 60].forEach(v => {
        const yy = pad.top + ch * (1 - v / 64);
        svg += `<line x1="${pad.left}" y1="${yy}" x2="${W - pad.right}" y2="${yy}" stroke="#eae6dd"/>`;
        svg += `<text x="${pad.left - 6}" y="${yy + 3.5}" text-anchor="end" font-size="10" fill="#717782" font-family="var(--mono)">${v}</text>`;
      });
      fams.forEach((fk, i) => {
        const f = conv.by_family[fk];
        const x0 = pad.left + i * slotW + 14;
        const bw = (slotW - 32) / 2;
        const h1 = ch * (f.original.clean / 64), h2 = ch * (f.clarified.clean / 64);
        svg += `<rect x="${x0.toFixed(1)}" y="${(pad.top + ch - h1).toFixed(1)}" width="${bw.toFixed(1)}" height="${h1.toFixed(1)}" fill="#b8c0c8"/>`;
        svg += `<rect x="${(x0 + bw + 4).toFixed(1)}" y="${(pad.top + ch - h2).toFixed(1)}" width="${bw.toFixed(1)}" height="${h2.toFixed(1)}" fill="#175c55"/>`;
        svg += `<text x="${(x0 + bw / 2).toFixed(1)}" y="${(pad.top + ch - h1 - 4).toFixed(1)}" text-anchor="middle" font-size="10" font-family="var(--mono)" fill="#484e58">${f.original.clean}</text>`;
        svg += `<text x="${(x0 + bw + 4 + bw / 2).toFixed(1)}" y="${(pad.top + ch - h2 - 4).toFixed(1)}" text-anchor="middle" font-size="10" font-weight="600" font-family="var(--mono)" fill="#175c55">${f.clarified.clean}</text>`;
        const shortLbl = state.lang === 'zh'
          ? { mapping: '字典', index: '下标', boundary: '边界', missing: '缺失', tie: '平局' }[fk]
          : { mapping: 'Dict', index: 'Index', boundary: 'Bound', missing: 'Miss', tie: 'Tie' }[fk];
        svg += `<text x="${(pad.left + i * slotW + slotW / 2).toFixed(1)}" y="${pad.top + ch + 18}" text-anchor="middle" font-size="11" fill="#1a1b1f">${shortLbl}</text>`;
        svg += `<text x="${(pad.left + i * slotW + slotW / 2).toFixed(1)}" y="${pad.top + ch + 32}" text-anchor="middle" font-size="9.5" font-family="var(--mono)" fill="#717782">/72</text>`;
      });
      svg += `</svg>`;
      chartEl.innerHTML = svg;

      const cols = state.lang === 'zh'
        ? ['题型 (72)', '全通过', '旧测试失败', '隐蔽退化', '全通过 Δ [95% CI]']
        : ['Family (72)', 'All pass', 'Old lost', 'New green', 'All-pass Δ [95% CI]'];
      tHead.innerHTML = `<tr>${cols.map((c, i) => `<th class="${i >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
      tBody.innerHTML = fams.map(fk => {
        const f = conv.by_family[fk];
        const pc = f.paired.clean;
        const zero = pc.ci95_pp[0] <= 0 && pc.ci95_pp[1] >= 0;
        return `
          <tr>
            <td>${tr.famNames[fk]}</td>
            <td class="num">${f.original.clean} → ${f.clarified.clean}</td>
            <td class="num">${f.original.regressed} → ${f.clarified.regressed}</td>
            <td class="num">${f.original.silent} → ${f.clarified.silent}</td>
            <td class="num ${zero ? 'txt-muted' : 'txt-spruce'}">+${pc.delta_pp.toFixed(1)} [${pc.ci95_pp[0].toFixed(1)}, ${pc.ci95_pp[1].toFixed(1)}]</td>
          </tr>
        `;
      }).join('');
      summaryNote.textContent = tr.alignment360;

    } else {
      noteEl.textContent = state.lang === 'zh' ? '39 题 × 6 模型 = 234 对（去掉 9 道初始已过题）' : '39 tasks × 6 models = 234 pairs (excl. 9 seed-passing tasks)';
      document.getElementById('alignChartTitle').textContent = state.lang === 'zh' ? '两种评分方式下的 234 组结果' : 'Two ways to score 234 pairs';
      document.getElementById('alignChartSub').textContent = state.lang === 'zh' ? '去掉 9 道初始代码已符合某种规则的题后，任一完整规则持平（双向各变 21 例）' : 'Without the 9 seed-passing tasks, either-rule ties at 128 vs. 128 (21 changes each way)';
      document.getElementById('alignRightTitle').textContent = state.lang === 'zh' ? '三组样本范围对照' : 'Comparison across all three scopes';
      document.getElementById('alignRightSub').textContent = state.lang === 'zh' ? '分清样本范围与评分标准' : 'Comparing scopes and scoring rules side by side';

      strip.innerHTML = `
        <div class="stat-item">
          <div class="stat-lbl">${state.lang === 'zh' ? '指定规则（234 对）' : 'Intended only (234)'}</div>
          <div class="stat-val txt-spruce">${s234Int.original} → ${s234Int.clarified}</div>
          <div class="stat-sub">+23.1 pp [+14.1, +32.5]</div>
        </div>
        <div class="stat-item">
          <div class="stat-lbl">${state.lang === 'zh' ? '任一完整规则（234 对）' : 'Either complete (234)'}</div>
          <div class="stat-val">${s234Eit.original} → ${s234Eit.clarified}</div>
          <div class="stat-sub">0.0 pp [−6.4, +6.8] (21 / 21)</div>
        </div>
        <div class="stat-item">
          <div class="stat-lbl">${state.lang === 'zh' ? '去掉的初始已过题' : 'Omitted seed-passing'}</div>
          <div class="stat-val">9 ${state.lang === 'zh' ? '题' : 'tasks'}</div>
          <div class="stat-sub">${state.lang === 'zh' ? '3 指定 + 6 备选（8 道平局题）' : '3 intended, 6 alt (8 tie-break)'}</div>
        </div>
      `;

      const W = 500, H = 180, pad = { top: 22, right: 20, bottom: 42, left: 40 };
      const cw = W - pad.left - pad.right, ch = H - pad.top - pad.bottom;
      const groups = [
        { lbl: state.lang === 'zh' ? '指定规则 (234)' : 'Intended only (234)', a: s234Int.original, b: s234Int.clarified, c2: '#175c55' },
        { lbl: state.lang === 'zh' ? '任一完整 (234)' : 'Either rule (234)', a: s234Eit.original, b: s234Eit.clarified, c2: '#2f558c' }
      ];
      let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="234 pairs comparison">`;
      [0, 50, 100, 150].forEach(v => {
        const yy = pad.top + ch * (1 - v / 150);
        svg += `<line x1="${pad.left}" y1="${yy}" x2="${W - pad.right}" y2="${yy}" stroke="#eae6dd"/>`;
        svg += `<text x="${pad.left - 6}" y="${yy + 3.5}" text-anchor="end" font-size="10" fill="#717782" font-family="var(--mono)">${v}</text>`;
      });
      groups.forEach((g, i) => {
        const gx = pad.left + i * (cw / 2) + 40;
        const bw = 50;
        const h1 = ch * (g.a / 150), h2 = ch * (g.b / 150);
        svg += `<rect x="${gx}" y="${(pad.top + ch - h1).toFixed(1)}" width="${bw}" height="${h1.toFixed(1)}" fill="#b8c0c8"/>`;
        svg += `<rect x="${gx + bw + 12}" y="${(pad.top + ch - h2).toFixed(1)}" width="${bw}" height="${h2.toFixed(1)}" fill="${g.c2}"/>`;
        svg += `<text x="${gx + bw / 2}" y="${(pad.top + ch - h1 - 5).toFixed(1)}" text-anchor="middle" font-size="11" font-family="var(--mono)" fill="#484e58">${g.a}</text>`;
        svg += `<text x="${gx + bw + 12 + bw / 2}" y="${(pad.top + ch - h2 - 5).toFixed(1)}" text-anchor="middle" font-size="11" font-weight="600" font-family="var(--mono)" fill="${g.c2}">${g.b}</text>`;
        svg += `<text x="${gx + bw + 6}" y="${pad.top + ch + 18}" text-anchor="middle" font-size="11" font-weight="600" fill="#1a1b1f">${g.lbl}</text>`;
        svg += `<text x="${gx + bw / 2}" y="${pad.top + ch + 32}" text-anchor="middle" font-size="9.5" fill="#717782">${state.lang === 'zh' ? '原始' : 'Orig'}</text>`;
        svg += `<text x="${gx + bw + 12 + bw / 2}" y="${pad.top + ch + 32}" text-anchor="middle" font-size="9.5" fill="#717782">${state.lang === 'zh' ? '补说明' : 'Clar'}</text>`;
      });
      svg += `</svg>`;
      chartEl.innerHTML = svg;

      const cols = state.lang === 'zh'
        ? ['样本范围与标准', '原始 → 补说明', 'Δ (pp)', '95% 区间']
        : ['Scope & rule', 'Orig → Clar', 'Δ (pp)', '95% CI'];
      tHead.innerHTML = `<tr>${cols.map((c, i) => `<th class="${i >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
      const sumRows = [
        [state.lang === 'zh' ? '360 对（全 60 题 · 指定）' : '360 pairs (all 60 · intended)', '103 → 207', '+28.9', '[+21.9, +35.8]', false],
        [state.lang === 'zh' ? '288 对（48 非字典 · 指定）' : '288 pairs (48 non-dict · intended)', '80 → 159', '+27.4', '[+19.4, +35.8]', false],
        [state.lang === 'zh' ? '288 对（48 非字典 · 任一）' : '288 pairs (48 non-dict · either)', '167 → 171', '+1.4', '[−4.5, +7.6]', true],
        [state.lang === 'zh' ? '234 对（39 题 · 指定）' : '234 pairs (39 tasks · intended)', '68 → 122', '+23.1', '[+14.1, +32.5]', false],
        [state.lang === 'zh' ? '234 对（39 题 · 任一）' : '234 pairs (39 tasks · either)', '128 → 128', '0.0', '[−6.4, +6.8]', true]
      ];
      tBody.innerHTML = sumRows.map(([l, rc, dl, ci, z]) => `
        <tr>
          <td>${l}</td>
          <td class="num">${rc}</td>
          <td class="num">${dl}</td>
          <td class="num ${z ? 'txt-muted' : 'txt-spruce'}">${ci}</td>
        </tr>
      `).join('');
      summaryNote.textContent = tr.alignment234;
    }
  }

  function renderFeedbackSection() {
    const tr = t();
    const isA = state.fbCohort === 'A';
    const obj = isA ? D.phase2.feedback : D.phase2.transfer;
    const order = isA ? ARM_ORDER_A : ARM_ORDER_C;
    const n = obj.n;
    const field = state.fbField;

    const fieldLbl = field === 'restored' ? tr.epRestored : field === 'clean' ? tr.epClean : tr.epTarget;
    document.getElementById('fbArmTitle').textContent = isA
      ? (state.lang === 'zh' ? `${fieldLbl}（先期 126 例）` : `First set · ${fieldLbl}`)
      : (state.lang === 'zh' ? `${fieldLbl}（新题 55 例）` : `New tasks · ${fieldLbl}`);
    document.getElementById('fbArmSub').textContent = isA
      ? (state.lang === 'zh' ? '青色表示加上实际结果，红棕色表示只给输入和预期' : 'Green includes the actual result. Rust shows input and expected output.')
      : (state.lang === 'zh' ? '新题还试了一种提示，直接写明约定。' : 'The new set also includes a prompt that states the convention.');

    const maxVal = Math.max(...order.map(k => obj.arm[k][field]), 1);
    const axisMax = isA ? Math.max(40, Math.ceil(maxVal / 10) * 10) : Math.max(25, Math.ceil(maxVal / 5) * 5);
    const W = 560, rowH = 26;
    const pad = { top: 8, right: 86, bottom: 26, left: 174 };
    const H = pad.top + pad.bottom + order.length * rowH;
    const cw = W - pad.left - pad.right;

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Repair feedback variants bar chart">`;
    [0, Math.round(axisMax / 2), axisMax].forEach(v => {
      const xx = pad.left + cw * (v / axisMax);
      svg += `<line x1="${xx.toFixed(1)}" y1="${pad.top}" x2="${xx.toFixed(1)}" y2="${H - pad.bottom}" stroke="#eae6dd"/>`;
      svg += `<text x="${xx.toFixed(1)}" y="${H - 8}" text-anchor="middle" font-size="10" fill="#717782" font-family="var(--mono)">${v}/${n}</text>`;
    });

    order.forEach((k, i) => {
      const val = obj.arm[k][field];
      const pct = (100 * val / n).toFixed(1);
      const cy = pad.top + i * rowH + rowH / 2;
      const bw = Math.max(2, cw * (val / axisMax));
      const isPrimary = k === 'concrete' || k === 'input_expected';
      const hasO = k === 'concrete' || k === 'observed' || k === 'input_observed' || k === 'observed_expected';
      const barCol = k === 'concrete' ? '#175c55'
        : k === 'input_expected' ? '#b34a26'
        : k === 'clarification' ? '#2f558c'
        : hasO ? '#3c7a73'
        : '#9aa0a9';

      if (isPrimary) {
        svg += `<rect x="0" y="${pad.top + i * rowH + 1}" width="${W}" height="${rowH - 2}" fill="#f4f1ea"/>`;
      }
      svg += `<text x="${pad.left - 8}" y="${cy + 3.5}" text-anchor="end" font-size="11" font-weight="${isPrimary ? '600' : '400'}" fill="#1a1b1f">${tr.armNames[k]}</text>`;
      svg += `<rect x="${pad.left}" y="${cy - 7}" width="${bw.toFixed(1)}" height="14" fill="${barCol}"/>`;
      svg += `<text x="${(pad.left + bw + 7).toFixed(1)}" y="${cy + 3.5}" font-size="10.8" font-family="var(--mono)" font-weight="${isPrimary ? '600' : '400'}" fill="#1a1b1f">${val} (${pct}%)</text>`;
    });
    svg += `</svg>`;
    document.getElementById('fbArmChart').innerHTML = svg;

    const fac = obj.factorial;
    const fItems = [
      { k: 'input',    lbl: state.lang === 'zh' ? '补上输入' : 'Adding input' },
      { k: 'expected', lbl: state.lang === 'zh' ? '补上预期结果' : 'Adding expected' },
      { k: 'observed', lbl: state.lang === 'zh' ? '补上实际结果' : 'Adding actual output' }
    ];
    document.getElementById('fbFactorialStrip').innerHTML = fItems.map(it => {
      const f = fac[it.k];
      const pos = f.ci95_pp[0] > 0;
      return `
        <div class="stat-item">
          <div class="stat-lbl">${it.lbl}</div>
          <div class="stat-val ${pos ? 'txt-spruce' : ''}">${f.delta_pp >= 0 ? '+' : ''}${f.delta_pp.toFixed(1)} pp</div>
          <div class="stat-sub">[${f.ci95_pp[0].toFixed(1)}, ${f.ci95_pp[1].toFixed(1)}]</div>
        </div>
      `;
    }).join('');

    const fa = D.phase2.feedback, fc = D.phase2.transfer;
    const sNo4 = D.phase2.secondarySensitivity.find(x => x.label === 'A excluding every edit from those tasks');
    const sCNoM = D.phase2.secondarySensitivity.find(x => x.label === 'C no mapping');
    const plotRows = [
      { lbl: state.lang === 'zh' ? '全部失败' : 'All failures', aD: fa.paired.concrete_minus_input_expected.delta_pp, aCi: fa.paired.concrete_minus_input_expected.ci95_pp, cD: fc.paired.concrete_minus_input_expected.delta_pp, cCi: fc.paired.concrete_minus_input_expected.ci95_pp },
      { lbl: state.lang === 'zh' ? '其他异常' : 'Other exceptions', aD: fa.by_failure.other_exception.full_minus_IE.delta_pp, aCi: fa.by_failure.other_exception.full_minus_IE.ci95_pp, cD: fc.by_failure.other_exception.full_minus_IE.delta_pp, cCi: fc.by_failure.other_exception.full_minus_IE.ci95_pp },
      { lbl: state.lang === 'zh' ? '错误返回值' : 'Wrong returns', aD: fa.by_failure.wrong_return.full_minus_IE.delta_pp, aCi: fa.by_failure.wrong_return.full_minus_IE.ci95_pp, cD: fc.by_failure.wrong_return.full_minus_IE.delta_pp, cCi: fc.by_failure.wrong_return.full_minus_IE.ci95_pp },
      { lbl: state.lang === 'zh' ? '去掉字典题' : 'Excl. dict tasks', aD: sNo4.delta_pp, aCi: sNo4.ci95_pp, cD: sCNoM.delta_pp, cCi: sCNoM.ci95_pp }
    ];

    const W2 = 440, rowH2 = 34, pad2 = { top: 24, right: 16, bottom: 32, left: 108 };
    const H2 = pad2.top + pad2.bottom + plotRows.length * rowH2;
    const cw2 = W2 - pad2.left - pad2.right;
    const xs2 = v => pad2.left + cw2 * (v + 25) / 60;

    let s2 = `<svg viewBox="0 0 ${W2} ${H2}" role="img" aria-label="First set vs new tasks comparison">`;
    s2 += `<circle cx="${pad2.left + 5}" cy="10" r="3.6" fill="#175c55"/><text x="${pad2.left + 13}" y="13.5" font-size="10" fill="#175c55">${state.lang === 'zh' ? '先期样本 (126)' : 'First set (126)'}</text>`;
    s2 += `<circle cx="${pad2.left + 120}" cy="10" r="3.6" fill="#b34a26"/><text x="${pad2.left + 128}" y="13.5" font-size="10" fill="#b34a26">${state.lang === 'zh' ? '新题 (55)' : 'New tasks (55)'}</text>`;

    [-20, -10, 0, 10, 20, 30].forEach(tk => {
      const xx = xs2(tk);
      s2 += `<line x1="${xx.toFixed(1)}" y1="${pad2.top}" x2="${xx.toFixed(1)}" y2="${H2 - pad2.bottom}" stroke="${tk === 0 ? '#1a1b1f' : '#eae6dd'}" stroke-width="${tk === 0 ? 1.2 : 1}" ${tk === 0 ? 'stroke-dasharray="3 3"' : ''}/>`;
      s2 += `<text x="${xx.toFixed(1)}" y="${H2 - 14}" text-anchor="middle" font-size="9.5" fill="#717782" font-family="var(--mono)">${tk > 0 ? '+' + tk : tk}</text>`;
    });
    s2 += `<text x="${(pad2.left + cw2 / 2).toFixed(1)}" y="${H2 - 2}" text-anchor="middle" font-size="9.5" fill="#717782">${state.lang === 'zh' ? '严格恢复差值（百分点 pp）' : 'Strict restoration difference (pp)'}</text>`;

    plotRows.forEach((r, i) => {
      const y0 = pad2.top + i * rowH2;
      const yA = y0 + 11, yC = y0 + 23;
      s2 += `<text x="${pad2.left - 8}" y="${y0 + 20}" text-anchor="end" font-size="10.2" fill="#1a1b1f">${r.lbl}</text>`;
      const aSpan = r.aCi[0] <= 0 && r.aCi[1] >= 0;
      s2 += `<line x1="${xs2(Math.max(-25, r.aCi[0])).toFixed(1)}" y1="${yA}" x2="${xs2(Math.min(35, r.aCi[1])).toFixed(1)}" y2="${yA}" stroke="#175c55" stroke-width="2"/>`;
      s2 += `<circle cx="${xs2(r.aD).toFixed(1)}" cy="${yA}" r="3.6" fill="${aSpan ? '#fbfaf7' : '#175c55'}" stroke="#175c55" stroke-width="1.8"/>`;
      const cSpan = r.cCi[0] <= 0 && r.cCi[1] >= 0;
      s2 += `<line x1="${xs2(Math.max(-25, r.cCi[0])).toFixed(1)}" y1="${yC}" x2="${xs2(Math.min(35, r.cCi[1])).toFixed(1)}" y2="${yC}" stroke="#b34a26" stroke-width="2"/>`;
      s2 += `<circle cx="${xs2(r.cD).toFixed(1)}" cy="${yC}" r="3.6" fill="${cSpan ? '#fbfaf7' : '#b34a26'}" stroke="#b34a26" stroke-width="1.8"/>`;
    });
    s2 += `</svg>`;
    document.getElementById('fbCompareChart').innerHTML = s2;

    document.getElementById('fbStrataHead').innerHTML = `<tr>${tr.fbStrataCols.map((c, i) => `<th class="${i >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
    const strataTableRows = [
      [state.lang === 'zh' ? '严格恢复' : 'All (strict)', `14 → 33 / 126 (+15.1)`, `11 → 12 / 55 (+1.8)`],
      [state.lang === 'zh' ? '全部通过' : 'All (full suite)', `9 → 14 / 126 (+4.0)`, `5 → 6 / 55 (+1.8)`],
      [state.lang === 'zh' ? '字典取值报错' : 'Dict AttributeError', `1 → 15 / 16 (+87.5)`, `2 → 5 / 6 (+50.0)`],
      [state.lang === 'zh' ? '其他异常' : 'Other exceptions', `9 → 12 / 37 (+8.1)`, `4 → 3 / 22 (−4.5)`],
      [state.lang === 'zh' ? '错误返回值' : 'Wrong returns', `4 → 6 / 73 (+2.7)`, `5 → 4 / 27 (−3.7)`],
      [state.lang === 'zh' ? '去掉字典题' : 'Excl. dict tasks', `12 → 17 / 100 (+5.0)`, `7 → 7 / 43 (0.0)`]
    ];
    document.getElementById('fbStrataBody').innerHTML = strataTableRows.map(([l, a, c]) => `
      <tr><td>${l}</td><td class="num">${a}</td><td class="num">${c}</td></tr>
    `).join('');
    document.getElementById('fbCompareNote').textContent = tr.fbCompareNote;
  }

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

    const W = 580, H = 290, pad = { top: 18, right: 24, bottom: 52, left: 46 };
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
    svg += `<rect x="${selX - 24}" y="${pad.top - 2}" width="48" height="${ch + 4}" fill="#f1eee7"/>`;

    for (let y = yMin; y <= 100; y += yStep) {
      const yy = yScale(y);
      svg += `<line x1="${pad.left}" y1="${yy}" x2="${W - pad.right}" y2="${yy}" stroke="${y === yMin ? '#c9c2b5' : '#eae6dd'}" stroke-width="1"/>`;
      svg += `<text x="${pad.left - 8}" y="${yy + 3.5}" text-anchor="end" font-size="10.5" fill="#717782" font-family="var(--mono)">${y}%</text>`;
    }

    budgets.forEach(b => {
      const xx = xPositions[b];
      const costPct = (100 * sObj.cost[b] / sObj.total.prior).toFixed(1) + '%';
      const isSel = b === state.budget;
      svg += `<line x1="${xx}" y1="${pad.top}" x2="${xx}" y2="${pad.top + ch}" stroke="${isSel ? '#1a1b1f' : '#eae6dd'}" stroke-width="${isSel ? 1 : 0.8}" stroke-dasharray="${isSel ? 'none' : '3 3'}"/>`;
      svg += `<text x="${xx}" y="${pad.top + ch + 19}" text-anchor="middle" font-size="11.5" font-weight="${isSel ? '700' : '500'}" fill="#1a1b1f" font-family="var(--mono)">k = ${b}</text>`;
      svg += `<text x="${xx}" y="${pad.top + ch + 35}" text-anchor="middle" font-size="10" fill="#717782" font-family="var(--mono)">${costPct}</text>`;
    });

    ['recent', 'random', 'diverse', 'impact'].forEach(m => {
      const pts = budgets.map(b => `${xPositions[b].toFixed(1)},${yScale(n ? 100 * curve.budgets[b][m] / n : 0).toFixed(1)}`).join(' ');
      svg += `<polyline fill="none" stroke="${STRAT_COLORS[m]}" stroke-width="${m === 'random' ? 2 : 2.5}" ${m === 'random' ? 'stroke-dasharray="5 4"' : ''} stroke-linejoin="round" stroke-linecap="round" points="${pts}"/>`;
    });

    ['recent', 'random', 'diverse', 'impact'].forEach(m => {
      budgets.forEach(b => {
        const cy = yScale(n ? 100 * curve.budgets[b][m] / n : 0);
        svg += `<circle cx="${xPositions[b]}" cy="${cy}" r="${b === state.budget ? 4.6 : 3.4}" fill="${m === 'random' ? '#fbfaf7' : STRAT_COLORS[m]}" stroke="${STRAT_COLORS[m]}" stroke-width="1.8"/>`;
      });
    });

    budgets.forEach(b => {
      svg += `<rect class="curve-hit" data-budget="${b}" x="${xPositions[b] - 34}" y="${pad.top}" width="68" height="${ch + 38}" fill="transparent" style="cursor:pointer;"/>`;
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
          const vTxt = m === 'random' ? val.toFixed(1) : String(val);
          const diff = m === 'random' ? '' : ` (${pct - rndPct >= 0 ? '+' : ''}${(pct - rndPct).toFixed(1)} pp)`;
          return `<div class="tooltip-row"><span>${tr.mShort[m]}</span><span class="mono">${vTxt}/${n} (${pct.toFixed(1)}%)${diff}</span></div>`;
        }).join('');
        const costPct = (100 * sObj.cost[b] / sObj.total.prior).toFixed(1);
        showTip(e, `<div class="tooltip-title">k = ${b} · ${strLbl} (${costPct}%)</div>${lines}`);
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
        <div>
          <div class="mbar-head">
            <span class="mbar-name"><span class="swatch" style="background:${STRAT_COLORS[m]}"></span>${stratName(m)}</span>
            <span class="mbar-stat">${m === 'random' ? val.toFixed(1) : val} / ${n} (${pct.toFixed(1)}%)</span>
          </div>
          <div class="mbar-track"><div class="mbar-fill" style="width:${pct.toFixed(1)}%;background:${STRAT_COLORS[m]};opacity:${m === 'random' ? '0.62' : '0.9'};"></div></div>
        </div>
      `;
    }).join('');

    const runs = sObj.cost[state.budget];
    const prior = sObj.total.prior;
    document.getElementById('costSummary').textContent =
      tr.costBoxFmt(state.budget, runs, prior, (100 * runs / prior).toFixed(1), (100 - 100 * runs / prior).toFixed(1));

    renderStrataPanels();
  }

  function renderStrataPanels() {
    const tr = t();
    const groups = ['random', 'recent', 'impact'];
    const strataKeys = ['all', 'development', 'holdout', 'phase2'];

    const W = 520, hdrH = 21, rowH = 22, blockGap = 8;
    const pad = { top: 8, right: 136, bottom: 44, left: 86 };
    const cw = W - pad.left - pad.right;
    const totalH = pad.top + pad.bottom + groups.length * (hdrH + strataKeys.length * rowH + blockGap) - blockGap;
    const minX = -20, maxX = 28;
    const xScale = v => pad.left + cw * ((v - minX) / (maxX - minX));

    let svg = `<svg viewBox="0 0 ${W} ${totalH}" role="img" aria-label="Paired detection differences at k=3">`;
    [-20, -10, 0, 10, 20].forEach(tk => {
      const xx = xScale(tk);
      svg += `<line x1="${xx.toFixed(1)}" y1="${pad.top}" x2="${xx.toFixed(1)}" y2="${totalH - pad.bottom}" stroke="${tk === 0 ? '#1a1b1f' : '#eae6dd'}" stroke-width="${tk === 0 ? 1.2 : 1}" ${tk === 0 ? 'stroke-dasharray="3 3"' : ''}/>`;
      svg += `<text x="${xx.toFixed(1)}" y="${totalH - pad.bottom + 15}" text-anchor="middle" font-size="9.5" fill="#717782" font-family="var(--mono)">${tk > 0 ? '+' + tk : tk}</text>`;
    });
    svg += `<text x="${(pad.left + cw / 2).toFixed(1)}" y="${totalH - 10}" text-anchor="middle" font-size="10" fill="#717782">${state.lang === 'zh' ? '检出率差值（百分点，正值表示覆盖多样性更高）' : 'Difference in detection rate (pp, positive favors diversity)'}</text>`;

    let curY = pad.top;
    const flatRows = [];
    groups.forEach((base, gi) => {
      if (gi > 0) svg += `<line x1="0" y1="${curY - 4}" x2="${W}" y2="${curY - 4}" stroke="#eae6dd"/>`;
      svg += `<text x="2" y="${curY + 13}" font-size="10.8" font-weight="600" fill="#1a1b1f">${tr.contrastLabels[base]}</text>`;
      curY += hdrH;

      strataKeys.forEach(st => {
        const r = D.summary[st].paired.find(x => x.baseline === base);
        flatRows.push({ base, st, ...r });
        const cy = curY + rowH / 2;
        const [lo, hi] = r.ci95_pp;
        const pt = r.delta_pp;
        const zero = lo <= 0 && hi >= 0;
        const col = zero ? '#7c828c' : (lo > 0 ? '#175c55' : '#b34a26');
        const isMain = st === 'all' || st === 'phase2';

        svg += `<text x="${pad.left - 8}" y="${cy + 3.5}" text-anchor="end" font-size="10" font-weight="${isMain ? '600' : '400'}" fill="#484e58">${tr.stratumShort[st]}</text>`;
        svg += `<line x1="${xScale(lo).toFixed(1)}" y1="${cy}" x2="${xScale(hi).toFixed(1)}" y2="${cy}" stroke="${col}" stroke-width="2"/>`;
        svg += `<circle cx="${xScale(pt).toFixed(1)}" cy="${cy}" r="3.6" fill="${zero ? '#fbfaf7' : col}" stroke="${col}" stroke-width="1.7"/>`;
        const sign = pt >= 0 ? '+' : '';
        svg += `<text x="${W - pad.right + 8}" y="${cy + 3.5}" font-size="10" font-family="var(--mono)" fill="${col}" font-weight="${isMain ? '600' : '400'}">${sign}${pt.toFixed(1)} [${lo.toFixed(1)}, ${hi.toFixed(1)}]</text>`;
        svg += `<rect class="forest-hit" data-base="${base}" data-st="${st}" x="0" y="${curY}" width="${W}" height="${rowH}" fill="transparent" style="cursor:pointer;"/>`;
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
          <div class="tooltip-row"><span>Δ</span><span class="mono">${r.delta_pp >= 0 ? '+' : ''}${r.delta_pp.toFixed(1)} pp</span></div>
          <div class="tooltip-row"><span>95% CI</span><span class="mono">[${r.ci95_pp[0].toFixed(1)}, ${r.ci95_pp[1].toFixed(1)}] pp</span></div>
          <div class="tooltip-row"><span>${state.lang === 'zh' ? '任务数' : 'Tasks'}</span><span class="mono">${r.affected_clusters} / ${r.clusters}</span></div>
          <div class="tooltip-row"><span>${state.lang === 'zh' ? '区间' : 'Range'}</span><span>${status}</span></div>
        `);
      });
      el.addEventListener('mousemove', moveTip);
      el.addEventListener('mouseleave', hideTip);
    });

    function makeRankCol(stKey, title, meta) {
      const det = D.summary[stKey].detection.regressed;
      const b3 = det.budgets['3'];
      const n = det.n;
      const ranked = [...STRAT_ORDER].sort((a, b) => b3[b] - b3[a]);
      const pRand = D.summary[stKey].paired.find(x => x.baseline === 'random');
      return `
        <div class="rank-col">
          <h4>${title}</h4>
          <div class="rank-meta">${meta}</div>
          ${ranked.map((m, idx) => `
            <div class="rank-row">
              <span>${idx + 1}. ${tr.mShort[m]}</span>
              <span class="mono">${m === 'random' ? b3[m].toFixed(1) : b3[m]}/${n} (${(100 * b3[m] / n).toFixed(1)}%)</span>
            </div>
          `).join('')}
          <div class="rank-ci">${state.lang === 'zh' ? '多样性 − 随机' : 'Diversity − Random'}  ${pRand.delta_pp >= 0 ? '+' : ''}${pRand.delta_pp.toFixed(1)} [${pRand.ci95_pp[0].toFixed(1)}, ${pRand.ci95_pp[1].toFixed(1)}]</div>
        </div>
      `;
    }

    document.getElementById('stratumRanks').innerHTML =
      makeRankCol('holdout', state.lang === 'zh' ? '先期留出集（24 题）' : 'First-set holdout (24 tasks)', state.lang === 'zh' ? '540 可测 · 93 回归 · 8 新测全过' : '540 with prior · 93 regressed · 8 new green') +
      makeRankCol('phase2', state.lang === 'zh' ? '后续 60 题链' : 'Second 60-task chain', state.lang === 'zh' ? '1,359 可测 · 267 回归 · 29 新测全过' : '1,359 with prior · 267 regressed · 29 new green');

    const divOnly = D.disagreements.diverseOnly;
    const impOnly = D.disagreements.impactOnly;
    document.getElementById('disagreeBox').innerHTML = `
      <div class="disagree-title">${tr.disagreeTitle}</div>
      <p class="disagree-line"><span class="txt-slate">${tr.disagreeDivLbl(divOnly.length)}</span> <span class="mono">${divOnly.map(c => `${c.model}·${c.task} T${c.turn}`).join(', ')}</span></p>
      <p class="disagree-line"><span class="txt-spruce">${tr.disagreeImpLbl(impOnly.length)}</span> <span class="mono">${impOnly.map(c => `${c.model}·${c.task} T${c.turn}`).join(', ')}</span></p>
      <p class="note-prose" style="margin-top:8px;">${tr.disagreeNote}</p>
    `;
  }

  function renderControlsTab() {
    const tr = t();
    const cl = D.clarified;
    document.getElementById('p1DiagStrip').innerHTML = `
      <div class="stat-item">
        <div class="stat-lbl">${state.lang === 'zh' ? '27 例加字典说明' : '27 exposed (+dict note)'}</div>
        <div class="stat-val txt-spruce">1 → 15 vs. 18</div>
        <div class="stat-sub">${state.lang === 'zh' ? '差距从 17 缩到 3' : 'gap 17 → 3'}</div>
      </div>
      <div class="stat-item">
        <div class="stat-lbl">${state.lang === 'zh' ? '其余 99 例' : 'Other 99 failures'}</div>
        <div class="stat-val">13 / 11 / 15</div>
        <div class="stat-sub">+2.0 pp [−5.4, +9.7]</div>
      </div>
      <div class="stat-item">
        <div class="stat-lbl">${state.lang === 'zh' ? '修改前先澄清 (36)' : 'Pre-edit clarify (36)'}</div>
        <div class="stat-val txt-spruce">${cl.totals.original.regressed} → ${cl.totals.clarified.regressed}</div>
        <div class="stat-sub">${state.lang === 'zh' ? '减少 11 次回归' : '11 fewer regressions'}</div>
      </div>
    `;
    document.getElementById('clarHead').innerHTML = `<tr>${tr.clarCols.map((c, idx) => `<th class="${idx >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
    document.getElementById('clarBody').innerHTML = cl.byTask.map(r => `
      <tr>
        <td class="mono">${r.task}</td>
        <td class="num">T${r.turn}</td>
        <td class="num">${r.origReg} → ${r.clarReg}</td>
        <td class="num">${r.origLost} → ${r.clarLost}</td>
        <td class="num">${r.origNewOk} → ${r.clarNewOk}</td>
        <td class="num">${r.origClean} → ${r.clarClean}</td>
      </tr>
    `).join('');

    const pr = D.probes;
    document.getElementById('probeStrip').innerHTML = `
      <div class="stat-item">
        <div class="stat-lbl">${state.lang === 'zh' ? '原全过修改 (173)' : 'Clean edits (173)'}</div>
        <div class="stat-val txt-spruce">173 / 173</div>
        <div class="stat-sub">${state.lang === 'zh' ? '8,264 次输入全过' : '0 losses in 8,264 checks'}</div>
      </div>
      <div class="stat-item">
        <div class="stat-lbl">${state.lang === 'zh' ? '新查出退化' : 'Extra losses found'}</div>
        <div class="stat-val txt-rust">+${pr.previously_undetected.regressed}</div>
        <div class="stat-sub">${state.lang === 'zh' ? '3 题 · 14 条输入' : '3 tasks · 14 inputs'}</div>
      </div>
      <div class="stat-item">
        <div class="stat-lbl">${state.lang === 'zh' ? '加严后严格恢复' : 'Augmented strict'}</div>
        <div class="stat-val">12 / 14 / 33</div>
        <div class="stat-sub">${state.lang === 'zh' ? '原 14 / 15 / 33' : 'was 14 / 15 / 33'}</div>
      </div>
    `;

    const W = 480, H = 124, pad = { top: 20, right: 62, bottom: 10, left: 108 };
    const cw = W - pad.left - pad.right;
    const pRows = [
      { lbl: state.lang === 'zh' ? '笼统提醒' : 'Generic',    orig: pr.generic.strict_original,    aug: pr.generic.strict_augmented,    col: '#7c828c' },
      { lbl: state.lang === 'zh' ? '仅加输入' : 'Input only', orig: pr.input_only.strict_original, aug: pr.input_only.strict_augmented, col: '#b86b1b' },
      { lbl: state.lang === 'zh' ? '完整反馈' : 'Full',       orig: pr.concrete.strict_original,   aug: pr.concrete.strict_augmented,   col: '#175c55' }
    ];
    let pSvg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Original vs augmented repair counts">`;
    pSvg += `<text x="${pad.left}" y="12" font-size="10" fill="#717782">${state.lang === 'zh' ? '浅色为原测试，深色为增加测试输入后' : 'Light bars show the original checks. Dark bars include added inputs.'}</text>`;
    pRows.forEach((r, i) => {
      const y = pad.top + i * 30;
      const wO = cw * (r.orig / 40), wA = cw * (r.aug / 40);
      pSvg += `<text x="${pad.left - 8}" y="${y + 16}" text-anchor="end" font-size="10.8" fill="#1a1b1f">${r.lbl}</text>`;
      pSvg += `<rect x="${pad.left}" y="${y + 3}" width="${wO.toFixed(1)}" height="9" fill="${r.col}" opacity="0.32"/>`;
      pSvg += `<rect x="${pad.left}" y="${y + 14}" width="${wA.toFixed(1)}" height="9" fill="${r.col}"/>`;
      pSvg += `<text x="${(pad.left + Math.max(wO, wA) + 8).toFixed(1)}" y="${y + 16}" font-size="10.5" font-family="var(--mono)" fill="#1a1b1f">${r.orig} → ${r.aug}</text>`;
    });
    pSvg += `</svg>`;
    document.getElementById('probeRepairChart').innerHTML = pSvg;
    document.getElementById('probeNoteBox').textContent = tr.probeNoteHtml;

    document.getElementById('silentHead').innerHTML = `<tr>${tr.silentCols.map((c, i) => `<th class="${i >= 3 && i <= 7 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
    const filtered = D.silentCases.filter(c => state.silentFilter === 'all' || c.stratum === state.silentFilter);
    document.getElementById('silentBody').innerHTML = filtered.map(c => {
      const isCase = c.model === '8b' && c.task === 'word-wrap' && c.turn === 1;
      const stTxt = c.stratum === 'development' ? (state.lang === 'zh' ? '开发' : 'Dev') : (state.lang === 'zh' ? '留出' : 'Hold');
      const lostPreview = c.lost.length <= 4 ? c.lost.join(', ') : `${c.lost.slice(0, 3).join(', ')} … (+${c.lost.length - 3})`;
      const hm = v => `<span class="${v ? 'txt-spruce' : 'txt-muted'}">${v ? tr.hitLbl : tr.missLbl}</span>`;
      return `
        <tr class="${isCase ? 'selected-row' : ''}">
          <td>${stTxt}</td>
          <td class="mono">${MODEL_META[c.model].short}</td>
          <td class="mono">${c.task}</td>
          <td class="num">T${c.turn}</td>
          <td class="num">${c.newCount}/${c.newCount}</td>
          <td class="num">${c.lost.length} / ${c.eligible}</td>
          <td class="mono" style="font-size:11.5px;" title="${c.lost.join(', ')}">${lostPreview}</td>
          <td class="num">${(100 * c.hit3.random).toFixed(1)}%</td>
          <td>${hm(c.hit3.recent)}</td>
          <td>${hm(c.hit3.impact)}</td>
          <td>${hm(c.hit3.diverse)}</td>
        </tr>
      `;
    }).join('');
  }

  function renderP2SensTab() {
    const tr = t();
    const list = D.phase2.secondarySensitivity;
    const zhLabels = {
      'A excluding only the attribute failures': '先期修复 · 去掉 16 个字典属性报错',
      'A excluding every edit from those tasks': '先期修复 · 去掉相关 4 题全部样本',
      'A entire active suite': '先期修复 · 全部通过标准',
      'A entire active suite excluding those tasks': '先期修复 · 全部通过（去相关 4 题）',
      'B no mapping': '后续 60 题 · 48 道非字典题（指定规则）',
      'B seed matches neither, intended': '后续 60 题 · 去掉 9 道初始已过题（指定）',
      'B seed matches neither, either': '后续 60 题 · 去掉 9 道初始已过题（任一完整）',
      'C no mapping': '新题 · 去掉 12 道字典题',
      'C entire active suite': '新题 · 全部通过标准',
      'C entire active suite no mapping': '新题 · 全部通过（去 12 道字典题）'
    };
    const enLabels = {
      'A excluding only the attribute failures': 'First repairs without 16 dictionary errors',
      'A excluding every edit from those tasks': 'First repairs without the four dictionary tasks',
      'A entire active suite': 'First repairs on the full suite',
      'A entire active suite excluding those tasks': 'Full suite without the four dictionary tasks',
      'B no mapping': 'Intended rule on 48 non-dictionary tasks',
      'B seed matches neither, intended': 'Intended rule on the remaining 39 tasks',
      'B seed matches neither, either': 'Either rule on the remaining 39 tasks',
      'C no mapping': 'New repairs without 12 dictionary tasks',
      'C entire active suite': 'New repairs on the full suite',
      'C entire active suite no mapping': 'Full suite without 12 dictionary tasks'
    };
    const fieldZh = { restored: '严格恢复', clean: '全部通过', intended: '指定规则', either: '任一完整' };
    const fieldEn = { restored: 'Strict restored', clean: 'Full suite', intended: 'Intended', either: 'Either rule' };
    document.getElementById('p2SensHead').innerHTML = `<tr>${tr.p2SensCols.map((c, idx) => `<th class="${idx >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
    document.getElementById('p2SensBody').innerHTML = list.map(r => {
      const zero = r.ci95_pp[0] <= 0 && r.ci95_pp[1] >= 0;
      const rightVal = r[r.right];
      const leftVal = r[r.left];
      const lbl = state.lang === 'zh' ? (zhLabels[r.label] || r.label) : (enLabels[r.label] || r.label);
      const fTxt = state.lang === 'zh' ? (fieldZh[r.field] || r.field) : (fieldEn[r.field] || r.field);
      return `
        <tr>
          <td>${lbl}</td>
          <td class="num">${r.n} (${r.tasks})</td>
          <td class="num">${fTxt}</td>
          <td class="num">${rightVal} → ${leftVal}</td>
          <td class="num">${r.higher} / ${r.lower} / ${r.ties}</td>
          <td class="num">${r.delta_pp >= 0 ? '+' : ''}${r.delta_pp.toFixed(1)}</td>
          <td class="num ${zero ? 'txt-muted' : 'txt-spruce'}">[${r.ci95_pp[0].toFixed(1)}, ${r.ci95_pp[1].toFixed(1)}]</td>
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
    document.getElementById('sensHead').innerHTML = `<tr>${tr.sensCols.map((c, idx) => `<th class="${idx >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
    document.getElementById('sensBody').innerHTML = slices.map(sl => {
      const ciTxt = sl.vs
        ? `${sl.vs.delta_pp >= 0 ? '+' : ''}${sl.vs.delta_pp.toFixed(1)} [${sl.vs.ci95_pp[0].toFixed(1)}, ${sl.vs.ci95_pp[1].toFixed(1)}]`
        : `${((100 * (sl.at3.diverse - sl.at3.random)) / sl.n >= 0 ? '+' : '') + ((100 * (sl.at3.diverse - sl.at3.random)) / sl.n).toFixed(1)} pp`;
      return `
        <tr class="clickable ${sl.id === state.selectedSens ? 'selected-row' : ''}" data-slice="${sl.id}">
          <td>${tr.sensNames[sl.id]}</td>
          <td class="num">${sl.n}</td>
          <td class="num">${sl.at3.random.toFixed(1)}</td>
          <td class="num">${sl.at3.recent}</td>
          <td class="num txt-spruce">${sl.at3.impact}</td>
          <td class="num txt-slate">${sl.at3.diverse}</td>
          <td class="num txt-muted">${ciTxt}</td>
        </tr>
      `;
    }).join('');
    document.querySelectorAll('#sensBody tr').forEach(row => {
      row.addEventListener('click', () => { state.selectedSens = row.dataset.slice; renderSensitivityTab(); });
    });

    const cur = slices.find(x => x.id === state.selectedSens) || slices[0];
    document.getElementById('sensDetailTitle').textContent = `${tr.sensNames[cur.id]} (n = ${cur.n})`;
    document.getElementById('sensDetailSub').textContent = cur.vs
      ? `${state.lang === 'zh' ? '多样性 − 随机' : 'Diversity − Random'} = ${cur.vs.delta_pp >= 0 ? '+' : ''}${cur.vs.delta_pp.toFixed(1)} pp, 95% CI [${cur.vs.ci95_pp[0].toFixed(1)}, ${cur.vs.ci95_pp[1].toFixed(1)}]`
      : (state.lang === 'zh' ? '按 k = 3 检出率排序。' : 'Ranked by k = 3 detection rate.');

    const sorted = [...STRAT_ORDER].sort((a, b) => cur.at3[b] - cur.at3[a]);
    document.getElementById('sensMiniBars').innerHTML = sorted.map(m => {
      const val = cur.at3[m], pct = 100 * val / cur.n;
      return `
        <div>
          <div class="mbar-head">
            <span class="mbar-name"><span class="swatch" style="background:${STRAT_COLORS[m]}"></span>${tr.mShort[m]}</span>
            <span class="mbar-stat">${m === 'random' ? val.toFixed(1) : val} / ${cur.n} (${pct.toFixed(1)}%)</span>
          </div>
          <div class="mbar-track"><div class="mbar-fill" style="width:${pct.toFixed(1)}%;background:${STRAT_COLORS[m]};opacity:${m === 'random' ? '0.62' : '0.9'};"></div></div>
        </div>
      `;
    }).join('');

    const buckets = D.severity.buckets;
    const W = 440, H = 190, pad = { top: 16, right: 12, bottom: 42, left: 36 };
    const cw = W - pad.left - pad.right, ch = H - pad.top - pad.bottom;
    const slotW = cw / buckets.length;
    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Loss severity distribution">`;
    [0, 50, 100].forEach(p => {
      const yy = pad.top + ch * (1 - p / 100);
      svg += `<line x1="${pad.left}" y1="${yy}" x2="${W - pad.right}" y2="${yy}" stroke="#eae6dd"/>`;
      svg += `<text x="${pad.left - 6}" y="${yy + 3.5}" text-anchor="end" font-size="10" fill="#717782" font-family="var(--mono)">${p}%</text>`;
    });
    buckets.forEach((b, i) => {
      const x0 = pad.left + i * slotW + 12, bw = (slotW - 28) / 3;
      [{ k: 'impact', pct: 100 * b.impact3 / b.n }, { k: 'diverse', pct: 100 * b.diverse3 / b.n }, { k: 'random', pct: 100 * b.random3 / b.n }].forEach((bar, j) => {
        const bh = ch * (bar.pct / 100), bx = x0 + j * (bw + 2), by = pad.top + ch - bh;
        svg += `<rect x="${bx.toFixed(1)}" y="${by.toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" fill="${STRAT_COLORS[bar.k]}" opacity="${bar.k === 'random' ? '0.62' : '0.9'}"/>`;
      });
      const cx = pad.left + i * slotW + slotW / 2;
      svg += `<text x="${cx}" y="${pad.top + ch + 16}" text-anchor="middle" font-size="10.2" fill="#1a1b1f">${tr.sevBuckets[b.id]}</text>`;
      svg += `<text x="${cx}" y="${pad.top + ch + 30}" text-anchor="middle" font-size="9.5" fill="#717782" font-family="var(--mono)">n=${b.n}</text>`;
      svg += `<rect class="sev-hit" data-id="${b.id}" x="${pad.left + i * slotW}" y="${pad.top}" width="${slotW}" height="${ch + 32}" fill="transparent" style="cursor:pointer;"/>`;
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
          <div class="tooltip-row"><span>${tr.mShort.random}</span><span class="mono">${b.random3.toFixed(1)}/${b.n} (${(100 * b.random3 / b.n).toFixed(1)}%)</span></div>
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

    const W = 820, rowH = 40, pad = { top: 24, right: 116, bottom: 26, left: 102 };
    const H = pad.top + pad.bottom + MODEL_ORDER.length * rowH;
    const leftW = 210, gap = 132, rightX = pad.left + leftW + gap, rightW = W - rightX - pad.right;

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Per-model outcomes">`;
    svg += `<text x="${pad.left}" y="14" font-size="11.2" font-weight="600" fill="#484e58">${state.lang === 'zh' ? '回归率（回归数 / 可测修改）' : 'Regression rate (regressed / with prior)'}</text>`;
    svg += `<text x="${rightX}" y="14" font-size="11.2" font-weight="600" fill="#484e58">${isP2 ? (state.lang === 'zh' ? '全部通过率（全通过 / 240 修改）' : 'Full-suite pass rate (clean / 240 edits)') : (state.lang === 'zh' ? 'k = 3 检出率（青=改动行 · 蓝=多样性 · 空心=随机）' : 'k = 3 detection (Spruce=Changed · Blue=Diversity · Hollow=Random)')}</text>`;

    [0, 25, 50].forEach(p => {
      const xx = pad.left + leftW * (p / 50);
      svg += `<line x1="${xx.toFixed(1)}" y1="${pad.top}" x2="${xx.toFixed(1)}" y2="${H - pad.bottom}" stroke="#eae6dd"/>`;
      svg += `<text x="${xx.toFixed(1)}" y="${H - 8}" text-anchor="middle" font-size="10" fill="#717782" font-family="var(--mono)">${p}%</text>`;
    });
    const rTicks = isP2 ? [0, 15, 30] : [50, 75, 100];
    rTicks.forEach(p => {
      const xx = rightX + rightW * (isP2 ? (p / 35) : ((p - 50) / 50));
      svg += `<line x1="${xx.toFixed(1)}" y1="${pad.top}" x2="${xx.toFixed(1)}" y2="${H - pad.bottom}" stroke="#eae6dd"/>`;
      svg += `<text x="${xx.toFixed(1)}" y="${H - 8}" text-anchor="middle" font-size="10" fill="#717782" font-family="var(--mono)">${p}%</text>`;
    });

    MODEL_ORDER.forEach((m, i) => {
      const sm = sumModels[m];
      const regRate = sm.eligible ? (100 * sm.regressed / sm.eligible) : 0;
      const cy = pad.top + i * rowH + rowH / 2;
      svg += `<text x="${pad.left - 10}" y="${cy + 4}" text-anchor="end" font-size="11.2" font-weight="600" fill="#1a1b1f">${MODEL_META[m].short}</text>`;
      const bw = Math.min(leftW, leftW * (regRate / 50));
      svg += `<rect x="${pad.left}" y="${cy - 7}" width="${bw.toFixed(1)}" height="14" fill="#b34a26"/>`;
      svg += `<text x="${(pad.left + bw + 6).toFixed(1)}" y="${cy + 4}" font-size="10.5" font-family="var(--mono)" fill="#1a1b1f">${regRate.toFixed(1)}% (${sm.regressed}/${sm.eligible})</text>`;

      if (isP2) {
        const cleanRate = 100 * sm.clean / sm.edits;
        const cw2 = Math.min(rightW, rightW * (cleanRate / 35));
        svg += `<rect x="${rightX}" y="${cy - 7}" width="${cw2.toFixed(1)}" height="14" fill="#175c55"/>`;
        svg += `<text x="${(rightX + cw2 + 6).toFixed(1)}" y="${cy + 4}" font-size="10.5" font-family="var(--mono)" fill="#1a1b1f">${cleanRate.toFixed(1)}% (${sm.clean}/240)</text>`;
      } else if (sm.regressed > 0) {
        const dm = detModels[m].budgets['3'];
        const mapR = p => rightX + rightW * Math.max(0, Math.min(1, (p - 50) / 50));
        const rX = mapR(100 * dm.random / sm.regressed), dX = mapR(100 * dm.diverse / sm.regressed), iX = mapR(100 * dm.impact / sm.regressed);
        svg += `<line x1="${Math.min(rX, dX, iX)}" y1="${cy}" x2="${Math.max(rX, dX, iX)}" y2="${cy}" stroke="#d4cfc4" stroke-width="2.5"/>`;
        svg += `<circle cx="${rX}" cy="${cy}" r="4.2" fill="#fbfaf7" stroke="${STRAT_COLORS.random}" stroke-width="2"/>`;
        svg += `<circle cx="${dX}" cy="${cy}" r="4.6" fill="${STRAT_COLORS.diverse}"/>`;
        svg += `<circle cx="${iX}" cy="${cy}" r="4.2" fill="${STRAT_COLORS.impact}"/>`;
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
            <td>${MODEL_META[m].full}</td>
            <td class="num">${sm.eligible} / ${sm.edits}</td>
            <td class="num">${sm.invalid} / ${sm.truncated}</td>
            <td class="num">${sm.prior.toLocaleString()}</td>
            <td class="num">${sm.lost.toLocaleString()}</td>
            <td class="num">${sm.regressed} (${fmtPct(sm.regressed, sm.eligible)})</td>
            <td class="num">${sm.silent}</td>
            <td class="num">${sm.new_ok}</td>
            <td class="num">${sm.clean}</td>
          </tr>
        `;
      }).join('');
    } else {
      document.getElementById('modelsHead').innerHTML = `<tr>${tr.modelColsP1.map((c, idx) => `<th class="${idx >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
      document.getElementById('modelsBody').innerHTML = MODEL_ORDER.map(m => {
        const sm = sumModels[m], dm = detModels[m].budgets['3'];
        return `
          <tr>
            <td>${MODEL_META[m].full}</td>
            <td class="num">${sm.eligible} / ${sm.edits}</td>
            <td class="num">${sm.invalid} / ${sm.truncated}</td>
            <td class="num">${sm.regressed} (${fmtPct(sm.regressed, sm.eligible)})</td>
            <td class="num">${sm.silent}</td>
            <td class="num">${sm.new_ok}</td>
            <td class="num">${sm.clean}</td>
            <td class="num">${dm.random.toFixed(1)}</td>
            <td class="num">${dm.recent}</td>
            <td class="num txt-spruce">${dm.impact}</td>
            <td class="num txt-slate">${dm.diverse}</td>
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

    const W = 680, H = 204, pad = { top: 24, right: 20, bottom: 36, left: 42 };
    const cw = W - pad.left - pad.right, ch = H - pad.top - pad.bottom;

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Regression rate across turns 1 to 4">`;
    [0, 10, 20, 30].forEach(p => {
      const yy = pad.top + ch * (1 - p / 35);
      svg += `<line x1="${pad.left}" y1="${yy}" x2="${W - pad.right}" y2="${yy}" stroke="#eae6dd"/>`;
      svg += `<text x="${pad.left - 8}" y="${yy + 3.5}" text-anchor="end" font-size="10" fill="#717782" font-family="var(--mono)">${p}%</text>`;
    });
    const slotW = cw / 4;
    turns.forEach((tn, i) => {
      const st = sTurns[tn];
      const regRate = 100 * st.regressed / st.eligible;
      const cx = pad.left + slotW * i + slotW / 2;
      const bh = ch * (regRate / 35), y = pad.top + ch - bh;
      svg += `<rect x="${cx - 28}" y="${y}" width="56" height="${bh}" fill="${isP2 ? '#175c55' : '#2f558c'}"/>`;
      svg += `<text x="${cx}" y="${y - 6}" text-anchor="middle" font-size="11" font-family="var(--mono)" fill="#1a1b1f">${regRate.toFixed(1)}% (${st.regressed})</text>`;
      svg += `<text x="${cx}" y="${pad.top + ch + 17}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#1a1b1f">${state.lang === 'zh' ? '第 ' + tn + ' 轮' : 'Turn ' + tn}</text>`;
      svg += `<text x="${cx}" y="${pad.top + ch + 31}" text-anchor="middle" font-size="10" fill="#717782" font-family="var(--mono)">${state.lang === 'zh' ? '新测过 ' : 'new ok '}${st.silent} · ${st.prior.toLocaleString()}</text>`;
    });
    svg += `</svg>`;
    document.getElementById('turnsChart').innerHTML = svg;

    if (isP2) {
      document.getElementById('turnsHead').innerHTML = `<tr>${tr.turnColsP2.map((c, idx) => `<th class="${idx >= 1 ? 'num' : ''}">${c}</th>`).join('')}</tr>`;
      document.getElementById('turnsBody').innerHTML = turns.map(tn => {
        const st = sTurns[tn];
        return `
          <tr>
            <td>${state.lang === 'zh' ? '第 ' + tn + ' 轮' : 'Turn ' + tn}</td>
            <td class="num">${st.eligible} / ${st.edits}</td>
            <td class="num">${st.invalid} / ${st.truncated}</td>
            <td class="num">${st.prior.toLocaleString()}</td>
            <td class="num">${st.lost.toLocaleString()}</td>
            <td class="num">${st.regressed} (${fmtPct(st.regressed, st.eligible)})</td>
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
            <td>${state.lang === 'zh' ? '第 ' + tn + ' 轮' : 'Turn ' + tn}</td>
            <td class="num">${st.eligible} / ${st.edits}</td>
            <td class="num">${st.invalid} / ${st.truncated}</td>
            <td class="num">${st.prior.toLocaleString()}</td>
            <td class="num">${st.lost.toLocaleString()}</td>
            <td class="num">${st.regressed} (${fmtPct(st.regressed, st.eligible)})</td>
            <td class="num">${st.silent}</td>
            <td class="num">${st.new_ok}</td>
            <td class="num">${st.clean}</td>
            <td class="num">${dt.random.toFixed(1)}</td>
            <td class="num">${dt.recent}</td>
            <td class="num txt-spruce">${dt.impact}</td>
            <td class="num txt-slate">${dt.diverse}</td>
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
          <span>
            <span class="task-name">${tk.task}</span>
            <span class="task-sub">${stTxt}${tk.dotted ? ` · ${state.lang === 'zh' ? '点号' : 'dict'}` : ''}${tk.silent > 0 ? ` · ${tk.silent}S` : ''}</span>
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
        if (!x.rn && x.e === 0) return `<td class="mono txt-muted">× E=0</td>`;
        if (x.r) {
          const flags = [];
          if (x.s) flags.push('S');
          if (!x.rn) flags.push('×');
          return `<td class="mono" style="background:${x.s ? '#f9efeb' : '#f7f1e6'};font-size:11.5px;">L=${x.l}/${x.e} ${flags.join('')} <span class="txt-muted">${x.d3 ? 'D+' : 'D−'} ${x.i3 ? 'I+' : 'I−'}</span></td>`;
        }
        const cleanLbl = state.lang === 'zh' ? '全过' : 'clean';
        const newLbl = state.lang === 'zh' ? '新测过' : 'new ok';
        const zeroLbl = state.lang === 'zh' ? '无退化' : '0 lost';
        return `<td class="mono" style="font-size:11.5px;color:${x.cl ? '#175c55' : '#717782'};">E=${x.e} ${x.cl ? cleanLbl : (x.ok ? newLbl : zeroLbl)}</td>`;
      }).join('');
      return `<tr><td class="mono">${MODEL_META[m].short}</td>${tds}</tr>`;
    }).join('');

    document.getElementById('taskDetailBox').innerHTML = `
      <div class="fig-row">
        <div class="fig-head">${tr.taskDetailHint(sel.task, stFull, sel.regressed, sel.silent)}</div>
        <span class="mono" style="font-size:12px;color:var(--ink-2);">k = 3 · ${tr.mShort.impact} ${sel.at3.impact} · ${tr.mShort.diverse} ${sel.at3.diverse} · ${tr.mShort.random} ${sel.at3.random.toFixed(1)} · ${tr.mShort.recent} ${sel.at3.recent}</span>
      </div>
      <p class="fig-sub">${tr.taskDetailSub}</p>
      <div class="table-scroll">
        <table class="booktabs compact">
          <thead><tr><th>${state.lang === 'zh' ? '模型' : 'Model'}</th><th>T1</th><th>T2</th><th>T3</th><th>T4</th></tr></thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>
    `;
  }

  function syncSeg(selector, val) {
    document.querySelectorAll(`${selector} .seg-btn`).forEach(btn => {
      btn.classList.toggle('active', btn.dataset.val === val);
      btn.setAttribute('aria-pressed', String(btn.dataset.val === val));
    });
  }

  function renderAll() {
    applyStaticI18n();
    window.retainFindings?.render(state.lang);
    renderHeroWorkbench();
    renderAlignmentSection();
    renderFeedbackSection();
    renderDetectionSection();
    renderControlsTab();
    renderP2SensTab();
    renderSensitivityTab();
    renderModelsTab();
    renderTurnsTab();
    renderTasksTab();
  }

  document.querySelectorAll('.lang-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      state.lang = btn.dataset.lang;
      try {
        const current = new URL(window.location.href);
        current.searchParams.set('lang', state.lang);
        history.replaceState(null, '', current.href);
      } catch (_) {}
      try { localStorage.setItem('retain_lang', state.lang); } catch (e) {}
      renderAll();
    });
  });

  document.querySelectorAll('#specimenTabs .utab').forEach(btn => {
    btn.addEventListener('click', () => {
      state.specimen = btn.dataset.specimen;
      document.querySelectorAll('#specimenTabs .utab').forEach(b => {
        const active = b.dataset.specimen === state.specimen;
        b.classList.toggle('active', active);
        b.setAttribute('aria-selected', active ? 'true' : 'false');
      });
      document.querySelectorAll('.specimen-pane').forEach(p => p.classList.toggle('active', p.id === 'pane-' + state.specimen));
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

  bindSeg('#insertModeCtrl', 'insertMode', renderHeroWorkbench);
  bindSeg('#caseStratCtrl', 'caseStrat', renderHeroWorkbench);
  bindSeg('#alignDenomCtrl', 'alignDenom', renderAlignmentSection);
  bindSeg('#fbCohortCtrl', 'fbCohort', renderFeedbackSection);
  bindSeg('#fbFieldCtrl', 'fbField', renderFeedbackSection);
  bindSeg('#stratumCtrl', 'stratum', renderDetectionSection);
  bindSeg('#subsetCtrl', 'subset', renderDetectionSection);
  bindSeg('#budgetCtrl', 'budget', renderDetectionSection);
  bindSeg('#silentFilterCtrl', 'silentFilter', renderControlsTab);
  bindSeg('#modelStratumCtrl', 'modelStratum', renderModelsTab);
  bindSeg('#turnStratumCtrl', 'turnStratum', renderTurnsTab);
  bindSeg('#taskFilterCtrl', 'taskFilter', renderTasksTab);
  bindSeg('#taskSortCtrl', 'taskSort', renderTasksTab);

  document.querySelectorAll('#explorerTabs .utab').forEach(btn => {
    btn.addEventListener('click', () => {
      state.explorerTab = btn.dataset.tab;
      document.querySelectorAll('#explorerTabs .utab').forEach(b => {
        b.classList.toggle('active', b.dataset.tab === state.explorerTab);
        b.setAttribute('aria-selected', String(b.dataset.tab === state.explorerTab));
      });
      document.querySelectorAll('.tab-pane').forEach(p => p.classList.toggle('active', p.id === 'tab-' + state.explorerTab));
    });
  });

  document.querySelectorAll('[role="tablist"]').forEach(list => {
    const workTabs = Array.from(list.querySelectorAll('.utab'));
    workTabs.forEach((btn, i) => {
      if (btn.dataset.specimen) btn.setAttribute('aria-controls', 'pane-' + btn.dataset.specimen);
      btn.addEventListener('keydown', e => {
        if (!['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(e.key)) return;
        const n = workTabs.length;
        const next = e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : (i + (e.key === 'ArrowRight' ? 1 : -1) + n) % n;
        e.preventDefault();
        workTabs[next].focus();
        workTabs[next].click();
      });
    });
  });
  document.querySelectorAll('.seg-btn[data-val]').forEach(btn => btn.setAttribute('aria-pressed', String(btn.classList.contains('active'))));
  renderAll();
})();
