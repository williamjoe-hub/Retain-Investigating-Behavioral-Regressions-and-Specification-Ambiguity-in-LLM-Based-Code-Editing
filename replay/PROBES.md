# Post-hoc base behavior check

Specified after the original 960 edits, two repair arms and wording check were scored, while the third repair arm was running. Run this check once for the full set. Keep earlier counts fixed. The sampling code was written with knowledge of aggregate results and some earlier cases. These are exploratory probes.

Generate 48 distinct argument lists per task with a deterministic task-specific pseudorandom stream. Exclude every argument list already tested at any version. Stay inside the original input domain, without new options, syntax or commands. Use the supplied starting function in WASI as the reference. Exact recursive values and types must match the original checker. Validate the resulting file by replaying the starting functions. This measures agreement with prior behavior. The starting function remains a potential source of specification errors.

For each of the 960 edits, compare the same 48 probes on both versions. Count previously passing probes lost. In particular, count edits passing every active original check that still lose a previously passing probe. Separate pre-existing failures. Disclose invalid outputs, capped cases and any unusable executions. Keep probes out of the selection strategies, repair feedback, and original loss labels.

For all three repair conditions also check whether a strict restoration on the original checks retains every base probe passed either before the edit or immediately before repair. Do not require restoration of probes that already failed in both. This secondary endpoint measures whether the original success criterion survives this check. It cannot establish correctness on all inputs.
