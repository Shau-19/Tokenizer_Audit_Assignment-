#!/usr/bin/env python3
"""
analyze_corpus.py -- A3: token cost of the same sentence across languages.

For every tokenizer, counts tokens on each aligned row (text as typed: no lowercasing,
no special tokens) and compares each language with English using four denominators:

    per sentence   tokens for the same meaning        <- holds the content constant
    per word       the intern's fertility (split())
    per grapheme   letters as a reader sees them
    per byte       UTF-8 storage size

95% confidence intervals come from a paired bootstrap over rows: each resample
picks the same rows in every language, so the comparison stays like-for-like.

Usage:
    python analyze_corpus.py --corpus-dir data/corpus/in22conv \
        --tokenizer gpt2 --tokenizer o200k_base --tokenizer hf:HuggingFaceTB/SmolLM3-3B

Writes results/a3_<corpus>_counts.csv (one row per sentence x language x tokenizer)
and results/a3_<corpus>_summary.md.
"""

import argparse
import csv
import pathlib

import numpy as np
import regex

from fertility_audit import load_tokenizer


def read(corpus_dir, lang):
    path = pathlib.Path(corpus_dir) / f"{lang}.txt"
    return path.read_text(encoding="utf-8").split("\n")[:-1]


def ci(values):
    lo, hi = np.percentile(values, [2.5, 97.5])
    return lo, hi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus-dir", required=True)
    ap.add_argument("--langs", nargs="+", default=["eng", "hin", "kan", "tam", "tel"])
    ap.add_argument("--tokenizer", action="append", required=True)
    ap.add_argument("--boot", type=int, default=2000, help="bootstrap resamples")
    # the bootstrap is the one random step in Part A, so here the seed matters
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="results")
    args = ap.parse_args()

    corpus = pathlib.Path(args.corpus_dir).name
    text = {lang: read(args.corpus_dir, lang) for lang in args.langs}
    n = len(text[args.langs[0]])
    assert all(len(t) == n for t in text.values()), "corpus files are not aligned"

    # denominators that don't depend on the tokenizer
    words = {l: np.array([len(s.split()) for s in text[l]]) for l in args.langs}
    graphemes = {l: np.array([len(regex.findall(r"\X", s)) for s in text[l]]) for l in args.langs}
    nbytes = {l: np.array([len(s.encode("utf-8")) for s in text[l]]) for l in args.langs}

    rng = np.random.default_rng(args.seed)
    idx = rng.integers(0, n, size=(args.boot, n))  # same resampled rows for every language

    out = pathlib.Path(args.out)
    out.mkdir(exist_ok=True)
    counts_path = out / f"a3_{corpus}_counts.csv"
    summary = [f"# A3 results: {corpus} ({n} aligned sentences)\n",
               f"Bootstrap: {args.boot} paired resamples of rows, seed {args.seed}.",
               "Ratios are language / English; per sentence = tokens for the same meaning.\n"]

    with open(counts_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tokenizer", "lang", "row", "tokens", "words", "graphemes", "bytes"])
        for spec in args.tokenizer:
            encode = load_tokenizer(spec)
            tokens = {l: np.array([len(encode(s)) for s in text[l]]) for l in args.langs}
            for l in args.langs:
                for i in range(n):
                    w.writerow([spec, l, i, tokens[l][i], words[l][i], graphemes[l][i], nbytes[l][i]])

            eng = args.langs[0]
            te = tokens[eng]
            summary.append(f"## {spec}\n")
            summary.append(f"English: {te.sum() / n:.2f} tokens/sentence, "
                           f"{te.sum() / words[eng].sum():.3f} tokens/word\n")
            summary.append("| lang | tokens/sentence | per sentence [95% CI] | per word [95% CI] "
                           "| per grapheme | per byte |")
            summary.append("|---|---|---|---|---|---|")
            for l in args.langs[1:]:
                tl = tokens[l]
                per_sent = tl.sum() / te.sum()
                boot_sent = tl[idx].sum(1) / te[idx].sum(1)
                per_word = (tl.sum() / words[l].sum()) / (te.sum() / words[eng].sum())
                boot_word = ((tl[idx].sum(1) / words[l][idx].sum(1))
                             / (te[idx].sum(1) / words[eng][idx].sum(1)))
                per_graph = (tl.sum() / graphemes[l].sum()) / (te.sum() / graphemes[eng].sum())
                per_byte = (tl.sum() / nbytes[l].sum()) / (te.sum() / nbytes[eng].sum())
                s_lo, s_hi = ci(boot_sent)
                w_lo, w_hi = ci(boot_word)
                summary.append(f"| {l} | {tl.sum() / n:.2f} | {per_sent:.2f}x [{s_lo:.2f}, {s_hi:.2f}] "
                               f"| {per_word:.2f}x [{w_lo:.2f}, {w_hi:.2f}] "
                               f"| {per_graph:.2f}x | {per_byte:.2f}x |")
            summary.append("")
            print(f"done: {spec}")

    md = "\n".join(summary) + "\n"
    (out / f"a3_{corpus}_summary.md").write_text(md, encoding="utf-8")
    print(md)
    print(f"wrote {counts_path} and {out / f'a3_{corpus}_summary.md'}")


if __name__ == "__main__":
    main()
