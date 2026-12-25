#!/usr/bin/env python3
"""
budget.py -- Part C: the back-of-envelope numbers for the memo, computed instead of typed.

Plan being costed: a big open teacher model on the A100 writes casual versions of today's
replies; they train one small rewriter (shared base + one adapter per language); a judge from
a different model family scores all 6 languages, and the human reviewer (Hindi + Kannada)
measures how far that judge can be trusted.

Everything marked ASSUMPTION is a flag you can change. L4 speeds come from bench_log.csv;
A100 speeds are the A100 spec-sheet numbers scaled by the efficiency measured on the L4.

Usage (from partC):
    python budget.py --spec ../../starter_kit/bench/model_spec.md --log ../../starter_kit/bench/bench_log.csv \
        --tokenizer hf:HuggingFaceTB/SmolLM3-3B --tokenizer hf:sarvamai/sarvam-m:fix_mistral_regex
"""

import argparse
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "partB"))
sys.path.insert(0, str(HERE.parent / "partA"))
from capacity import BYTES, gpu_gb, num, read_log, read_spec  # noqa: E402
from cost_model import fit  # noqa: E402
from fertility_audit import load_tokenizer  # noqa: E402

STYLE = ("Use everyday, respectful language, like a helpful friend. Keep every fact, number, "
         "date, status and negation exactly as in the facts given. Never add promises or actions.")


def binom_tail(k, n, p=0.5):
    # chance of k or more wins out of n if the new reply were really no better (p = 0.5)
    return sum(math.comb(n, i) * p**i * (1 - p)**(n - i) for i in range(k, n + 1))


def wilson(k, n, z=1.96):
    phat = k / n
    centre = (phat + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--tokenizer", action="append", default=[])
    # ASSUMPTIONS: the human reviewer (Hindi + Kannada only)
    ap.add_argument("--hours-per-week", type=float, default=10)
    ap.add_argument("--weeks", type=int, default=3)
    ap.add_argument("--human-langs", type=int, default=2)
    ap.add_argument("--sec-per-judgement", type=float, default=90)
    ap.add_argument("--day1", type=int, default=20, help="day-1 pairs per language")
    ap.add_argument("--calib", type=int, default=100, help="pairs per language the human and the judge both score")
    ap.add_argument("--dev", type=int, default=40, help="dev comparisons per language")
    ap.add_argument("--test", type=int, default=200, help="held-out test comparisons per language")
    ap.add_argument("--repeats", type=int, default=20, help="repeated items, to check the human agrees with themself")
    ap.add_argument("--calibration-hours", type=float, default=1)
    ap.add_argument("--tie-rate", type=float, default=0.2)
    # ASSUMPTIONS: data, models, GPUs
    ap.add_argument("--langs", type=int, default=6)
    ap.add_argument("--pairs-per-lang", type=int, default=2000, help="teacher rewrites per language")
    ap.add_argument("--reply-tokens", type=int, default=512, help="reply length cap")
    ap.add_argument("--teacher-params", type=float, default=23.6, help="billions; Sarvam-M")
    ap.add_argument("--judge-params", type=float, default=27, help="billions; a different model family")
    ap.add_argument("--rewriter-params", type=float, default=1.0, help="billions; the task allows up to 1B")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--a100-bw", type=float, default=2.0e12, help="A100 80GB memory bandwidth, spec sheet (B/s)")
    ap.add_argument("--a100-flops", type=float, default=312e12, help="A100 bf16 dense compute, spec sheet")
    ap.add_argument("--train-util", type=float, default=0.3, help="share of peak compute training reaches")
    # success / kill thresholds
    ap.add_argument("--win", type=int, default=120, help="wins needed out of --test")
    ap.add_argument("--kill-win", type=int, default=20, help="at or below this many wins out of --dev: stop")
    ap.add_argument("--agree", type=float, default=0.8, help="judge must match the human on this share of pairs")
    args = ap.parse_args()

    print("## Part C budget (ASSUMPTIONS are flags; change them and re-run)\n")

    # ---- 1. the human: still the scarcest resource, so count every judgement
    per_lang = args.day1 + args.calib + args.dev + args.test + args.repeats
    judgements = args.human_langs * per_lang
    hours_avail = args.hours_per_week * args.weeks
    for sec in (args.sec_per_judgement, 120):
        need = judgements * sec / 3600 + args.calibration_hours
        print(f"human: {args.human_langs} langs x ({args.day1} day-1 + {args.calib} judge-calibration + "
              f"{args.dev} dev + {args.test} test + {args.repeats} repeats) = {judgements} judgements "
              f"x {sec:.0f} s + {args.calibration_hours:.0f} h calibration = {need:.1f} of {hours_avail:.0f} h")
    week1 = args.human_langs * (args.day1 + args.calib)
    later = args.human_langs * (args.dev + args.test + args.repeats)
    print(f"  week 1: {week1} judgements ({week1 * args.sec_per_judgement / 3600 + args.calibration_hours:.1f} h); "
          f"weeks 2-3: {later} ({later * args.sec_per_judgement / 3600 / 2:.1f} h/week)")
    pairs = args.human_langs * (args.day1 + args.calib + args.dev + args.test) * (1 - args.tie_rate)
    print(f"  human-checked preference pairs left over for later DPO (non-ties): ~{pairs:.0f}\n")

    # ---- 2. how far can the judge be trusted? measured on the human's two languages only
    k_cal = round(args.human_langs * args.calib * (1 - args.tie_rate))
    lo, hi = wilson(round(args.agree * k_cal), k_cal)
    print(f"judge check: {k_cal} non-tie pairs scored by both; {args.agree:.0%} agreement would be "
          f"known to within {lo:.0%}-{hi:.0%}")
    print("  bias: (judge's casual-win rate - human's) on the same pairs; the bar for the other "
          f"{args.langs - args.human_langs} languages rises by that gap\n")

    # ---- 3. A100 time: L4 efficiency measured in bench_log.csv, applied to A100 peaks
    s = read_spec(args.spec)
    kv_tok = (2 * int(num(s["layers"])) * int(num(s["KV heads (GQA)"]))
              * int(num(s["head_dim"])) * BYTES[s["KV cache precision"]])
    weights = num(s["parameters"]) * 1e9 * BYTES[s["weights precision"]]
    clean = [r for r in read_log(args.log) if r["preempted_seqs"] == 0]
    a, bw = fit(clean, kv_tok, weights)
    decode_eff = bw / (num(s["memory bandwidth (peak)"]) * 1e9)
    prefill_eff = (2 * num(s["parameters"]) * 1e9 / a) / (num(s["fp16 dense compute (peak)"]) * 1e12)
    print(f"measured on the L4: decode reaches {decode_eff:.0%} of peak bandwidth, "
          f"prefill {prefill_eff:.0%} of peak compute")

    def decode_s(params_b, tokens):
        # one token at a time, batch 1: every step reads all the weights (the slow case)
        return tokens * params_b * 1e9 * 2 / (args.a100_bw * decode_eff)

    def prefill_s(params_b, tokens):
        return tokens * 2 * params_b * 1e9 / (args.a100_flops * prefill_eff)

    rewrites = args.langs * args.pairs_per_lang
    teacher_in = args.reply_tokens + 100  # today's reply + a short instruction
    t_teacher = rewrites * (prefill_s(args.teacher_params, teacher_in)
                            + decode_s(args.teacher_params, args.reply_tokens - 1)) / 3600
    judged = (args.human_langs * args.calib + args.langs * (args.dev + args.test)) * 2  # both orders
    judge_in = 2 * args.reply_tokens + 200  # two replies + the rubric
    t_judge = judged * (prefill_s(args.judge_params, judge_in) + decode_s(args.judge_params, 8)) / 3600
    train_tokens = rewrites * (args.reply_tokens + args.reply_tokens) * args.epochs
    t_train = 6 * args.rewriter_params * 1e9 * train_tokens / (args.a100_flops * args.train_util) / 3600
    total = t_teacher + t_judge + t_train
    print(f"teacher: {rewrites} rewrites ({args.langs} langs x {args.pairs_per_lang}), "
          f"{args.teacher_params:g}B, batch 1: {t_teacher:.1f} A100-hours (upper bound: batching shares the weight reads)")
    print(f"judge: {judged} judgements (both orders), {args.judge_params:g}B: {t_judge:.1f} A100-hours")
    print(f"rewriter training: {train_tokens / 1e6:.1f}M tokens ({args.epochs} epochs), "
          f"{args.rewriter_params:g}B at {args.train_util:.0%} of peak: {t_train:.1f} A100-hours")
    print(f"total: {total:.1f} of {14 * 24} A100-hours\n")

    # ---- 4. what the rewriter costs when serving on the L4 (option b)
    pool = (gpu_gb(s["GPU"]) * 1e9 * num(s["gpu_memory_utilization"]) - weights
            - num(s["non-KV runtime overhead (activations, CUDA graphs, etc.)"]) * 1e9)
    per_seq = int(num(s["max_model_len"])) * kv_tok
    print("serving the rewriter on the same L4 (its weights only; adapters are small next to them):")
    for size in (0, 0.6, 1.0):
        left = pool - size * 1e9 * 2
        extra = 0 if size == 0 else (args.reply_tokens * a * size / num(s["parameters"])
                                     + (args.reply_tokens - 1) * size * 1e9 * 2 / bw)
        print(f"  rewriter {size:.1f}B: {math.floor(left / per_seq)} full-length requests fit; "
              f"adds up to {extra:.1f} s per {args.reply_tokens}-token reply (batch 1, measured L4 speed)")
    print()

    # ---- 5. prompting baseline: what the style instruction costs per request
    for spec in args.tokenizer:
        n = len(load_tokenizer(spec)(STYLE))
        print(f"prompting baseline: style instruction is {n} tokens with {spec}")
    if args.tokenizer:
        print()

    # ---- 6. is the success bar more than luck?
    lo, hi = wilson(args.win, args.test)
    print(f"success bar: {args.win}/{args.test} wins = {args.win / args.test:.0%}, "
          f"95% interval {lo:.1%}-{hi:.1%}, chance of this if no better than baseline: "
          f"{binom_tail(args.win, args.test):.4f}")
    print(f"kill bar: {args.kill_win}/{args.dev} wins or fewer on fresh dev cases "
          f"(= {args.kill_win / args.dev:.0%}, no better than a coin flip)")


if __name__ == "__main__":
    main()