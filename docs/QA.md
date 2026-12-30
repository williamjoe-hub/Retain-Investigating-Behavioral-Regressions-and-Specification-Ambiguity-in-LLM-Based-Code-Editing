# Retain demo checks

The demo reads two local datasets. `data.js` contains the original multi-turn study. `study-data.js` adds the selected follow-up experiments and historical cases.

## Rebuild from the repository

Run from the repository root with Python 3.11 or later.

```sh
python -B study/export_demo.py --check
python -B -m unittest discover -s study -q
```

Removing `--check` rebuilds `docs/study-data.js` after checking the public input hashes and recomputing the study results. The [exporter](https://github.com/williamjoe-hub/Retain-Investigating-Behavioral-Regressions-and-Specification-Ambiguity-in-LLM-Based-Code-Editing/blob/main/study/export_demo.py) reads the recorded programs as text. The page displays saved test outcomes.

## Expected results

| View | Check |
| --- | --- |
| Language | Opening `index.html` starts in English even after using Chinese. An explicit `?lang=zh` opens the Chinese demo and brief links. |
| Number formatting | On `-123`, checking scope retains `-,123`. The minimal edit returns `-123`. The example has 12 inputs to fix and 18 to preserve. |
| Historical selection | Of 522 sets, 291 have a patch passing the new example and 231 have none. The two model filters each cover 261 sets. |
| RetainGuard | The 50 avoided regressions split into 8 full passes, 40 matches to every old output and 2 other incomplete edits. Eight gains and two losses give six additional full passes. |
| Count old failures | The 53 avoided regressions split into 9 full passes, 41 old-output matches and 3 other incomplete edits. |
| Selection rules | On 540 constructed sets, enabling all three gives 381 full passes and 104 losses. Disabling acceptance priority alone gives 297 and 124. |
| Code structure | The two recorded edits pass 64 and 80 tests. Across the local comparisons, errors on the untouched branch fall from 123 to 54 in 720 pairs. |
| Changed requirements | The same 144 edits produce 96 flags under every old expectation and 28 under the still-valid ones. |
| Clarification | 288 pairs give 80 to 159 passes under the intended rule and 167 to 171 under either convention. |
| Repair feedback | Adding the actual result changes strict restorations from 14 to 33 out of 126 and from 11 to 12 out of 55. |

The [research report](retain-technical-report.pdf) and [recorded outcomes](https://github.com/williamjoe-hub/Retain-Investigating-Behavioral-Regressions-and-Specification-Ambiguity-in-LLM-Based-Code-Editing/tree/main/docs/evidence) give the underlying comparisons.
