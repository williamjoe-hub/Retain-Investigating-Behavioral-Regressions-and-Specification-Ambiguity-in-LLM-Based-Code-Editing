/* The displayed values come from study/export_demo.py. The examples show
   saved test verdicts and escaped source. They never execute model output. */
(function () {
  'use strict';
  const D = window.RETAIN_STUDY;
  const R = D.results;
  const P = R.phase7;
  const S = {
    candidate: 'review', input: '0', model: 'all', eligible: 'all', rule: 'guard',
    code: 'shared', layout: 'local_complete', sample: 'historical', policy: '111',
    old: 'valid', retry: 'case'
  };
  let zh = false;
  const L = (cn, en) => zh ? cn : en;
  const byId = id => document.getElementById(id);
  const esc = s => String(s).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
  const pct = (n, total) => (100 * n / total).toFixed(1) + '%';
  const fmt = n => n > 0 ? '+' + n : String(n).replace('-', '−');
  const candidates = ['direct', 'minimal', 'review', 'alternative'];
  const labels = () => ({
    direct: L('直接修改', 'Direct edit'), minimal: L('最小改动', 'Minimal edit'),
    review: L('复查修改范围', 'Check scope'), alternative: L('检查边界情况', 'Check edge cases'),
    acceptance: L('只看新样例', 'New example only'), keep_all: L('再数旧测试失败数', 'Count old failures'),
    guard: 'RetainGuard'
  });
  function switcher(key, name, choices) {
    return `<div class="control-group"><span class="control-label">${name}</span>
      <div class="seg" role="group" aria-label="${esc(name)}">${choices.map(([v, label]) =>
        `<button type="button" class="seg-btn${v === S[key] ? ' active' : ''}" aria-pressed="${v === S[key]}" data-study="${key}" data-option="${v}">${label}</button>`
      ).join('')}</div></div>`;
  }
  function header(title, lead) {
    return `<div class="sec-header"><h2>${title}</h2><p class="sec-prose">${lead}</p></div>`;
  }
  function bar(num, den, tone) {
    return `<span class="rail" aria-hidden="true"><i class="t-${tone}" style="width:${100*num/den}%"></i></span>`;
  }
  function ratio(pair, tone) {
    return `<span class="score">${bar(...pair, tone)}<span>${pair[0]}/${pair[1]}</span></span>`;
  }
  function formatter() {
    const row = D.formatter[Number(S.input)];
    const mark = row.marks[candidates.indexOf(S.candidate)];
    const actual = mark === 'pass' ? row.expected : mark === 'old' ? row.old : null;
    const same = row.expected === row.old;
    const [changed, kept] = P.example[S.candidate];
    const options = (rows, start) => rows.map((r,i) => `<option value="${i+start}"${Number(S.input) === i+start ? ' selected' : ''}>${esc(r.args.map(x => JSON.stringify(x)).join(', '))}</option>`).join('');
    const shown = v => `<code>${esc(v)}</code>`;
    const outcome = mark === 'pass' ? L('通过', 'Pass') : L('未通过', 'Failed');
    byId('pane-formatter').innerHTML = `
      <div class="spec-grid format-grid">
        <div class="spec-left">
          <div class="spec-bar"><span class="field-label">humanfriendly.format_number</span><span class="field-label">Phi-4-mini</span></div>
          <div class="prompt-block">${L('给数字分组时，从右往左每三位加一个逗号。负号不算一位。','Group the digits in threes from the right. Leave the minus sign out of the count.')}</div>
          <label class="input-picker"><span>${L('测试输入', 'Test input')}</span>
            <select data-select="input" aria-label="${L('选择测试输入', 'Choose a test input')}">
              <optgroup label="${L('需要修正的 12 个输入','12 inputs to fix')}">${options(D.formatter.slice(0,12),0)}</optgroup>
              <optgroup label="${L('结果应保持不变的 18 个输入','18 inputs to preserve')}">${options(D.formatter.slice(12),12)}</optgroup>
            </select>
            <span class="probe-type">${same ? L('应保持不变', 'Keep the old result') : L('需要修正', 'Needs a change')}</span>
          </label>
          <dl class="probe-output" aria-live="polite">
            <div><dt>${L('原来', 'Before')}</dt><dd>${shown(row.old)}</dd></div>
            <div><dt>${L('预期', 'Expected')}</dt><dd>${shown(row.expected)}</dd></div>
            <div class="${mark === 'pass' ? 'good' : 'bad'}"><dt>${L('修改后', 'After')}</dt><dd>${actual !== null ? shown(actual) : ''}<small>${outcome}</small></dd></div>
          </dl>
        </div>
        <div class="spec-right">
          <div class="pick-head"><span>${L('选择一份修改','Choose a patch')}</span><span>${L('修好','Fixed')}</span><span>${L('保留','Kept')}</span></div>
          ${candidates.map(key => `<button type="button" class="pick-row" data-study="candidate" data-option="${key}" aria-pressed="${S.candidate === key}">
            <span>${labels()[key]}</span>${ratio(P.example[key][0], 'blue')}${ratio(P.example[key][1], 'green')}</button>`).join('')}
          <p class="pick-note">${L('四份修改都没通过新样例。两种参考旧测试的方法都选中了第三份。','All four patches failed the new example used for selection. Both rules that used old checks picked the third patch.')}</p>
        </div>
      </div>
      <p class="spec-takeaway" aria-live="polite">${L(
        kept[0] === kept[1] ? '原来正确的 18 个结果全都保住了。该修的 12 个，一个也没修好。' :
          `这份修改修好了 ${changed[0]} 个错误，又改坏了 ${kept[1]-kept[0]} 个原本正确的结果。`,
        kept[0] === kept[1] ? 'All 18 correct results stayed correct. All 12 errors stayed too.' :
          `This patch fixed ${changed[0]} of 12 errors and broke ${kept[1]-kept[0]} of 18 previously correct results.`)}</p>`;
  }

  function history() {
    const group = D.subsets[`${S.model}/${S.eligible}`];
    const p = group.policies[S.rule];
    const diff = p.gains - p.breaks;
    const net = p.gains || p.breaks ? L(
      `全部通过的组数${diff === 0 ? '不变' : (diff > 0 ? '净增 ' : '净减 ') + Math.abs(diff) + ' 组'}。新通过 ${p.gains} 组，${p.breaks ? p.breaks + ' 组从通过变为未通过。' : '原来通过的也都保住了。'}`,
      `Across all ${group.n} sets, ${p.gains} gained a full pass and ${p.breaks} lost one. The net change was ${fmt(diff)}.`
    ) : L('这批答案里没有一份能通过全部测试。换选法可以减少回归，仍有新要求没有实现。',
          'None of the patches in these sets passed every test. Changing the selection rule reduced regressions but left changes unfinished.');
    const count = group.n;
    const choices = ['direct', 'acceptance', 'keep_all', 'guard'];
    const names = {...labels(), direct: L('取第一份', 'First candidate')};
    const buckets = [
      [p.recovered, L('全部通过','All tests passed'), 'green'],
      [p.preserved, L('每个输出都和修改前一样','Every output matched the old version'), 'rust'],
      [p.other, L('还有部分要求没改对','Some changes still missing'), 'stone']
    ];
    byId('historyStudy').innerHTML = header(
      L('1. 换一份答案，少了多少回归？','1. What happens when we choose a different patch?'),
      L('我们从 30 个仓库里选了 261 次 Python 函数修改。两个模型分别为每次修改写四份答案，共 522 组。每组先用一个新样例和最多十条旧测试挑答案，再用另一批输入检验结果。',
        'We took 261 Python function revisions from 30 repositories. Each of two models wrote four patches per revision, giving 522 sets. We used one new example and up to ten old checks to choose a patch, then tested it on fresh inputs.')
    ) + `
      <div class="control-row study-controls">
        ${switcher('model',L('模型','Model'),[['all',L('全部','Both')],['4b','Qwen3-4B'],['phi','Phi-4-mini']])}
        ${switcher('eligible',L('四份答案里','New example'),[['all',L('全部','All sets')],['1',L('至少一份通过新样例','At least one passed')],['0',L('全部没通过','None passed')]])}
      </div>
      <div class="split-2 results-pair">
        <div class="col">
          <h3 class="fig-head">${L(`${count} 组答案，四种选法`, `Four ways to choose from ${count} sets`)}</h3>
          <p class="fig-sub">${L(`其中 ${group.possible} 组至少有一份能通过全部测试。`,`${group.possible} sets contain a patch that passes every test.`)}</p>
          <div class="table-scroll"><table class="booktabs study-table">
            <thead><tr><th>${L('选法','Selection rule')}</th><th class="num">${L('全部通过','All passed')}</th><th class="num">${L('出现回归','Regression')}</th></tr></thead>
            <tbody>${choices.map(k => `<tr class="${k === S.rule ? 'tracked' : ''}"><td>${names[k]}</td><td class="num">${group.policies[k].complete}</td><td class="num">${group.policies[k].loss}</td></tr>`).join('')}</tbody>
          </table></div>
          <p class="pick-note">${L('后两种选法都优先选通过新样例的答案。一个直接数旧测试失败了几条，另一个还考虑每条测试走过哪些代码。','The last two rules prefer patches that pass the new example. One counts failed old checks. RetainGuard also considers which lines each check ran.')}</p>
        </div>
        <div class="col outcome-box">
          ${switcher('rule',L('对比只看新样例','Compare with new example only'),[['guard','RetainGuard'],['keep_all',L('数失败条数','Count failures')]])}
          <div aria-live="polite">
          <h3 class="fig-head">${L(`避免回归的 ${p.prevented} 组里，改对了几组？`,`What happened in the ${p.prevented} sets that avoided a regression?`)}</h3>
          <div class="outcome-bar" aria-hidden="true">${buckets.map(([n,,tone]) => `<i class="t-${tone}" style="width:${100*n/(p.prevented || 1)}%"></i>`).join('')}</div>
          <ul class="outcome-key">${buckets.map(([n,txt,tone]) => `<li><i class="t-${tone}"></i><span>${txt}</span><b>${n}</b></li>`).join('')}</ul>
          <p class="net-note">${net}</p></div>
        </div>
      </div>
      <details class="research-more" id="selectorDetail"><summary>${L('拆开看三条选取规则','Explore the three selection rules')}</summary><div id="factorialBody"></div></details>`;
    factorial();
  }

  function factorial() {
    const group = P[S.sample], p = group.factorial[S.policy];
    const toggles = [
      L('优先选通过新样例的答案', 'Prefer patches that pass the new example'),
      L('至少三份答案给出相同的新结果时，免去该项的基础扣分', 'Waive the base penalty if three or more agree on a new result'),
      L('旧测试与新样例走过的代码越不同，失败扣分越多', 'Add a penalty when a failed check runs different lines from the new example')
    ];
    byId('factorialBody').innerHTML = `<div class="split-2">
      <div class="col">
        ${switcher('sample', L('完整样本', 'Full sample'), [['historical',L('历史修改','Historical')],['constructed',L('构造题','Constructed')]])}
        <div class="rule-checks">${toggles.map((txt,i) => `<label><input type="checkbox" data-factor="${i}"${S.policy[i] === '1' ? ' checked' : ''}><span>${txt}</span></label>`).join('')}</div>
      </div>
      <div class="col">
        <p class="fig-sub">${L('每条失败的旧测试原本扣一分。切换上面三条规则，比较同一批答案的八种选法。','Start with one penalty point per failed old check. Toggle the rules to compare eight ways to rank the same patches.')}</p>
        <dl class="probe-output policy-result" aria-live="polite">
          <div><dt>${L('组数','Sets')}</dt><dd>${group.n}</dd></div>
          <div class="good"><dt>${L('全部通过','All passed')}</dt><dd>${p.complete}</dd></div>
          <div class="bad"><dt>${L('出现回归','Regression')}</dt><dd>${p.loss}</dd></div>
        </dl>
        <p class="pick-note">${S.policy === '111' ? L('三项都打开时，用的是 RetainGuard。','All three rules together give RetainGuard.') :
          S.policy === '100' ? L('只打开第一项时，按旧测试失败数挑答案。','The first rule alone gives the failure count method.') :
          L(`相对三项全开，全部通过 ${fmt(p.complete-group.factorial['111'].complete)} 组，回归 ${fmt(p.loss-group.factorial['111'].loss)} 组。`,`Compared with RetainGuard, full passes change by ${fmt(p.complete-group.factorial['111'].complete)} and regressions by ${fmt(p.loss-group.factorial['111'].loss)}.`)}</p>
      </div></div>`;
  }

  function layout() {
    byId('layoutStudy').innerHTML = header(
      L('2. 只改简介，标题也跟着变了吗？','2. Why did a change to blurbs affect headlines?'),
      L('原来的函数给标题和简介补句号。现在只改简介，遇到问号或感叹号就直接返回。标题仍要补句号。我们把同一个需求交给模型，只换了起始代码的写法。','A function adds a period to headlines and blurbs. The request lets blurbs end in a question mark or exclamation point. Headlines still need the period. We gave the model the same request with two versions of the starting code.')
      ) + `<div class="split-asymm layout-grid">
        <div class="col" id="codeBody"></div>
        <div class="col" id="layoutBody"></div>
      </div>
      <p class="followup">${L('两边都要改时，两种写法全部通过的次数分别是 196 和 198。只改一边时，分开写多通过了 86 次。','When both branches needed the change, 196 edits passed with a shared return and 198 with separate returns. For one-branch edits, separate returns gained 86 full passes.')}</p>`;
    codeBody();
    layoutBody();
  }
  function codeBody() {
    const d = D.layout;
    const shared = S.code === 'shared';
    const code = d.programs[S.code].trimEnd().split('\n').map(line => line.includes('endswith') && line.includes('?') ? `<mark>${esc(line)}</mark>` : esc(line)).join('\n');
    byId('codeBody').innerHTML = `
      ${switcher('code',L('起始写法','Start'),[['shared',L('共用返回逻辑','Shared return')],['split',L('分开返回','Separate returns')]])}
      <div class="code-example">
        <div class="code-label"><span>${L('模型改完的代码', 'Edited code')}</span><span>Qwen3.5-9B</span></div>
        <pre tabindex="0"><code>${code}</code></pre>
      </div>
      <div class="code-result" aria-live="polite">
        <span>${L('标题','Headline')} <code>${esc(d.args[0][0])}</code></span>
        <span aria-hidden="true">→</span><code class="${shared?'bad':'good'}">${esc(shared? d.args[0][0]: d.expected)}</code>
        <b class="${shared?'bad':'good'}">${d.passed[S.code]} / 80 ${L('通过','passed')}</b>
      </div>
      <p class="pick-note">${shared ? L('判断问号的代码也会处理标题。这个标题少了末尾的句号。','The new punctuation check also runs on the headline, so it loses its final period.') :
        L('标题提前返回。只有简介会执行新增的判断。','The headline returns early. Only the blurb reaches the new check.')}</p>`;
  }
  function layoutBody() {
    const names = [
      ['local_complete', L('只改一边时全部通过','All tests passed for a local change')],
      ['global_pass', L('两边都改时全部通过','All tests passed for a global change')],
      ['local_sibling', L('误改了另一边','Error on the untouched branch')],
      ['local_masked', L('新要求通过但出现回归','Regression despite passing new checks')],
      ['tokens_sibling', L('提示等长时误改另一边','Untouched branch error with equal token counts')],
      ['helper_sibling', L('用辅助函数时误改另一边','Untouched branch error with a helper function')]
    ];
    const d = P.layouts[S.layout];
    const passed = ['local_complete','global_pass'].includes(S.layout);
    const gap = Math.abs(d.delta_pp).toFixed(1);
    const pair = (n,label) => `<div class="layout-metric"><div><span>${label}</span><strong>${pct(n,d.n)}</strong><small>${n} / ${d.n}</small></div>${bar(n,d.n,passed?'green':'rust')}</div>`;
    byId('layoutBody').innerHTML = `<label class="metric-select"><span class="control-label">${L('比较指标','Measure')}</span>
      <select data-select="layout">${names.map(([k,v])=>`<option value="${k}"${S.layout === k ? ' selected' : ''}>${v}</option>`).join('')}</select></label>
      <div class="layout-bars" aria-live="polite">
      <p class="fig-sub">${L(`30 道题，6 个模型，共 ${d.n} 对修改。`,`${d.n} paired edits on 30 tasks with six models.`)}</p>
      ${pair(d.before,L('共用返回逻辑','Shared return'))}${pair(d.after,L('分开返回','Separate returns'))}
      <p class="net-note">${L(`分开写后，${passed ? '全部通过率' : '出错比例'}${d.delta_pp>0?'高了':'低了'} ${gap} 个百分点。`,
        `With separate returns, the ${passed ? 'pass' : 'error'} rate was ${gap} percentage points ${d.delta_pp>0?'higher':'lower'}.`)}</p>
      <p class="fig-sub">${L('差值的 95% 区间为','95% interval for the difference')} ${fmt(Number(d.ci95_pp[0].toFixed(2)))} ${L('至','to')} ${fmt(Number(d.ci95_pp[1].toFixed(2)))} ${L('个百分点','percentage points')}</p></div>`;
  }
  function changingRules() {
    const r = R.phase6;
    byId('changingRules').innerHTML = header(L('3. 规则变了，哪些旧测试还算数？','3. Which old tests still apply after the rules change?'),
      L('从同一份代码出发，我们让模型加一个功能。一次沿用原规则，另一次同时更换一条规则。只看两次都该保留的行为，144 对修改里，发生回归的次数从 12 增到 28。',
        'Starting from the same code, we asked for a feature twice. One request kept the rules, and the other changed one. Across 144 pairs, regressions on behavior required in both versions rose from 12 to 28.')
    ) + `<div class="split-2 results-pair">
      <div class="col" id="validBody"></div>
      <div class="col">
        <h3 class="fig-head">${L('把过期的测试发回给模型会怎样？','What if the model gets an outdated test?')}</h3>
        <p class="fig-sub">${L(`另外 ${r.retry.n} 次修改中，模型投票选出了 ${r.triggered} 次需要重试的答案。其中 ${r.stale} 次拿来反馈的旧测试已经过期。`,
          `In a separate set of ${r.retry.n} edits, a model vote prompted ${r.triggered} retries. The feedback used an outdated expectation ${r.stale} times.`)}</p>
        <div class="retry-list">
          ${[[L('原答案','Original answers'),r.retry.before],[L('每次都采用重试结果','Always take the retry'),r.retry.after]].map(([label,n])=>`<div><span>${label}</span>${bar(n,r.retry.n,'green')}<b>${n}/${r.retry.n}</b></div>`).join('')}
        </div>
        <p class="pick-note">${L('每次都接受重试结果，原来全部通过的答案里有 34 份丢了分，没有一份从未通过变成全部通过。','Always accepting the retry cost 34 full passes and gained none.')}</p>
      </div></div>
      <details class="research-more" id="retryDetail"><summary>${L('重试后先跑一次测试，再决定是否替换','Check the retry before replacing the answer')}</summary><div id="retryBody"></div></details>`;
    validBody();
    retryBody();
  }
  function validBody() {
    const p = R.phase5;
    const valid = S.old === 'valid';
    const n = valid ? p.shared_loss.after : p.stale_flags;
    byId('validBody').innerHTML = `${switcher('old',L('更换规则后','After a rule change'),[['valid',L('只查仍有效的','Current checks')],['all',L('沿用全部旧测试','All old checks')]])}
      <div class="layout-metric" aria-live="polite"><div><span>${L('被标为回归','Flagged as regressions')}</span><strong>${pct(n,144)}</strong><small>${n} / 144</small></div>${bar(n,144,'rust')}</div>
      <p class="net-note">${valid ? L('28 份修改破坏了本该保留的行为。其余 116 份都保住了这些行为。','28 edits broke behavior that was still required. The other 116 kept it intact.') :
      L('96 份修改被标为回归。其中 68 份保住了仍然有效的行为，甚至有 22 份通过了全部现行测试。','96 edits were flagged. Of those, 68 kept every behavior still required and 22 passed all current tests.')}</p>`;
  }

  function retryBody() {
    const c = P.constructed, p = c.policies;
    byId('retryBody').innerHTML = `<div class="split-2"><div class="col">
      <p class="fig-sub">${L('在另一批 540 组构造题答案中，114 组触发了重试。我们分别给出三种提示。复测时，只有新结果有所改善，同时保住需要保留的旧测试，才替换原答案。','In a separate experiment on 540 sets of patches for constructed tasks, 114 sets triggered retries. We tried three prompts. The recheck accepted a retry if it improved visible results and kept the protected checks passing.')}</p>
      ${switcher('retry',L('重试提示','Retry prompt'),[['neutral',L('一般提醒','Reminder')],['case',L('失败样例','Failing case')],['trace',L('样例和执行行号','Case and line numbers')]])}
      </div><div class="col"><div class="table-scroll"><table class="booktabs study-table">
      <thead><tr><th>${L('采用方式','Choice')}</th><th class="num">${L('全部通过','All passed')}</th><th class="num">${L('出现回归','Regression')}</th></tr></thead>
      <tbody>${[['guard', L('原答案','Original')],[S.retry+'_raw',L('直接替换','Always replace')],[S.retry+'_checked',L('复测后替换','Recheck first')]].map(([k, title])=>`<tr><td>${title}</td><td class="num">${p[k].complete}</td><td class="num">${p[k].loss}</td></tr>`).join('')}</tbody>
      </table></div><p class="pick-note" aria-live="polite">${L(`114 份重试结果中，复测后采用了 ${P.retries.used[S.retry]} 份。`,`After rechecking, we kept ${P.retries.used[S.retry]} of 114 retries.`)}</p></div></div>`;
  }
  function render(lang) {
    zh = lang === 'zh';
    const copy = {
      history: L('挑选答案','Selection'), layout: L('代码结构','Structure'), changes: L('旧测试','Old tests'),
      report: L('研究报告','Report'), formatTab: L('负数的千位分隔符','Formatting negative numbers')
    };
    for (const el of document.querySelectorAll('[data-copy]')) el.textContent = copy[el.dataset.copy];
    const open = Array.from(document.querySelectorAll('.research-more[open]'), el => el.id);
    formatter();
    history();
    layout();
    changingRules();
    for (const id of open) byId(id).open = true;
    byId('followupClarify').textContent = L(
      '把两种约定分开写给模型，让它各写一份代码。288 组里有 131 组两次都通过了。再补上 355 个测试输入后，还剩 129 组。',
      'We also asked for each convention separately. In 131 of 288 pairs, the model got both requests right. After adding 355 inputs, 129 pairs still passed both.');
  }
  const refresh = {candidate: formatter, input: formatter, model: history, eligible: history, rule: history,
    sample: factorial, policy: factorial, code: codeBody, layout: layoutBody, old: validBody, retry: retryBody};
  function update(key, value, selector) {
    if (S[key] === value) return;
    const keepOpen = byId('selectorDetail').open;
    S[key] = value;
    refresh[key]();
    if (keepOpen) byId('selectorDetail').open = true;
    document.querySelector(selector)?.focus({preventScroll:true});
  }
  document.addEventListener('click', event => {
    const btn = event.target.closest('button[data-study]');
    if (!btn) return;
    const {study,option} = btn.dataset;
    update(study,option,`[data-study="${study}"][data-option="${option}"]`);
  });
  document.addEventListener('change', event => {
    const t = event.target;
    if (t.matches('select[data-select]')) {
      update(t.dataset.select, t.value, `[data-select="${t.dataset.select}"]`);
    } else if (t.matches('input[data-factor]')) {
      const next = S.policy.split('');
      next[Number(t.dataset.factor)] = t.checked ? '1' : '0';
      update('policy',next.join(''),`[data-factor="${t.dataset.factor}"]`);
    }
  });
  window.retainFindings = {render};
})();
