# A2: Audit of `fertility.py` and REPORT_v0 §1

All commands run from `partA/`. `fertility_audit.py` is the intern's script with one flag
per change; **with no flags it reproduces the intern's numbers exactly** (eng 1.2652,
hin 7.4485, ratio 5.8871), so every before/after below differs in one thing only.

Base command (called `BASE` below):

    python fertility_audit.py --corpus eng=data/eng_sample.txt --corpus hin=data/hin_sample.txt --tokenizer gpt2

## Summary

| # | Finding | Type | Ratio (intern: 5.8871x) |
|---|---|---|---|
| F1 | `line.lower()` changes English only | bug | 6.0590x (+2.9%) |
| F2 | `split(" ")` miscounts words | bug | 5.9221x (+0.6%); can push either way |
| F3 | mean of per-line ratios | wrong for a cost question | 5.9076x (+0.35%) |
| F1-3 | all three fixed | | 6.1137x (+3.85%) |
| F4 | crashes on `<\|endoftext\|>` in the text | bug (robustness) | no effect on numbers |
| H1 | `random.seed(1337)` | looks suspicious, harmless | 5.8871x |
| H2 | NFC normalisation | looks suspicious, correct | 5.8871x |
| C1 | the two sample files are not parallel | data flaw | 6.25x on the 3 truly matching pairs |
| C2 | dividing by words | **conceptual** | per word overstates Kannada by 37% vs same-meaning tokens |

The code bugs are real but together move the result by under 4%, and in the direction of
a *bigger* gap. The 5.89x comes from the tokenizer choice and the per-word measure
(C2, and REPORT claims below). In plain words: fixing every bug moves 5.89x to 6.11x; the "6x"
comes from *what* the script measured (GPT-2 tokens per word, on two files that aren't
translations of each other), not from a typo in the code.

---

## F1. Lowercasing changes English only (bug)

**Claim.** Line 60 lowercases every line before tokenizing. Devanagari has no case, so this
can only change the English side, and it measures text the model never receives.

**Evidence.**

    BASE                -> eng 1.2652, hin 7.4485, ratio 5.8871x
    BASE --no-lower     -> eng 1.2293, hin 7.4485, ratio 6.0590x

Per-line check, `python probes.py` (tokens as typed vs lowercased): 3 of 10 English lines gain
one token ("NASA" 1 -> 2, " Thursday." 2 -> 3, " GPU" 1 -> 2); English total 96 -> 99.
0 of 10 Hindi lines change. In this sample only capitalised words that GPT-2 keeps as one
piece are hit; "Bengaluru" starts its line and splits the same way either way.

**Why this proves it.** Only English fertility moved and the Hindi column is identical, so
the change comes from lowercasing alone; it makes English look costlier and understates
the gap by 2.9%.

## F2. `split(" ")` miscounts words (bug)

**Claim.** `split(" ")` cuts at every single space: two spaces create an empty "word", and a
tab or non-breaking space is never a cut. `split()` treats any whitespace run as one gap.

**Evidence.**

    BASE                -> eng 1.2652, hin 7.4485, ratio 5.8871x
    BASE --split ws     -> eng 1.2831, hin 7.5985, ratio 5.9221x

Tokens held fixed, only word counting changes (gpt2, `python probes.py`):

| input | tokens | `split(" ")` words | `split()` words | fertility v0 | fixed |
|---|---|---|---|---|---|
| `a b` | 2 | 2 | 2 | 1.00 | 1.00 |
| `a  b` (2 spaces) | 3 | 3 | 2 | 1.00 | 1.50 (v0 too low) |
| `a\tb` (tab) | 3 | 1 | 2 | 3.00 | 1.50 (v0 too high) |
| `a\u00a0b` (non-breaking space) | 3 | 1 | 2 | 3.00 | 1.50 (v0 too high) |

In the sample, English line 7 ("books␣␣in") and Hindi line 10 ("किताबें␣␣अलमारी") each have
one double space: 8 -> 7 and 6 -> 5 words. Hindi's line fertility rises by 1.5 (45/6 -> 45/5),
English's by 0.18 (10/8 -> 10/7), so the ratio rises.

**Why this proves it.** The tok/char column is unchanged, so only the word count moved; the
probes show the same bug can bias fertility down (double spaces) or up (tabs, NBSP, common
in text copied from web pages and PDFs).

## F3. Mean of per-line ratios (wrong for a cost question)

**Claim.** The script averages each line's tokens/words, so a 4-word line weighs as much as
a 12-word line. That is a valid average, but not the one a cost decision needs: the GPU pays
for total tokens, so the corpus number should be total tokens / total words.

**Evidence.**

    BASE                    -> eng 1.2652, hin 7.4485, ratio 5.8871x
    BASE --average pooled   -> eng 1.2532, hin 7.4032, ratio 5.9076x

Both fertilities fall: the short lines had higher fertility and were over-weighted.
(Possible cause, not tested: end-of-line punctuation costs tokens but adds no word, which
weighs more on short lines.)

**Why this proves it.** Tokens and words are unchanged; only how lines are combined changed.
Small here because all lines are 4-12 words (`probes.py`); it could be larger on corpora with very short lines (not measured).

**All three together:** `BASE --no-lower --split ws --average pooled` -> eng 1.2308,
hin 7.5246, **6.1137x** (+3.85%, close to the sum of the three separate effects).

## F4. Crash on special-token text (bug, robustness)

**Claim.** tiktoken refuses text such as `<|endoftext|>` unless told otherwise, so a user
line containing it crashes the script.

**Evidence.** A one-line file `see <|endoftext|> here` (written with Python so no BOM sneaks in):

    python -c "open('data/special.txt','w',encoding='utf-8').write('see <|endoftext|> here\n')"
    python ../../starter_kit/fertility.py --corpus x=data/special.txt
        -> ValueError: Encountered text corresponding to disallowed special token '<|endoftext|>'
           (raised at fertility.py line 61, tokens = encode(line))
    python fertility_audit.py --corpus x=data/special.txt
        -> x  3.0000  0.4091

**Why this proves it.** Same input, the only difference is `disallowed_special=()` in the
loader. No effect on the reported numbers; it matters for real user text.

## H1. `random.seed(1337)`: looks suspicious, harmless

**Claim.** The comment says "reproducibility", suggesting the result depends on randomness.
Nothing in the script calls `random.*` after seeding; tokenization is deterministic.

**Evidence.**

    BASE --seed 1      -> 5.8871x
    BASE --seed 42     -> 5.8871x
    BASE --seed 1337   -> 5.8871x

**Why this proves it.** Identical output for three seeds; flagging it as a bug would be wrong.

## H2. NFC normalisation: looks suspicious, correct

**Claim.** Line 49 rewrites the text ("just in case"). NFC makes two encodings of the same
visible letter identical, so the same word always costs the same.

**Evidence.**

    BASE --no-nfc      -> 5.8871x   (no line in the sample changes under NFC)

ज़रूरत typed two ways (ज़ as one code point U+095B, or ज + nukta U+093C), gpt2 tokens
(`python probes.py`):
10 vs 12 without NFC; 12 and 12 with NFC. On real data NFC is not a no-op: it changes 473
of 1,997 Hindi lines in NTREX (`prepare_corpus.py` stats), all of them nukta letters such as ज़ and फ़.

**Why this proves it.** No effect on the sample, and on real text it makes identical-looking
input cost the same. Keep it.

## C1. The sample files are not parallel (data flaw)

**Claim.** The ratio compares line *i* of English with line *i* of Hindi, but the lines
are different sentences, so the ratio mixes content with language.

**Evidence.** Reading both files (I read Hindi): 0 of 10 same-number pairs say the same
thing fully; line 3 is partial (Hindi omits "from a small shop near MG Road"). Matches on
other lines are recorded in `data/alignment.csv`.

    python pair_check.py --tokenizer gpt2                      -> 3 full pairs: 6.25x per sentence, 6.25x per word
    python pair_check.py --tokenizer gpt2 --match full,close   -> 5.74x per sentence vs 6.21x per word
    python pair_check.py --tokenizer o200k_base --match full,close -> 1.375x per sentence vs 1.49x per word

**Why this proves it.** On matching content the answer moves (5.89 -> 6.25 on 3 pairs), so
the sample number depends on which sentences happen to be on each line. Only 4-5 pairs
exist, so this is a demonstration, not a measurement (A1/A3 do the measurement).

## C2. Dividing by words is the wrong idea (conceptual flaw)

**Claim.** The code computes tokens/word correctly, but a word is not the same amount of
meaning in every language. Kannada, Tamil and Telugu attach suffixes ("in the book" ->
one Tamil word); Hindi uses separate postpositions. A cost comparison must hold the
*content* constant, not the word count.

**Evidence.** Same 1,503 sentences (IN22-Conv), words per sentence: English 9.88, Hindi
10.90, Kannada 7.20, Tamil 7.04, Telugu 6.91 (`prepare_corpus.py`). With the Llama-3
tokenizer (`analyze_corpus.py`, SmolLM3):

| lang | per same sentence | per word | per-word error |
|---|---|---|---|
| hin | 2.27x | 2.06x | -9% |
| kan | 7.97x | 10.94x | +37% |
| tam | 6.98x | 9.80x | +40% |
| tel | 7.23x | 10.33x | +43% |

**Why this proves it.** Tokens are identical in both columns; only the denominator differs,
and it biases Hindi down and the Dravidian languages up, by different amounts.

---

## REPORT_v0 §1 claims

| report claim (paraphrased) | verdict | evidence |
|---|---|---|
| Hindi costs about 6x more per request than English | **not measured, and wrong** | the script measures tokens/word, not cost. Same-meaning tokens with the Llama-3 tokenizer: 2.27x; GPU cost for a chat request: 2.28x (A3) |
| the 7.0x per-character number confirms the per-word one | **not independent** | same token counts on top; the answer depends on the unit: `BASE` 7.00x per code point, `BASE --chars bytes` 2.65x, `BASE --chars graphemes` 10.86x |
| Hindi has more Unicode characters per word | **false in its own data** | `BASE --stats`: code points per word English 4.86, Hindi 3.90 (Hindi is larger only in UTF-8 bytes, 11.67) |
| any tokenizer will struggle, because of the script | **false** | same script and files, only the tokenizer changed: `--tokenizer o200k_base` -> 1.3163x |