#!/usr/bin/env python3
"""
capacity.py -- Part B: KV-cache capacity, the throughput anomaly, and goodput.

Every input comes from the two starter-kit files (model_spec.md and bench_log.csv),
so nothing about the model or the GPU is typed in by hand.

Usage:
    python capacity.py --spec <starter_kit>/bench/model_spec.md \
                       --log  <starter_kit>/bench/bench_log.csv
"""

import argparse
import csv
import math
import re

BYTES = {"fp32": 4, "fp16": 2, "bf16": 2, "fp8": 1, "int8": 1}


def read_spec(path):
    # model_spec.md is markdown tables of "| property | value |"
    spec = {}
    for line in open(path, encoding="utf-8"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 2 and cells[0] not in ("property", "---"):
            spec[cells[0].strip("`")] = cells[1]
    return spec


def num(text):
    # first number in a cell, e.g. "1× NVIDIA L4 (24 GB)" -> 24 needs the GB part
    return float(re.findall(r"[\d.]+", text)[0])


def gpu_gb(text):
    # "1× NVIDIA L4 (24 GB)": the memory is the number right before "GB"
    return float(re.search(r"([\d.]+)\s*GB", text).group(1))


def read_log(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({k: float(v) for k, v in r.items()})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--cap", type=int, default=24,
                    help="max concurrent sequences for the B2 fix (default 24)")
    args = ap.parse_args()

    s = read_spec(args.spec)
    rows = read_log(args.log)
    # the log has two prompt lengths; read them instead of typing 512 and 3584
    short_p = min(r["prompt_len"] for r in rows)
    long_p = max(r["prompt_len"] for r in rows)

    layers = int(num(s["layers"]))
    q_heads = int(num(s["attention heads (Q)"]))
    kv_heads = int(num(s["KV heads (GQA)"]))
    head_dim = int(num(s["head_dim"]))
    params = num(s["parameters"]) * 1e9
    w_bytes = BYTES[s["weights precision"]]
    kv_bytes = BYTES[s["KV cache precision"]]
    gpu = gpu_gb(s["GPU"]) * 1e9  # the spec says GB; we check this reading against the log below
    util = num(s["gpu_memory_utilization"])
    overhead = num(s["non-KV runtime overhead (activations, CUDA graphs, etc.)"]) * 1e9
    max_len = int(num(s["max_model_len"]))

    # ---------------- B1: KV cache per token and how many sequences fit
    print("## B1: KV-cache capacity\n")
    # K and V, for every layer, for every KV head (not Q head: GQA shares K/V)
    kv_per_token = 2 * layers * kv_heads * head_dim * kv_bytes
    weights = params * w_bytes
    pool = gpu * util - weights - overhead
    per_seq = max_len * kv_per_token
    fit = pool / per_seq
    # a code block, so GitHub keeps these lines apart instead of joining them into one paragraph
    print("```")
    print(f"KV bytes/token = 2 x {layers} layers x {kv_heads} KV heads x {head_dim} x {kv_bytes} B"
          f" = {kv_per_token:,} B ({kv_per_token / 1024:.0f} KiB)")
    print(f"weights        = {params / 1e9:.1f}B params x {w_bytes} B = {weights / 1e9:.2f} GB")
    print(f"KV pool        = {gpu / 1e9:.0f} GB x {util} - {weights / 1e9:.2f} GB weights"
          f" - {overhead / 1e9:.1f} GB overhead = {pool / 1e9:.2f} GB")
    print(f"one {max_len}-token sequence = {per_seq / 1e6:.1f} MB")
    print(f"sequences that fit = {pool / 1e9:.2f} GB / {per_seq / 1e6:.1f} MB"
          f" = {fit:.2f} -> {math.floor(fit)} at full length\n")

    # common mistakes, shown so the right answer can be told apart from them
    wrong_q = pool / (max_len * 2 * layers * q_heads * head_dim * kv_bytes)
    gib = gpu / 1e9 * 2**30  # same number on the label, read as GiB
    fit_gib = (gib * util - weights - overhead) / per_seq
    print(f"check: using {q_heads} Q heads instead of {kv_heads} KV heads -> {wrong_q:.1f} fit (3x too few)")
    print(f"check: reading {gpu / 1e9:g} GB as GiB -> {fit_gib:.1f} fit")
    print("```\n")

    # reconcile with the log: predicted KV utilisation and preemptions per row
    print("Reconciliation with bench_log.csv (predicted from the numbers above):\n")
    print("| batch | prompt+gen | KV needed / pool | logged kv_cache_util "
          "| predicted preempted | logged preempted_seqs |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        n, length = int(r["batch_size"]), int(r["prompt_len"] + r["gen_len"])
        need = n * length * kv_per_token / pool
        can = math.floor(pool / (length * kv_per_token))
        print(f"| {n} | {length} | {need:.2f} | {r['kv_cache_util']:.2f} "
              f"| {max(0, n - can)} | {int(r['preempted_seqs'])} |")
    print()

    # ---------------- B3: what reported_tok_s actually counts
    print("## B3: reported_tok_s vs goodput\n")
    print("| batch | prompt | reported_tok_s | N x (prompt+gen) / wall | goodput N x gen / wall |")
    print("|---|---|---|---|---|")
    for r in rows:
        n, p, g, w = r["batch_size"], r["prompt_len"], r["gen_len"], r["wall_clock_s"]
        print(f"| {int(n)} | {int(p)} | {r['reported_tok_s']:.1f} | {n * (p + g) / w:.1f} "
              f"| {n * g / w:.1f} |")
    print()

    long24 = next(r for r in rows if r["batch_size"] == 24 and r["prompt_len"] == long_p)
    n, p, g = long24["batch_size"], long24["prompt_len"], long24["gen_len"]
    way1 = n * g / long24["wall_clock_s"]
    # second way uses only the latency columns, not the wall clock or the counter:
    # prefill all N prompts, then (gen-1) decode steps that each emit N tokens
    t_lat = n * long24["ttft_ms_p50"] / 1e3 + (g - 1) * long24["itl_ms_p50"] / 1e3
    way2 = n * g / t_lat
    print("```")
    print(f"batch 24, long prompts:")
    print(f"  way 1 (requests x gen_len / wall_clock) = {n:.0f} x {g:.0f} / {long24['wall_clock_s']} s"
          f" = {way1:.1f} tok/s")
    print(f"  way 2 (latency columns only) = {n:.0f} x {g:.0f} / ({n:.0f} x {long24['ttft_ms_p50']} ms"
          f" + {g - 1:.0f} x {long24['itl_ms_p50']} ms = {t_lat:.2f} s) = {way2:.1f} tok/s")
    print(f"  the counter: {long24['reported_tok_s']} x {g:.0f}/{p + g:.0f} = "
          f"{long24['reported_tok_s'] * g / (p + g):.1f} tok/s\n")

    short16 = next(r for r in rows if r["batch_size"] == 16 and r["prompt_len"] == short_p)
    long16 = next(r for r in rows if r["batch_size"] == 16 and r["prompt_len"] == long_p)
    for name, r in (("short", short16), ("long", long16)):
        print(f"batch 16 {name}: reported {r['reported_tok_s']} tok/s, goodput "
              f"{r['batch_size'] * r['gen_len'] / r['wall_clock_s']:.1f} tok/s")
    best = max(rows, key=lambda r: r["reported_tok_s"])
    print(f"highest reported_tok_s in the log: {best['reported_tok_s']} "
          f"(batch {best['batch_size']:.0f}, prompt {best['prompt_len']:.0f})")
    b48 = next(r for r in rows if r["batch_size"] == 48)
    print(f"batch 48 is already in the log: reported {b48['reported_tok_s']}, goodput "
          f"{b48['batch_size'] * b48['gen_len'] / b48['wall_clock_s']:.1f} tok/s\n")

    late = [r for r in rows if r["e2e_ms_p95"] / 1e3 > r["wall_clock_s"]]
    print(f"data check: e2e_ms_p95 is longer than the whole run's wall_clock_s in "
          f"{len(late)} of {len(rows)} rows (a request cannot outlast the run it is in)")
    print("```\n")

    # ---------------- B2: the fix -- cap concurrency so nothing is preempted
    print(f"## B2: predicted effect of capping concurrency at {args.cap}\n")
    print("Identical requests finish together, so a cap of C runs the batch in waves:")
    print("full waves of C, then one smaller wave. Each wave's time is read from the")
    print("measured row with that batch size (no extrapolation).\n")
    long_rows = {int(r["batch_size"]): r for r in rows if r["prompt_len"] == long_p}
    print("| batch | measured wall (s) | waves | predicted wall (s) | goodput now | goodput capped | change |")
    print("|---|---|---|---|---|---|---|")
    # every long-prompt batch bigger than the cap is one the cap would change
    for b in sorted(k for k in long_rows if k > args.cap):
        r = long_rows[b]
        waves = [args.cap] * (b // args.cap) + ([b % args.cap] if b % args.cap else [])
        if any(w not in long_rows for w in waves):
            print(f"| {b} | - | {waves} | no measured row for a wave size | | | |")
            continue
        t = sum(long_rows[w]["wall_clock_s"] for w in waves)
        now, capped = b * r["gen_len"] / r["wall_clock_s"], b * r["gen_len"] / t
        print(f"| {b} | {r['wall_clock_s']} | {'+'.join(map(str, waves))} | {t:.2f} "
              f"| {now:.1f} | {capped:.1f} | {(capped / now - 1) * 100:+.1f}% |")

    # is 24 the right cap, or just the first one I tried? try every cap the log can predict
    print("\n## B2: which cap? every cap whose waves all have a measured row\n")
    print("| batch | cap | waves | predicted wall (s) | goodput | vs no cap |")
    print("|---|---|---|---|---|---|")
    for b in sorted(k for k in long_rows if k > args.cap):
        now = b * long_rows[b]["gen_len"] / long_rows[b]["wall_clock_s"]
        for c in sorted(k for k in long_rows if k < b):
            waves = [c] * (b // c) + ([b % c] if b % c else [])
            if any(w not in long_rows for w in waves):
                continue
            t = sum(long_rows[w]["wall_clock_s"] for w in waves)
            g = b * long_rows[b]["gen_len"] / t
            print(f"| {b} | {c} | {'+'.join(map(str, waves))} | {t:.2f} | {g:.1f} "
                  f"| {(g / now - 1) * 100:+.1f}% |")


if __name__ == "__main__":
    main()