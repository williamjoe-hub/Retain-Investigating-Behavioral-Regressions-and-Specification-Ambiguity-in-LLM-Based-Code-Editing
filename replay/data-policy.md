# Execution amendment

First replay of the 192-response pilot used a single per-version WASI fuel cap. On three Mistral versions of workdays, the cap interrupted a batch. In the second edit, a weekend-only workweek can never satisfy the separate weekday condition that advances the counter. This made even unrelated completed checks unavailable.

For all reported replays we cap *each check* at 10,000 traced line events in the candidate, alongside the original per-version WASI cap. A check exceeding this threshold fails with a distinct LineBudgetExceeded label. This is an operational limit, not a proof of nontermination. Other checks still run. A version-wide guest failure remains a missing observation and removes adjacent transitions. Model outputs and selection rules are unchanged. Preserve the first pilot summary and compare excluding all transitions touching capped versions as a sensitivity analysis.

For the 16-task three-model pilot, the original global-only scoring included 173 eligible edits, 40 regressions and one silent regression. The cap was changed after inspection, before scoring the second suite. Neither suite is a hidden leaderboard.
