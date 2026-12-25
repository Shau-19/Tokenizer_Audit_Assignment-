# Part C: Making replies casual in six Indian languages

**Decision: (b), one small rewriter (up to 1B: a shared base plus one adapter per language),
trained on casual rewrites written by a large open model on the A100.** Prompting (c) is the
baseline it must beat. Facts (numbers, dates, names, statuses) are masked as placeholders and
restored after rewriting, so the rewriter can't alter them; negations can't be masked, so
the blind tests check those.

**Why.** Prompting a 4B model may not hold a casual register in lower-resource languages, and
launching only my reviewer's two languages doesn't answer the ask. No API, but the A100 runs
open models locally: Sarvam-M (24B, Apache 2.0, trained on all six languages) writes the
training pairs; a judge from a *different* family scores them, so it isn't grading its own
style. Unlike (a), a rewriter leaves the main model untouched and can be switched off per language.

## 1. Assumptions
- A blind comparison takes the reviewer 90 s (2 min worst case); ties (20%) count as no win.
- 2,000 teacher rewrites per language; replies up to 512 tokens; 3 training epochs.
- A100 spec sheet (2.0 TB/s, 312 TFLOPS) at the efficiency measured on the L4 (65% bandwidth,
  50% compute); training at 30% of peak.

## 2. Back-of-envelope arithmetic (`python budget.py ...`)
- **Reviewer (Hindi + Kannada):** per language 20 day-1 + 100 judge-calibration + 40 dev +
  200 test + 20 repeats = 380; x2 = 760 judgements x 90 s + 1 h calibration = **20.0 h of 30**
  (26.3 h at 2 min). Week 1: 7.0 h.
- **A100:** teacher, 12,000 rewrites one at a time: 62.5 h; judge, 3,280 judgements (both
  orders): 0.7 h; training, 36.9M tokens: 0.7 h. **63.9 of 336 hours.**
- **Serving on the L4:** a 1B rewriter leaves **21** full-length request slots instead of 25
  and adds up to 5.3 s per 512-token reply (0.6B: 23, 3.2 s).

## 3. Success metric
Per language, on 200 held-out tasks: **at least 120 blind wins (60%) over today's reply and
zero critical errors** (a changed amount, date, status or refusal, or an invented promise;
checked by code in every language). The reviewer judges Hindi and Kannada; the judge covers
the other four with its bar raised by its measured bias (e.g. 15 points keener than the
reviewer: 75%). 120/200 has a 0.3% chance by luck.

## 4. Kill criterion
- Any critical error: stop that language the same day.
- **Day 6:** judge matches the reviewer on under 80% of 160 calibration pairs: launch Hindi
  and Kannada only.
- **Day 10:** rewriter wins 20 or fewer of 40 dev comparisons against prompting: ship
  prompting (it costs no serving capacity).
- **Day 20:** below the success bar: keep today's replies in that language.

## 5. Day-1 experiment
20 Hindi and 20 Kannada tasks built in **pairs that differ in one fact** (refund *pending* vs
*approved*): today's reply, a prompted reply and the teacher's rewrite, judged blind by the
reviewer (who also flags fact errors) and by the judge. It tests the teacher's quality, whether
facts survive and the judge's bias, and timing each judgement tests the 90 s assumption.

**The honest gap.** Tamil, Telugu, Bengali and Marathi are checked only by a judge calibrated
on other languages, so I'd ask product for a few hours of native-speaker spot checks before full
launch. **Later:** ~576 reviewer-checked pairs for DPO; six full specialists if compute allows.