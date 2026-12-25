#!/usr/bin/env python3
"""
cost_model.py -- A3/A4: turn "X times more tokens" into GPU cost per request.

Token parity alone is not cost. On the GPU a request pays for:
  prefill  -- reading the prompt; measured cost per prompt token (ttft_ms_p50 / prompt_len)
  decode   -- one step per output token; each step re-reads the weights plus every
              KV entry in the batch, so it gets slower as requests get longer
and longer requests mean fewer fit in KV memory at once (B1).

The two constants (prefill time per token, effective decode bandwidth) are fitted on
the bench_log.csv rows without preemption, and checked by fitting on one half of the
log and predicting the other half.

Token parity per language comes from A3 (results/a3_<corpus>_counts.csv): total tokens
for the same sentences / English total.

Usage:
    python cost_model.py --counts results/a3_in22conv_counts.csv \
        --spec ../../starter_kit/bench/model_spec.md --log ../../starter_kit/bench/bench_log.csv
"""

import argparse
import csv
import math
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "partB"))
from capacity import BYTES, gpu_gb, num, read_log, read_spec  # noqa: E402

# Request shapes, in English tokens. These are ASSUMPTIONS, not measurements:
# a real assistant request = fixed system prompt + the user's text + the reply.
# name: (system prompt, user text, reply, reply is in the user's language?)
SHAPES = {
    "chat": (300, 60, 200, True),           # English system prompt, short question, reply in user's language
    "chat_reply_en": (300, 60, 200, False),  # same question, reply kept in English
    "long_input": (300, 1500, 300, True),    # user pastes a long text or long chat history
}


def fit(rows, kv_per_token, weights):
    """Prefill seconds per prompt token, and effective decode bandwidth (bytes/s)."""
    a = statistics.median(r["ttft_ms_p50"] / 1e3 / r["prompt_len"] for r in rows)
    # each decode step reads the weights + the KV of every sequence (average length P + G/2)
    bw = statistics.median(
        (weights + r["batch_size"] * (r["prompt_len"] + r["gen_len"] / 2) * kv_per_token)
        / (r["itl_ms_p50"] / 1e3) for r in rows)
    return a, bw


def wall(n, p, g, a, bw, kv_per_token, weights):
    itl = (weights + n * (p + g / 2) * kv_per_token) / bw
    return n * p * a + (g - 1) * itl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--counts", required=True, help="results/a3_<corpus>_counts.csv")
    ap.add_argument("--spec", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--max-batch", type=int, default=64,
                    help="largest batch to assume (64 = largest measured in the log)")
    ap.add_argument("--out", default="results")
    args = ap.parse_args()

    s = read_spec(args.spec)
    kv_per_token = (2 * int(num(s["layers"])) * int(num(s["KV heads (GQA)"]))
                    * int(num(s["head_dim"])) * BYTES[s["KV cache precision"]])
    weights = num(s["parameters"]) * 1e9 * BYTES[s["weights precision"]]
    pool = (gpu_gb(s["GPU"]) * 1e9 * num(s["gpu_memory_utilization"]) - weights
            - num(s["non-KV runtime overhead (activations, CUDA graphs, etc.)"]) * 1e9)
    max_len = int(num(s["max_model_len"]))

    # ---- fit the two constants, and check them on rows they were not fitted on
    clean = [r for r in read_log(args.log) if r["preempted_seqs"] == 0]
    lines = ["# GPU cost per request\n", "## Cost model check\n",
             "| fitted on | predicting | batch | measured wall (s) | predicted (s) | error |",
             "|---|---|---|---|---|---|"]
    short_p = min(r["prompt_len"] for r in clean)  # read from the log, not typed in
    short = [r for r in clean if r["prompt_len"] == short_p]
    long_ = [r for r in clean if r["prompt_len"] != short_p]
    for name_fit, fit_rows, name_test, test_rows in (("short prompts", short, "long", long_),
                                                     ("long prompts", long_, "short", short)):
        a, bw = fit(fit_rows, kv_per_token, weights)
        for r in test_rows:
            pred = wall(r["batch_size"], r["prompt_len"], r["gen_len"], a, bw, kv_per_token, weights)
            lines.append(f"| {name_fit} | {name_test} | {int(r['batch_size'])} | {r['wall_clock_s']} "
                         f"| {pred:.2f} | {(pred / r['wall_clock_s'] - 1) * 100:+.1f}% |")
    a, bw = fit(clean, kv_per_token, weights)
    lines.append(f"\nFitted on all {len(clean)} clean rows: prefill {a * 1e3:.4f} ms per prompt token, "
                 f"effective decode bandwidth {bw / 1e9:.0f} GB/s.\n")

    # ---- token parity per tokenizer and language, from the A3 counts
    totals = {}
    with open(args.counts, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = (r["tokenizer"], r["lang"])
            totals[key] = totals.get(key, 0) + int(r["tokens"])
    tokenizers = list(dict.fromkeys(t for t, _ in totals))
    langs = list(dict.fromkeys(l for _, l in totals))
    base = langs[0]

    lines.append("## Cost per request vs English\n")
    lines.append("Shapes (English tokens; assumptions): " + "; ".join(
        f"**{k}** = system {v[0]} + user {v[1]} + reply {v[2]}"
        f"{' (reply in user language)' if v[3] else ' (reply in English)'}" for k, v in SHAPES.items()))
    lines.append("System prompt stays in English. Concurrency = as many as fit in KV memory, "
                 f"at most {args.max_batch}.\n")
    lines.append("| shape | tokenizer | lang | token parity | prompt | reply | fits 4096? "
                 "| concurrent | GPU-s / request | cost vs English |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for shape, (sys_t, user_t, reply_t, reply_local) in SHAPES.items():
        for tok in tokenizers:
            base_cost = None
            for lang in langs:
                parity = totals[(tok, lang)] / totals[(tok, base)]
                p = round(sys_t + user_t * parity)
                g = round(reply_t * parity) if reply_local else reply_t
                if p + g > max_len:
                    lines.append(f"| {shape} | {tok} | {lang} | {parity:.2f}x | {p} | {g} "
                                 f"| **no ({p + g})** | - | - | - |")
                    continue
                n = min(args.max_batch, math.floor(pool / ((p + g) * kv_per_token)))
                cost = wall(n, p, g, a, bw, kv_per_token, weights) / n
                base_cost = cost if lang == base else base_cost
                rel = f"{cost / base_cost:.2f}x" if base_cost else "-"
                lines.append(f"| {shape} | {tok} | {lang} | {parity:.2f}x | {p} | {g} | yes "
                             f"| {n} | {cost:.3f} | {rel} |")

    out = pathlib.Path(args.out)
    out.mkdir(exist_ok=True)
    corpus = pathlib.Path(args.counts).stem.replace("a3_", "").replace("_counts", "")
    path = out / f"cost_{corpus}.md"
    md = "\n".join(lines) + "\n"
    path.write_text(md, encoding="utf-8")
    print(md)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
