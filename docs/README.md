# Retain

[Open the interactive demo](https://williamjoe-hub.github.io/Retain-Investigating-Behavioral-Regressions-and-Specification-Ambiguity-in-LLM-Based-Code-Editing/) · [English brief](brief-en.md) · [中文简报](brief-zh.md) · [Technical report](retain-technical-report.pdf)

The demo opens in English. Choose **中文** in the top bar to switch languages. To work offline, extract the [ZIP](https://github.com/williamjoe-hub/Retain-Investigating-Behavioral-Regressions-and-Specification-Ambiguity-in-LLM-Based-Code-Editing/raw/refs/heads/main/dist/retain-interactive.zip) and open [index.html](index.html).

[直接打开中文演示](https://williamjoe-hub.github.io/Retain-Investigating-Behavioral-Regressions-and-Specification-Ambiguity-in-LLM-Based-Code-Editing/?lang=zh)，可以逐个测试四份修改，切换选法，或查看每轮修改的结果。

## Three examples to try

1. Start with the formatter. Switch from **Check scope** to **Minimal edit** on `-123`. Compare fixes with results retained across the other inputs.
2. Under **Selection**, choose **None passed**. Of the 231 sets, 42 avoid a regression with RetainGuard. Forty of those 42 reproduce every old output.
3. Under **Structure**, switch from a shared return to separate returns. Follow the headline through the two edited programs and compare outcomes across 30 tasks.

## Reading copies

| Language | Web | PDF | Markdown |
| --- | --- | --- | --- |
| English | [Read](brief-en.html) | [One page](brief-en.pdf) | [GitHub](brief-en.md) |
| 中文 | [阅读](brief-zh.html) | [一页简报](brief-zh.pdf) | [文字版](brief-zh.md) |

The [technical report](retain-technical-report.pdf) covers all seven phases. [Study files](https://github.com/williamjoe-hub/Retain-Investigating-Behavioral-Regressions-and-Specification-Ambiguity-in-LLM-Based-Code-Editing/tree/main/study) · [Data checks](QA.md)
