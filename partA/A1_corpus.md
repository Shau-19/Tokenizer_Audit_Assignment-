# A1: Evaluation corpus

## Choice

| | main: **IN22-Conv** | domain check: **NTREX-128** |
|---|---|---|
| what | everyday conversations, India-centric (daily dialogue, government, sports, healthcare, banking, college life ...) | news (WMT newstest2019) |
| sentences | 1,503 per language | 1,997 per language |
| alignment | n-way parallel: row *i* is the same sentence in every language | n-way parallel |
| translation | expert-generated | human references |
| licence | CC-BY-4.0 ([dataset card](https://huggingface.co/datasets/ai4bharat/IN22-Conv)) | CC BY-SA 4.0 ([repo](https://github.com/MicrosoftTranslator/NTREX)) |
| loaded from | parquet copy at `huggingface.co/datasets/mteb/IN22-Conv` (no login) | `github.com/MicrosoftTranslator/NTREX` |

Languages: English, Hindi, Kannada, Tamil, Telugu (Kannada, Tamil, Telugu are Dravidian).

**Why these.** Flam serves an assistant, so conversational text is closer to real requests
than Wikipedia sentences; IN22-Conv is the only n-way parallel conversational set covering
all four required languages (and all six Part C languages). NTREX is a different domain, so
if a result holds on both, it does not depend on domain. FLORES+ was not used: it is formal,
Wikipedia-style text, further from what an assistant's users send than IN22-Conv's conversations.

Build: `python prepare_corpus.py --source in22conv` and `--source ntrex`.
Output: `data/corpus/<source>/<lang>.txt` + `stats.json` (with sha256 of every file).

## Preprocessing (same for every language, row by row)

1. **Alignment check:** every language must have the same number of rows, or the script stops.
2. `strip()` each line; **NFC** normalise (see A2/H2).
3. Drop a row **from every language** if it is empty in any one, so alignment never breaks
   (0 dropped in both corpora).
4. **Not done, on purpose:** no lowercasing (A2/F1), no removal of invisible joiners
   (they are part of how Kannada and Telugu are written and what the model would receive).

## What the corpus looks like (`stats.json`)

| | IN22-Conv words/row | NTREX words/row | IN22 rows with joiners | NTREX rows with joiners | NFC changed (NTREX) |
|---|---|---|---|---|---|
| eng | 9.88 | 21.05 | 0 | 0 | 0 |
| hin | 10.90 | 26.02 | 0 | 2 | 473 |
| kan | 7.20 | 15.98 | 536 | 709 | 4 |
| tam | 7.04 | 16.60 | 0 | 1 | 2 |
| tel | 6.91 | 15.92 | 94 | 773 | 0 |

For the same sentences Hindi uses 10-24% *more* words than English and the Dravidian
languages 21-30% *fewer*: the starting point of the per-word flaw (A2/C2).
Duplicate rows are few (at most 11 of 1,503, short replies like greetings) and are kept:
they are real conversation turns.

## What this corpus cannot tell us

These are translations of English-origin text, so they show how much a tokenizer charges for
the *same meaning*, not what Flam's users actually type: real users write shorter, informal,
code-mixed text, and many type Hindi in Latin letters (Hinglish), which neither corpus
contains and which tokenizes very differently from Devanagari. Sentences are single turns,
while real requests carry a system prompt and chat history (A3 handles this only through
assumed request shapes). With 1.5-2k sentences per language the sampling error is small
(bootstrap intervals in A3 are within about ±2%), so the larger uncertainty is domain: news ratios
are up to 16% higher than conversation ratios (and Sarvam-1's Kannada goes the other way).