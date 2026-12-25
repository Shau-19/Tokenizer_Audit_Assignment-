# AI usage

I used Claude (chat, plus Claude Code on my machine) and ChatGPT throughout. My rule: **no
number goes in unless I ran the command myself.** When an AI showed me a number from its own
environment, I re-ran it on my machine or left it out.

## What I did myself
- **Read both starter samples** and matched sentences by meaning (I read Hindi): only line 3 is a
  partial same-line match; the real pairs are in `partA/data/alignment.csv`.
- **Worked out results by hand before running some of them** (e.g. that the double-space fix
  raises Hindi line fertility by about 1.5 and English by about 0.15, so the ratio goes up; it
  went 5.8871 -> 5.9221). Where I didn't predict, NOTEBOOK.md says so.
- **Ran every script on my machine** (Windows, Python 3.14) and compared with what Claude got in
  its sandbox; `capacity.py`, `cost_model.py` and `budget.py` matched exactly.
- **Caught tool problems in my own output:** transformers warned that Sarvam-M's split pattern
  was wrong; I re-ran with `fix_mistral_regex` and checked the counts (unchanged at 2 decimals).
- **Questioned the method, not just the numbers:** asked whether the code had typed-in numbers
  (three were removed), whether F3 was really a bug (it isn't; relabelled), and whether 24 was
  the best cap (the sweep in `capacity.py` came from that).
- **Proposed the "lighter requests" idea** in Part B (keep shared context outside each request),
  refined with Claude into prefix caching and retrieval; it is in B3 and A4, labelled not measured.
- **Chose the Part C verdict.** My first idea was a small fine-tuned rewriter with RL. Claude's
  draft recommended prompting in Hindi and Kannada only; I rejected it as too shallow and as
  covering 2 of 6 languages. Final plan: one rewriter with an adapter per language, trained on
  rewrites from an open model on the A100, judged by a different model family whose bias my
  reviewer measures (I raised the risk of the judge favouring its own data). The RL idea became
  DPO on my reviewer's judgements; six full specialists went to future work.
- **Kept Flam's files out of the repo** after reading the confidentiality note in the email.

## Where AI helped
- **Learning from zero:** tokenizers, BPE, UTF-8 and graphemes, fertility, KV cache, GQA,
  preemption, goodput, and the cost model step by step (Claude).
- **Code:** Claude wrote and tested most of `fertility_audit.py` (one flag per change),
  `probes.py`, `pair_check.py`, `prepare_corpus.py`, `analyze_corpus.py`, `cost_model.py`,
  `capacity.py` and `budget.py`. I asked for flags so the no-flag run always reproduces 5.8871x.
- **Research:** which open models match FLM-4B's spec (ChatGPT screened configs; Claude checked
  Llama 3.2 3B's config), tokenizer families, the corpus choice (IN22-Conv and NTREX over
  FLORES+), Sarvam-M's languages and licence, and vLLM's metric names.
- **Write-ups:** Claude drafted the answers and the diagrams from my outputs; I edited them and
  can explain each line.
- **NOTEBOOK.md:** Claude drafted it from our session history (the runs, mistakes and decisions);
  I corrected it and added my own predictions.
- **Checking:** Claude Code on my machine applied edits and ran independent checks: every number
  in the write-ups against my outputs, a clean re-run of every README command, and a git dry run
  for confidential files.
- **Part C:** the day-1 "pairs that differ in one fact" test came from a ChatGPT draft. Claude
  suggested distillation from Sarvam-M, swapping the order of each judged pair, and raising the
  bar for unchecked languages by the judge's measured bias.

## Where AI misled me
- Claude miscounted GPT-2 tokens: said "cricket" = 2 and "क्रिकेट" = 13; re-running gave 3 and 14.
- Claude said "0 of 10" sample lines match; reading them myself, line 3 is a partial match.
- Claude's first averaging example compared lines across languages; corrected.
- A Claude experiment training small tokenizers on more Hindi data broke (its word list missed
  most test words). Dead end, not used.
- Claude's drafts had 6 numbers that didn't match my outputs (e.g. "±1.5%" for ±2%) and later a
  double-counted reviewer hour; its code had three typed-in numbers; and it overclaimed in places
  (F3 called a bug, "the rewriter cannot change facts"). The independent checks caught these.
- ChatGPT's model screen ranked NeuralPipe-4B (an obscure community merge) as a 6/7 match; dropped.
- ChatGPT reported MASSIVE results and a Qwen3-0.6B rewriter test from its own sandbox. Not
  reproduced by me, so not used.
- An earlier ChatGPT audit of the assignment was a reference only; none of its numbers are used.

## Without AI I can
Re-derive the KV-cache arithmetic (114,688 B per token, 12.08 GB, 25 requests), the cap-at-24
waves (122.32 s, +23.8%), both goodput routes (200.9 and 201.1), and the cost walk-through for
Hindi (2.28x) and Kannada (13.2x); explain why each A2 change moves the ratio the way it does;
and add a flag live.