#!/usr/bin/env python3
"""
pair_check.py -- compare English and Hindi only on lines that mean the same thing.

The intern treated line N in both files as a translation pair. I read both
files and recorded which lines really match in data/alignment.csv
(eng_line, hin_line, match = full / close / partial).

Usage:
    python pair_check.py --tokenizer gpt2
    python pair_check.py --tokenizer gpt2 --match full,close
"""

import argparse
import csv
import unicodedata

from fertility_audit import load_tokenizer


def read_numbered(path):
    # keep real line numbers, since alignment.csv refers to them
    with open(path, encoding="utf-8") as f:
        return {i: unicodedata.normalize("NFC", line.strip())
                for i, line in enumerate(f, 1) if line.strip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eng", default="data/eng_sample.txt")
    ap.add_argument("--hin", default="data/hin_sample.txt")
    ap.add_argument("--pairs", default="data/alignment.csv")
    ap.add_argument("--tokenizer", default="gpt2")
    ap.add_argument("--match", default="full",
                    help="which match types to use, e.g. full or full,close")
    args = ap.parse_args()

    encode = load_tokenizer(args.tokenizer)
    eng, hin = read_numbered(args.eng), read_numbered(args.hin)
    keep = set(args.match.split(","))

    with open(args.pairs, encoding="utf-8") as f:
        pairs = [r for r in csv.DictReader(f) if r["match"] in keep]

    # text as typed: no lowercasing, words counted with split()
    totals = {"eng_tok": 0, "hin_tok": 0, "eng_words": 0, "hin_words": 0}
    print(f"tokenizer: {args.tokenizer} | match types: {args.match} | pairs: {len(pairs)}")
    print(f"{'eng':>4}{'hin':>4}{'eng tok':>9}{'hin tok':>9}{'eng words':>11}{'hin words':>11}")
    for p in pairs:
        e, h = eng[int(p["eng_line"])], hin[int(p["hin_line"])]
        et, ht = len(encode(e)), len(encode(h))
        ew, hw = len(e.split()), len(h.split())
        totals["eng_tok"] += et
        totals["hin_tok"] += ht
        totals["eng_words"] += ew
        totals["hin_words"] += hw
        print(f"{p['eng_line']:>4}{p['hin_line']:>4}{et:>9}{ht:>9}{ew:>11}{hw:>11}")

    t = totals
    # same meaning on both sides, so total tokens can be compared directly
    per_sentence = t["hin_tok"] / t["eng_tok"]
    # the intern's measure, on the same matched pairs
    per_word = (t["hin_tok"] / t["hin_words"]) / (t["eng_tok"] / t["eng_words"])
    print()
    print(f"totals: eng {t['eng_tok']} tok / {t['eng_words']} words | "
          f"hin {t['hin_tok']} tok / {t['hin_words']} words")
    print(f"hin/eng tokens for the same sentences: {per_sentence:.4f}x")
    print(f"hin/eng tokens per word (fertility):   {per_word:.4f}x")


if __name__ == "__main__":
    main()