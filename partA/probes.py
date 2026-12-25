"""Small checks behind A2's per-line claims (F1, F2, F3, H2), so each one has a command.

    python probes.py                      # gpt2, the starter sample files in data/
    python probes.py --tokenizer o200k_base
"""
import argparse
import sys
import unicodedata

from fertility_audit import load_tokenizer


def read(path):
    # same reading as the intern's script: strip, skip empty, NFC
    out = []
    for raw in open(path, encoding="utf-8"):
        line = raw.strip()
        if line:
            out.append(unicodedata.normalize("NFC", line))
    return out


def main():
    # Hindi in the output crashes a Windows pipe that defaults to cp1252
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--eng", default="data/eng_sample.txt")
    ap.add_argument("--hin", default="data/hin_sample.txt")
    ap.add_argument("--tokenizer", default="gpt2")
    args = ap.parse_args()
    enc = load_tokenizer(args.tokenizer)
    files = {"eng": read(args.eng), "hin": read(args.hin)}
    print(f"tokenizer: {args.tokenizer}\n")

    # F1: which lines does lowercasing change, and which words cause it
    print("## F1: tokens as typed vs lowercased, per line")
    for lang, lines in files.items():
        typed = sum(len(enc(l)) for l in lines)
        lowered = sum(len(enc(l.lower())) for l in lines)
        changed = [i for i, l in enumerate(lines, 1) if len(enc(l)) != len(enc(l.lower()))]
        print(f"{lang}: total {typed} -> {lowered}; lines that change: {changed or 'none'}")
        for i in changed:
            words = lines[i - 1].split()
            for j, w in enumerate(words):
                # a word mid-line carries its leading space into the token, so test it that way
                w_in = w if j == 0 else " " + w
                if len(enc(w_in)) != len(enc(w_in.lower())):
                    print(f"  line {i}: {w_in!r} {len(enc(w_in))} -> {len(enc(w_in.lower()))} tokens")

    # F2: same tokens, only the word count changes
    print("\n## F2: split(' ') vs split()")
    print("probe        tokens  split(' ')  split()")
    for name, s in (("a b", "a b"), ("a  b", "a  b"), ("a\\tb", "a\tb"), ("a\\xa0b", "a\xa0b")):
        print(f"{name:<12} {len(enc(s)):>6}  {len(s.split(' ')):>10}  {len(s.split()):>7}")
    for lang, lines in files.items():
        for i, l in enumerate(lines, 1):
            if len(l.split(" ")) != len(l.split()):
                t = len(enc(l.lower()))
                a, b = len(l.split(" ")), len(l.split())
                print(f"{lang} line {i}: {t} tokens, {a} -> {b} words, "
                      f"line fertility {t / a:.2f} -> {t / b:.2f}")

    # F3: how much line length varies (the per-line mean weights short lines more)
    print("\n## F3: words per line")
    for lang, lines in files.items():
        n = [len(l.split()) for l in lines]
        print(f"{lang}: shortest {min(n)} (line {n.index(min(n)) + 1}), "
              f"longest {max(n)} (line {n.index(max(n)) + 1})")

    # H2: one word typed two ways; NFC should make them cost the same
    print("\n## H2: ज़रूरत typed two ways")
    one = "\u095b\u0930\u0942\u0930\u0924"        # ज़ as a single code point
    two = "\u091c\u093c\u0930\u0942\u0930\u0924"  # ज + nukta
    print(f"without NFC: {len(enc(one))} vs {len(enc(two))} tokens")
    print(f"with NFC:    {len(enc(unicodedata.normalize('NFC', one)))} vs "
          f"{len(enc(unicodedata.normalize('NFC', two)))} tokens")


if __name__ == "__main__":
    main()