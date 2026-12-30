# Retain · The old tests pass. Did the edit work?

[中文](brief-zh.md) · [PDF](brief-en.pdf) · [Interactive demo](https://williamjoe-hub.github.io/Retain-Investigating-Behavioral-Regressions-and-Specification-Ambiguity-in-LLM-Based-Code-Editing/) · [Research report](retain-technical-report.pdf)

Retain tracks what language models change in Python code and what they leave untouched.

> A number formatter printed `-,123` for `-123`. Of four patches, the one we chose kept all 18 correct results. It also kept the stray comma and failed all 12 checks that required a change.

## Why did 50 fewer regressions yield just six more full passes?

We sampled 261 Python function revisions from 30 repositories. Each of two models wrote four patches per revision, giving 522 sets. We picked one patch per set using a new example and up to ten old checks, then tested it on fresh inputs.

| Selection rule | All passed | Regression |
| --- | ---: | ---: |
| Take the first patch | 140 | 223 |
| Use the new example alone | 181 | 201 |
| Prioritize the new example, then count old failures | 188 | 148 |
| RetainGuard weights failures by execution path | 187 | 151 |

Using the new example alone led to 201 regressions. RetainGuard reduced that count to 151. Of the 50 patches that avoided a regression, **eight passed every test**, 40 reproduced every old output and two missed some changes. Two other sets lost a full pass, for a **net gain of six**.

In each of those 40 sets, all four patches failed the new example.

## Does a change to one branch spill into the other?

Suppose blurbs can end in a question mark but headlines still need a period. Across 720 paired edits by six models on 30 tasks, errors on the untouched branch fell **from 123 to 54** with separate returns.

| All tests passed | Shared return | Separate returns |
| --- | ---: | ---: |
| Change one branch | 313/720 (43.5%) | 399/720 (55.4%) |
| Change both branches | 196/360 (54.4%) | 198/360 (55.0%) |

## What changed with clearer requests and feedback?

**Clearer requests** Across 288 pairs on 48 tasks, specifying a convention such as the starting index raised passes from 80 to 159. When either consistent convention counted, passes rose from 167 to 171.

**Error messages** Showing the actual result led to 19 more repairs in the first 126 cases. Dictionary access errors accounted for 14 of them. On 55 new cases, the same prompt yielded one more repair.

**Updating tests** After a rule changed, the old tests flagged 96 of 144 edits. Only 28 broke behavior that still had to work.

---

Six models edited constructed tasks. Qwen3-4B and Phi-4-mini also edited historical functions. [Code and data](https://github.com/williamjoe-hub/Retain-Investigating-Behavioral-Regressions-and-Specification-Ambiguity-in-LLM-Based-Code-Editing)
