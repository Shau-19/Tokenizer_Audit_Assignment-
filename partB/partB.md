# Part B: Capacity reconciliation

All numbers from:

    python capacity.py --spec ../../starter_kit/bench/model_spec.md --log ../../starter_kit/bench/bench_log.csv

which reads every model and hardware value from `model_spec.md` (nothing typed in).
Full output: `results.md`.

## The picture, from first principles

**The shelf.** The L4 has 24 GB. vLLM may use 92% of it (22.08 GB). The model's weights take
8.4 GB (4.2B numbers x 2 bytes each) and runtime overhead about 1.6 GB, which leaves
**12.08 GB** for the KV cache: the notes every running request keeps.

**One token's notes.** For every token a request has seen, the model keeps notes so later tokens
can look back at it: at each of 28 layers a key and a value, each 8 heads x 128 numbers, at
2 bytes per number. 2 x 28 x 8 x 128 x 2 = **114,688 bytes** (about 0.11 MB).

**How many requests fit.** A long request holds 3,584 prompt + 512 reply = 4,096 tokens of notes:
4,096 x 114,688 B = 469.8 MB. 12.08 GB / 469.8 MB = 25.7, so **25 fit** (B1).

**What happens past 25.** vLLM throws some requests' notes away and redoes their prompts later.
That is wasted work, so batches of 32 and 48 get *slower* (B2). Capping at 24 makes the extra
requests wait in line instead: +23.8% at batch 48.

**What users actually get.** Only generated tokens count: 24 x 512 / 61.16 s = **201 tok/s** at
batch 24, not the ~1,600 the counter shows, because the counter also counts the prompt tokens
read (B3). Batch 48 gives ~162, not ~3,200. The preemption counter would confirm it (B4).

## B1. KV-cache bytes per token and max concurrent sequences

**KV cache per token** = K and V x layers x KV heads x head_dim x bytes
= 2 x 28 x 8 x 128 x 2 B = **114,688 B (112 KiB)**.
GQA: the 24 query heads share 8 K/V heads, so the cache uses 8, not 24.

**Memory for KV** = 24 GB x 0.92 (gpu_memory_utilization) - 8.40 GB weights
(4.2B x 2 B fp16) - 1.6 GB runtime overhead = **12.08 GB**.

**Max concurrent sequences at max_model_len** = 12.08 GB / (4,096 x 114,688 B = 469.8 MB)
= 25.7 -> **25**.

**Reconciliation with the log.** Using these numbers, predicted KV use = batch x
(prompt+gen) x 114,688 B / 12.08 GB:

- matches `kv_cache_util` in all 11 rows without preemption (e.g. batch 24 long: 0.93 vs 0.93;
  batch 64 short: 0.47 vs 0.47);
- predicts preemption for batch - 25 sequences: **7 at batch 32, 23 at batch 48**, exactly the
  logged `preempted_seqs`.

Wrong readings are ruled out by the same check: using 24 Q heads gives 8.6 sequences (the
log runs 24 long requests with no preemption); reading "24 GB" as GiB gives 29 (the log
preempts at 32 with exactly 7 = 32 - 25).

## B2. Why long-prompt throughput falls above batch 24

**Rows and columns.** Long prompts (3,584 + 512 = 4,096 tokens per request):

| batch | wall_clock_s | reported_tok_s | preempted_seqs | kv_cache_util | ttft_ms_p50 |
|---|---|---|---|---|---|
| 24 | 61.16 | 1607.4 | 0 | 0.93 | 500.5 |
| 32 | 94.71 | 1384.0 | 7 | 0.97 | 636.9 |
| 48 | 151.41 | 1298.5 | 23 | 0.97 | 955.4 |

**Mechanism.** Only 25 full-length requests fit in KV memory (B1). Above that, the vLLM
scheduler preempts requests; in vLLM V1 preemption is by **recomputation** (the KV of the
preempted request is dropped and its prefill is redone later), so GPU time goes to work
already done. KV use pins at 0.97, wall time jumps 61 s -> 95 s -> 151 s for 1.3x and 2x the
requests, and time to first token rises. Throughput falls instead of rising.

**Fix: cap concurrency at 24** (`max_num_seqs=24`), so requests queue instead of being
preempted. Identical requests finish together, so a cap runs the batch in waves; each wave
time is the measured row of that size:

| batch | measured wall | waves | predicted wall | goodput now | goodput capped | change |
|---|---|---|---|---|---|---|
| 32 | 94.71 s | 24 + 8 | 97.46 s | 173.0 | 168.1 | **-2.8%** |
| 48 | 151.41 s | 24 + 24 | 122.32 s | 162.3 | 200.9 | **+23.8%** |

The cap helps a lot when the overload is large (48) but slightly hurts at 32: the second
wave of 8 leaves the GPU mostly idle, which costs more than recomputing 7 requests. So the
cap is the right default for sustained overload; for short bursts just above 25 it is not.

**Why 24 and not another cap.** `capacity.py` tries every cap whose waves all have a measured
row. For batch 48: cap 8 -30.5%, cap 16 +1.0%, cap 24 +23.8%, cap 32 +4.7% (32 still
preempts in its first wave). For batch 32 every cap loses (best: 24, -2.8%). So 24 is the
best cap the log can test: the largest batch that runs with no preemption, since 25 fit.
(Not measured here: an FP8 KV cache would halve bytes per token and fit ~51 sequences.)

## B3. The misread column and the real number

**Misread column: `reported_tok_s`.** It equals batch x (prompt + gen) / wall_clock in every
row (e.g. batch 24 long: 24 x 4,096 / 61.16 = 1607.3 vs 1607.4), so it counts prompt tokens
*read* plus tokens *generated*. Users only receive generated tokens (goodput).

**Goodput, batch 24, long prompts, two independent ways:**

1. requests x gen_len / wall_clock = 24 x 512 / 61.16 s = **200.9 tok/s**
2. latency columns only (no wall clock, no counter): prefill 24 prompts at ttft_p50 each, then
   511 decode steps at itl_p50: 24 x 0.5005 s + 511 x 0.09607 s = 61.10 s ->
   24 x 512 / 61.10 = **201.1 tok/s**

(Not a third check, just method 1 rearranged: the counter x 512/4,096 = 1607.4 x 0.125 = 200.9.)

**What the report should have said.**

- At batch 16, long prompts deliver **164** generated tok/s vs **294** for short prompts:
  long prompts are slower for users, not faster. 1311 vs 883 counts prompt tokens read.
- The best observed number is not ~1600: the log has 2267.3 reported (755.7 goodput) at batch
  64 with short prompts.
- Batch 48 is already in the log: 1298.5 reported, **162.3 goodput**, not ~3200. Throughput
  does not scale linearly; above 25 long requests it falls (B2).

**Data check.** `e2e_ms_p95` is longer than the whole run's `wall_clock_s` in 12 of 13 rows
(e.g. batch 1: 12.9 s vs 10.9 s). All requests start together, so none can outlast the run:
the latency columns and the wall clock were probably measured differently. I treat the
latency columns as approximate (method 2 above still agrees within 0.1%).

**The advice to "pack more context per request" is backwards.** What limits concurrency is
memory per request (B1): a 4,096-token request needs ~470 MB, so 25 fit; a 768-token one
needs 768 x 114,688 B = ~88 MB. More context per request means fewer requests at once. If clients share
context (the same system prompt or document), vLLM's prefix caching stores it once for all
of them; otherwise, retrieve only the relevant parts. (Not measured: the log doesn't say
whether its prompts share a prefix.)

## B4. One counter that would confirm B2

**`vllm:num_preemptions`** (the name in [vLLM's metrics docs](https://docs.vllm.ai/en/latest/usage/metrics.html); it is a Prometheus counter, so a
scrape may show it with the standard `_total` suffix), read before and after each run.

**Expected:** 0 for every run up to batch 24; at least 7 at batch 32 and at least 23 at
batch 48 (a sequence can be preempted more than once, so the counter can exceed
`preempted_seqs`). Supporting gauge: `vllm:kv_cache_usage_perc` at about 0.97 during the
batch 32 and 48 runs. If preemptions stayed at 0 while throughput fell, B2 would be wrong.