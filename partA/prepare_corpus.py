#!/usr/bin/env python3
"""
prepare_corpus.py -- A1: build an n-way parallel eval corpus (same sentence in every language).

Sources:
    in22conv  IN22-Conv (AI4Bharat): 1,503 conversational sentences, CC-BY-4.0.
              Either --in22-dir <folder you unzipped IN22_testset.zip into>,
              or no folder: downloads the parquet copy from huggingface.co/datasets/mteb/IN22-Conv
    ntrex     NTREX-128 (Microsoft): 1,997 news sentences, CC BY-SA 4.0, from GitHub

Writes data/corpus/<source>/<lang>.txt (line N = the same sentence in every file)
and data/corpus/<source>/stats.json.

Usage:
    python prepare_corpus.py --source ntrex
    python prepare_corpus.py --source in22conv
    python prepare_corpus.py --source in22conv --in22-dir path/to/IN22_testset
"""

import argparse
import hashlib
import json
import pathlib
import unicodedata
import urllib.request

import regex

# our short names -> the codes each dataset uses
IN22_CODES = {"eng": "eng_Latn", "hin": "hin_Deva", "kan": "kan_Knda", "tam": "tam_Taml",
              "tel": "tel_Telu", "mal": "mal_Mlym", "ben": "ben_Beng", "mar": "mar_Deva"}
NTREX_URL = "https://raw.githubusercontent.com/MicrosoftTranslator/NTREX/main/NTREX-128/"
NTREX_FILES = {"eng": "newstest2019-src.eng.txt"}  # English is the source side
JOINERS = ("\u200c", "\u200d")  # zero-width non-joiner / joiner: invisible, not spaces


def load_ntrex(langs):
    out = {}
    for lang in langs:
        name = NTREX_FILES.get(lang, f"newstest2019-ref.{lang}.txt")
        with urllib.request.urlopen(NTREX_URL + name, timeout=60) as r:
            out[lang] = r.read().decode("utf-8").split("\n")
        # a trailing newline gives one empty last item; drop it so counts are real
        if out[lang] and out[lang][-1] == "":
            out[lang].pop()
    return out, {lang: NTREX_URL + NTREX_FILES.get(lang, f"newstest2019-ref.{lang}.txt")
                 for lang in langs}


def load_in22_dir(folder, langs):
    # find the conversation split's file for each language code, whatever the zip layout
    folder = pathlib.Path(folder)
    out, src = {}, {}
    for lang in langs:
        code = IN22_CODES[lang]
        hits = [p for p in folder.rglob("*") if p.is_file() and code in p.name
                and "conv" in str(p).lower()]
        if len(hits) != 1:
            raise SystemExit(f"{lang}: expected 1 conv file containing '{code}', found "
                             f"{[str(h) for h in hits]}")
        out[lang] = hits[0].read_text(encoding="utf-8").split("\n")
        if out[lang] and out[lang][-1] == "":
            out[lang].pop()
        src[lang] = str(hits[0])
    return out, src


def load_in22_hub(langs):
    from huggingface_hub import hf_hub_download
    import pandas as pd

    path = hf_hub_download("mteb/IN22-Conv", "test.parquet", repo_type="dataset")
    df = pd.read_parquet(path)
    out, src = {}, {}
    for lang in langs:
        cols = [c for c in df.columns if IN22_CODES[lang] in c]
        if len(cols) != 1:
            raise SystemExit(f"{lang}: expected 1 column containing '{IN22_CODES[lang]}', "
                             f"found {cols}. Columns are: {list(df.columns)}")
        out[lang] = df[cols[0]].astype(str).tolist()
        src[lang] = f"hf://datasets/mteb/IN22-Conv/test.parquet [{cols[0]}]"
    return out, src


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["in22conv", "ntrex"], required=True)
    ap.add_argument("--langs", nargs="+", default=["eng", "hin", "kan", "tam", "tel"])
    ap.add_argument("--in22-dir", help="folder with the unzipped IN22 test set")
    ap.add_argument("--out", default="data/corpus")
    args = ap.parse_args()

    if args.source == "ntrex":
        raw, sources = load_ntrex(args.langs)
    elif args.in22_dir:
        raw, sources = load_in22_dir(args.in22_dir, args.langs)
    else:
        raw, sources = load_in22_hub(args.langs)

    # n-way parallel means line i is the same sentence in every language,
    # so every language must have exactly the same number of lines
    counts = {lang: len(lines) for lang, lines in raw.items()}
    if len(set(counts.values())) != 1:
        raise SystemExit(f"line counts differ, files are not aligned: {counts}")
    n_raw = next(iter(counts.values()))

    # clean each row the same way in every language; drop the row everywhere
    # if any language is empty, so alignment is never broken
    rows, dropped, nfc_changed = [], 0, {lang: 0 for lang in args.langs}
    for i in range(n_raw):
        row = {}
        for lang in args.langs:
            text = raw[lang][i].strip()
            fixed = unicodedata.normalize("NFC", text)
            nfc_changed[lang] += fixed != text
            row[lang] = fixed
        if all(row.values()):
            rows.append(row)
        else:
            dropped += 1

    out_dir = pathlib.Path(args.out) / args.source
    out_dir.mkdir(parents=True, exist_ok=True)
    stats = {"source": args.source, "files": sources, "rows_raw": n_raw,
             "rows_dropped_empty": dropped, "rows": len(rows), "per_language": {}}
    print(f"{args.source}: {n_raw} rows, {dropped} dropped (empty in some language), "
          f"{len(rows)} kept\n")
    print(f"{'lang':<6}{'words':>9}{'graphemes':>11}{'bytes':>10}{'words/row':>11}"
          f"{'NFC changed':>13}{'rows w/ joiners':>17}{'duplicates':>12}")
    for lang in args.langs:
        lines = [r[lang] for r in rows]
        text = "\n".join(lines) + "\n"
        path = out_dir / f"{lang}.txt"
        path.write_text(text, encoding="utf-8")
        words = sum(len(l.split()) for l in lines)
        s = {
            "words": words,
            "graphemes": sum(len(regex.findall(r"\X", l)) for l in lines),
            "bytes": sum(len(l.encode("utf-8")) for l in lines),
            "nfc_changed": nfc_changed[lang],
            "rows_with_joiners": sum(any(j in l for j in JOINERS) for l in lines),
            "duplicate_rows": len(lines) - len(set(lines)),
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        }
        stats["per_language"][lang] = s
        print(f"{lang:<6}{words:>9}{s['graphemes']:>11}{s['bytes']:>10}{words / len(rows):>11.2f}"
              f"{s['nfc_changed']:>13}{s['rows_with_joiners']:>17}{s['duplicate_rows']:>12}")

    (out_dir / "stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False),
                                        encoding="utf-8")
    print(f"\nwrote {out_dir}/<lang>.txt and stats.json")


if __name__ == "__main__":
    main()
