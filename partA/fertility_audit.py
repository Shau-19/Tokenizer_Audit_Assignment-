#!/usr/bin/env python3
"""
fertility_audit.py -- audited copy of the intern's fertility.py

With no flags it reproduces the original (gpt2 on the starter files: 5.89x).
Each flag changes ONE thing, so each finding is a before/after pair of runs.

Usage:
    python fertility_audit.py --corpus eng=data/eng_sample.txt \
                              --corpus hin=data/hin_sample.txt \
                              --tokenizer gpt2 [--no-lower] [--split ws] [--average pooled]
                              [--chars bytes] [--stats]

Tokenizers:
    gpt2            -> tiktoken "gpt2" encoding (default)
    o200k_base      -> tiktoken encoding used by GPT-4o (multilingual)
    hf:<repo_id>    -> any HuggingFace tokenizer, e.g. hf:HuggingFaceTB/SmolLM3-3B
"""

import argparse
import random
import sys
import unicodedata


def load_tokenizer(spec: str):
    if spec.startswith("hf:"):
        from transformers import AutoTokenizer

        # "hf:repo" or "hf:repo:option1,option2" -- options are passed as True,
        # e.g. hf:sarvamai/sarvam-m:fix_mistral_regex (transformers warns that
        # this tokenizer's split pattern is wrong without it)
        parts = spec[3:].split(":")
        options = {o: True for o in parts[1].split(",")} if len(parts) > 1 else {}
        tok = AutoTokenizer.from_pretrained(parts[0], **options)
        return lambda s: tok.encode(s, add_special_tokens=False)
    else:
        import tiktoken

        enc = tiktoken.get_encoding(spec)
        # Bug found: the original crashes if a line contains text like "<|endoftext|>".
        # User text should be counted as plain text, so allow it.
        return lambda s: enc.encode(s, disallowed_special=())


def read_lines(path: str, nfc=True):
    lines = []
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            if nfc:
                # makes two typings of the same letter identical
                line = unicodedata.normalize("NFC", line)
            lines.append(line)
    return lines


def count_chars(line, unit):
    if unit == "codepoints":
        # intern's way: Python len(), which counts Unicode code points
        return len(line)
    if unit == "bytes":
        # how the text is actually stored: Hindi letters take 3 bytes each
        return len(line.encode("utf-8"))
    # graphemes: letters as a reader sees them (कि is one, not two)
    import regex

    return len(regex.findall(r"\X", line))


def analyze(lines, encode, lower=True, split="space", average="line", chars="codepoints"):
    """Return (fertility, tokens_per_char) for one corpus."""
    per_line_fertility = []
    per_line_tpc = []
    total_tokens = total_words = total_chars = 0
    for line in lines:
        if lower:
            # only English has capitals, so this changes English only
            line = line.lower()
        tokens = encode(line)
        if split == "space":
            # intern's way: "a  b" counts an empty word, a tab is never a cut
            words = line.split(" ")
        else:
            # any run of spaces or tabs is one cut
            words = line.split()
        n_chars = count_chars(line, chars)
        per_line_fertility.append(len(tokens) / len(words))
        per_line_tpc.append(len(tokens) / n_chars)
        total_tokens += len(tokens)
        total_words += len(words)
        total_chars += n_chars

    if average == "line":
        # intern's way: a 4-word line counts as much as a 12-word line
        n = len(per_line_fertility)
        return sum(per_line_fertility) / n, sum(per_line_tpc) / n
    # totals: every word counts once, which is what "tokens per word" means
    return total_tokens / total_words, total_tokens / total_chars


def stats(lines, encode):
    """Raw counts, text as typed. Used to test the report's claims."""
    import regex

    words = [w for line in lines for w in line.split()]
    return {
        "lines": len(lines),
        "words": len(words),
        "tokens": sum(len(encode(line)) for line in lines),
        "codepoints/word": sum(len(w) for w in words) / len(words),
        "graphemes/word": sum(len(regex.findall(r"\X", w)) for w in words) / len(words),
        "bytes/word": sum(len(w.encode("utf-8")) for w in words) / len(words),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--corpus",
        action="append",
        required=True,
        metavar="LANG=PATH",
        help="language code and path, e.g. eng=data/eng.txt (repeatable)",
    )
    ap.add_argument("--tokenizer", default="gpt2")
    # Added so the lowercasing bug can be switched off and measured on its own
    ap.add_argument("--no-lower", action="store_true", help="don't lowercase text")
    # Added to test word counting on its own
    ap.add_argument("--split", choices=["space", "ws"], default="space",
                    help="space = intern's split(' '), ws = split()")
    # Added to test how lines are combined, on its own
    ap.add_argument("--average", choices=["line", "pooled"], default="line",
                    help="line = intern's mean of per-line ratios, pooled = totals")
    # Added to check the seed: nothing in this script uses random,
    # so changing it should change nothing
    ap.add_argument("--seed", type=int, default=1337,
                    help="random seed (default 1337, as original)")
    # Added to check NFC: it should only matter if a letter was typed in a non-standard way
    ap.add_argument("--no-nfc", action="store_true", help="skip NFC normalisation")
    # Added to test the report's claim that tok/char "confirms" the gap:
    # the answer depends on what we call a character
    ap.add_argument("--chars", choices=["codepoints", "bytes", "graphemes"],
                    default="codepoints", help="unit for tok/char (default: intern's)")
    # Added to test the report's claim that Hindi has more characters per word
    ap.add_argument("--stats", action="store_true",
                    help="also print raw counts per language")
    args = ap.parse_args()

    random.seed(args.seed)
    encode = load_tokenizer(args.tokenizer)

    print(f"tokenizer: {args.tokenizer}")
    print(f"{'lang':<8}{'fertility (tok/word)':>22}{'tok/' + args.chars:>16}")
    print("-" * 46)
    results = {}
    all_stats = {}
    for spec in args.corpus:
        lang, path = spec.split("=", 1)
        lines = read_lines(path, nfc=not args.no_nfc)
        # pass the flags through; without this they would do nothing
        fert, tpc = analyze(lines, encode, lower=not args.no_lower,
                            split=args.split, average=args.average, chars=args.chars)
        results[lang] = (fert, tpc)
        if args.stats:
            all_stats[lang] = stats(lines, encode)
        # 4 decimals: the fixes move the ratio by small amounts
        print(f"{lang:<8}{fert:>22.4f}{tpc:>16.4f}")

    if len(results) >= 2:
        langs = list(results)
        base = langs[0]
        print()
        for lang in langs[1:]:
            ratio = results[lang][0] / results[base][0]
            tpc_ratio = results[lang][1] / results[base][1]
            print(f"{lang} is {ratio:.4f}x the fertility of {base} "
                  f"({'worse' if ratio > 1 else 'better'} tokenization)")
            print(f"{lang} is {tpc_ratio:.4f}x the tok/{args.chars} of {base}")

    if args.stats:
        print()
        # this table is the text as typed, not what the main columns measure,
        # so its numbers won't re-derive the columns above
        print("raw text: no lowercasing, words = split(), spaces not counted as characters")
        keys = list(next(iter(all_stats.values())))
        print(f"{'lang':<8}" + "".join(f"{k:>17}" for k in keys))
        for lang, s in all_stats.items():
            print(f"{lang:<8}" + "".join(
                f"{v:>17.2f}" if isinstance(v, float) else f"{v:>17}" for v in s.values()))


if __name__ == "__main__":
    main()
