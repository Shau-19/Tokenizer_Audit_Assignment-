# Lab notebook

Chronological log: hypothesis -> experiment -> result -> what changed in my thinking.
Exact commands are in `README.md`; numbers are from my own runs. Where I didn't write a
prediction down before running, I say so instead of filling one in afterwards.

## Day 1: reproduce the intern, then audit `fertility.py`

**1. Reproduce.** Ran `fertility.py` unchanged on the two sample files: 5.89x (5.8871).
Decision: build `fertility_audit.py` so that with no flags it gives exactly 5.8871, and every
fix is one flag. Then each before/after differs in one thing only.

**2. Lowercasing.** No prediction written down. `--no-lower`: 6.0590x. Surprise: fixing a bug
made the gap *bigger*. English fertility fell (1.2652 -> 1.2293) and Hindi didn't move.
Per line: 3 English lines gain a token (NASA, Thursday, GPU); no Hindi line changes.

**3. Dead end in my own patch.** My first `--no-lower` edit didn't pass the flag into
`analyze()`, so the output didn't change. Fixed with `lower=not args.no_lower`.

**4. `split(" ")`.** I worked out by hand that the double spaces (eng line 7, hin line 10)
would raise Hindi's line fertility by about 1.5 and English's by about 0.15, so the ratio
should go up. Run: `--split ws` 5.9221x (+1.5 Hindi, +0.18 English). Probes showed the same
bug can push either way: double space = too many words, tab/NBSP = too few.

**5. Averaging.** No prediction written down. `--average pooled`: 5.9076x; both fertilities fall
because short lines were over-weighted. Later I reclassified this as "wrong for a cost
question", not a bug: a mean of ratios is a valid average, just not what the GPU pays for.

**6. All three fixes together:** 6.1137x, about the sum of the three. So the code bugs explain
under 4% of the result. That made me look elsewhere for the "6x".

**7. Tokenizer.** Same buggy script, `--tokenizer o200k_base`: 1.3163x. This was the real
turning point: the tokenizer, not the code, produces "6x".

```mermaid
flowchart LR
  S["Intern: 5.89x<br/>GPT-2, per word, unmatched lines"] --> F["Fix all 3 code bugs<br/>6.11x"]
  S --> T["Same script, modern tokenizer<br/>1.32x"]
  S --> P["Same sentences, Llama-3 tokenizer, Day 2<br/>Hindi 2.27x, Kannada 7.97x"]
```

**8. Seed and NFC.** Seeds 1/42/1337 all 5.8871, and `--no-nfc` 5.8871. Probe: ज़रूरत typed two
ways is 10 vs 12 GPT-2 tokens without NFC, 12/12 with it. Both are "looks suspicious but fine".

**9. Reading the sample files myself.** Claude first said "0 of 10 lines match"; reading the
Hindi I found line 3 is a partial match. Real pairs: eng4=hin7, eng5=hin6, eng8=hin4 (full),
eng7~hin10 (close), saved in `data/alignment.csv`. `pair_check.py` on the 3 full pairs: 6.25x.

**10. Wrong framing I had.** I said "our aim is to increase the difference". Corrected: the aim
is to measure correctly, whichever way the number moves.

**11. AI errors caught.** Claude said "cricket"/"क्रिकेट" = 2/13 GPT-2 tokens; my run gave 3/14.
A Claude experiment training small tokenizers on more Hindi broke (its word list missed most
test words): dropped.

## Day 2: a real corpus, five tokenizers, cost, Part B

**12. Corpus.** Chose IN22-Conv (everyday conversation, n-way parallel, all six Part C
languages) plus NTREX (news) as a domain check. Not FLORES+: it is formal, Wikipedia-style
text, further from what an assistant receives.

**13. Mistake.** Ran `prepare_corpus.py` from `partB`; the output landed in the wrong folder.
Moved it to `partA`. Result: IN22-Conv 1,503 rows, NTREX 1,997, 0 dropped. Surprise: NFC
changed 473 Hindi lines in NTREX (nukta letters), so NFC matters on real data.

**14. Warning in my output.** transformers warned that Sarvam-M's split pattern was wrong.
Re-ran with `fix_mistral_regex`: warning gone, counts unchanged at 2 decimals.

**15. Surprise: the wrong language was blamed.** With the Llama-3 tokenizer, Hindi is 2.27x but
Kannada 7.97x, Tamil 6.98x, Telugu 7.23x. No prediction written down; I had assumed Hindi
was the worst case because the report said so.

**16. Denominators.** Per word moves Hindi -9% and Kannada +37% compared with per sentence; per
byte says Hindi is 0.89x ("cheaper than English"), which no bill would show. Conclusion:
divide by the same sentence (same meaning), never by words, characters or bytes.

**17. Cost, not just tokens.** Fitted two speeds on bench_log.csv (prefill 0.14 ms/token, decode
bandwidth ~195 GB/s), checked by fitting on short-prompt rows and predicting long ones
(within 2.1%) and the reverse (3.8%). Hindi chat request 2.28x GPU cost; 1.08x if the reply
is English. Kannada 13x for 8x tokens. A long Hindi request (4,387 tokens) doesn't fit 4,096.

```mermaid
flowchart LR
  P["Prompt tokens<br/>read all at once, ~0.14 ms each"] --> R["Reply tokens<br/>one step each"]
  R --> S["Every step re-reads<br/>8.4 GB of weights + every KV cache"]
  S --> C["Longer reply: more steps,<br/>slower steps, fewer requests fit"]
```

**18. Part B memory.** 114,688 B/token, 12.08 GB pool, 25 full-length requests fit. Ruled out the
wrong readings (24 Q heads -> 8.6; GiB -> 29). Predicted preemptions 7 and 23 = the log
exactly. Surprise in the data: `e2e_ms_p95` > `wall_clock_s` in 12 of 13 rows; flagged, not used.

```mermaid
pie title Where the L4's 24 GB goes
  "Model weights 8.4 GB" : 8.4
  "Runtime overhead 1.6 GB" : 1.6
  "KV cache pool 12.08 GB = 25 long requests" : 12.08
  "Held back, gpu_memory_utilization 0.92: 1.92 GB" : 1.92
```

**19. B2 fix.** Cap at 24: batch 48 +23.8%, but batch 32 -2.8%. Surprise: the fix hurts batch 32,
because the second wave of 8 leaves the GPU idle.

## Day 3 (25 Dec): checks, Part C, understanding

**20. Report claims re-run.** Same tokens, tok/char = 2.65x (bytes), 7.00x (code points),
10.86x (graphemes): the per-character claim depends on the unit. Hindi 3.90 vs English 4.86
code points per word: the report's "more characters per word" is false. The `<|endoftext|>`
crash reproduced at fertility.py line 61; the audited script reads it as text.

**21. False pass caught.** To show SmolLM3 = Llama 3.2's tokenizer, my first run printed
"0 of 0 lines identical". I took it as a pass; it had compared nothing (run from `partC`, the
glob found no files). Re-ran from `partA`: 17,500 of 17,500 identical.

**22. Typed-in numbers removed.** `capacity.py` and `cost_model.py` had 24 GB, 512/3584 and
batches 32/48 typed in. Now read from the spec and log; outputs identical.

**23. Is 24 really the best cap?** Tried every cap the log can predict: for batch 48, cap 8
-30.5%, 16 +1.0%, 24 +23.8%, 32 +4.7%. 24 is best: the largest batch with no preemption.

**24. Understanding Part B properly.** I first thought the prompt wasn't stored because we
don't count it in goodput. Wrong: the prompt is 7/8 of each request's KV memory; we only
leave it out when *measuring* speed. And 3,200 tok/s was never in the log: it was the
intern's forecast (doubling ~1,600), contradicted by the log's own batch-48 row (162 goodput).

**25. My idea: lighter requests.** If memory per request limits concurrency, keep context
outside each request. First version: a reserved "context region" that isn't processed.
Wrong: every decode step reads all of a request's context. Refined into two real
techniques: prefix caching (shared context stored once) and retrieval (send only relevant
parts). On a made-up example (48 requests sharing a 3,000-token document) 93 would fit
instead of 25. Not tested: no GPU, and the log doesn't say whether prompts share a prefix.
Kept as a labelled paragraph in B3, and as recommendation 5 in the A4 memo (send fewer
tokens: RAG and prefix caching matter more when Indic tokens cost 2-8x). Lost-in-the-middle is a quality issue, not speed, so it
stays out of the repo.

```mermaid
flowchart LR
  N["No sharing: every request<br/>stores the whole document"] --> N2["~470 MB each, 25 fit"]
  Y["Prefix caching: document<br/>stored once, shared"] --> Y2["344 MB once + ~126 MB each<br/>93 fit, made-up example"]
```

**26. Part C, change of verdict.** First draft: prompting in Hindi and Kannada only. I rejected
it: too shallow, and it covers 2 of the 6 languages asked for. My idea was mixture-of-experts;
corrected to what it really is, a router plus specialists, made cheap as one rewriter with an
adapter per language. Data without an API: a large open model (Sarvam-M) on the A100 writes
the training pairs. I raised that a judge grading text written by its own model would be
biased, so the judge is a different family and its bias is measured against my reviewer.
Adding noise to the judge doesn't remove bias; varied training data does help.
`budget.py`: reviewer 20 of 30 h, A100 63.9 of 336 h.

```mermaid
flowchart LR
  T["Sarvam-M on the A100<br/>writes casual rewrites"] --> F["Code checks facts<br/>numbers, dates, names"]
  F --> W["Train one rewriter<br/>+ an adapter per language"]
  W --> J["Judge from another family<br/>scores all 6 languages"]
  H["Reviewer: Hindi + Kannada"] -->|"measures the judge's bias"| J
  J --> G{"Clears the bar?"}
  G -->|"yes"| L["Launch that language"]
  G -->|"no"| K["Ship prompting<br/>or keep today's replies"]
```

**27. Independent number audit.** A second agent checked every number in the write-ups against
my outputs: 6 mismatches in drafts (e.g. "±1.5%" -> ±2%, "10-20%" -> up to 16%) and later a
double-counted calibration hour in the Part C memo. All fixed.

**28. Accidents caught.** `A2_audit.md` on disk once held a prompt instead of the audit, and A4
and the README lost their formatting from copy-paste. Replaced with the real files.

**29. Labelling for defensibility.** Ideas I can't back with a run stay in, but labelled: the
punctuation hypothesis (F3) and the unverified tokenizer families (A3) are marked "not tested",
the B3 "check" is marked as method 1 rearranged, "the rewriter cannot change facts" became
"negations can't be masked", and the README lists every idea I considered but didn't test.