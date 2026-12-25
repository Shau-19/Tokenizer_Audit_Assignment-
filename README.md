# The Audit: tokenizer cost and serving capacity

My audit of REPORT_v0: does Indic traffic really cost ~6x more, and what can one L4 serve?

| part | answer | evidence |
|---|---|---|
| A1 corpus | `partA/A1_corpus.md` | `partA/prepare_corpus.py`, `partA/data/corpus/*/stats.json` |
| A2 script audit | `partA/A2_audit.md` | `partA/fertility_audit.py`, `partA/probes.py`, `partA/pair_check.py`, `partA/data/alignment.csv` |
| A3 analysis | `partA/A3_analysis.md` | `partA/analyze_corpus.py`, `partA/cost_model.py`, `partA/results/` |
| A4 memo | `partA/A4_memo.md` | A3 results |
| B1-B4 | `partB/partB.md` | `partB/capacity.py`, `partB/results.md` |
| C memo | `partC/memo.md` | `partC/budget.py` |

## How the parts connect

References like `A2/H2` mean Part A, question 2, finding H2; `B1` means Part B, question 1.

```mermaid
flowchart TD
  R["REPORT_v0 claims"] --> A2["A2: audit of fertility.py<br/>bugs F1-F4, fine H1-H2, flaws C1-C2"]
  R --> B["Part B: capacity<br/>B1 memory, B2 slowdown, B3 goodput, B4 counter"]
  A2 -->|"C1, C2: need same-meaning text"| A1["A1: parallel corpus<br/>IN22-Conv + NTREX"]
  A1 --> A3["A3: 5 tokenizers x 4 denominators<br/>+ GPU cost per request"]
  B -->|"KV bytes and speeds from bench_log"| A3
  A3 --> A4["A4: memo to leadership"]
  B -->|"request slots and L4 speeds"| C["Part C: casual-reply memo"]
```

`NOTEBOOK.md` is the chronological lab log. `AI_USAGE.md` says where AI helped and where it misled me.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

The starter kit is **not** in this repo. Scripts take its path as an argument; the commands
below assume it sits next to the repo:

```powershell
$SK = "..\..\starter_kit"             # bash: SK=../../starter_kit
```

For Part A, copy `eng_sample.txt` and `hin_sample.txt` from the starter kit into `partA/data/`.

## Part A (run from `partA/`)

A2: no flags reproduces the intern's 5.8871x; each flag changes exactly one thing.

```powershell
python fertility_audit.py --corpus eng=data/eng_sample.txt --corpus hin=data/hin_sample.txt --tokenizer gpt2
python fertility_audit.py --corpus eng=data/eng_sample.txt --corpus hin=data/hin_sample.txt --tokenizer gpt2 --no-lower
python fertility_audit.py --corpus eng=data/eng_sample.txt --corpus hin=data/hin_sample.txt --tokenizer gpt2 --split ws
python fertility_audit.py --corpus eng=data/eng_sample.txt --corpus hin=data/hin_sample.txt --tokenizer gpt2 --average pooled
python fertility_audit.py --corpus eng=data/eng_sample.txt --corpus hin=data/hin_sample.txt --tokenizer gpt2 --no-lower --split ws --average pooled
python fertility_audit.py --corpus eng=data/eng_sample.txt --corpus hin=data/hin_sample.txt --tokenizer gpt2 --seed 1
python fertility_audit.py --corpus eng=data/eng_sample.txt --corpus hin=data/hin_sample.txt --tokenizer gpt2 --no-nfc
python fertility_audit.py --corpus eng=data/eng_sample.txt --corpus hin=data/hin_sample.txt --tokenizer gpt2 --chars bytes
python fertility_audit.py --corpus eng=data/eng_sample.txt --corpus hin=data/hin_sample.txt --tokenizer gpt2 --chars graphemes
python fertility_audit.py --corpus eng=data/eng_sample.txt --corpus hin=data/hin_sample.txt --tokenizer gpt2 --stats
python fertility_audit.py --corpus eng=data/eng_sample.txt --corpus hin=data/hin_sample.txt --tokenizer o200k_base
python fertility_audit.py --corpus eng=data/eng_sample.txt --corpus hin=data/hin_sample.txt --tokenizer o200k_base --no-lower --split ws --average pooled
python probes.py
python pair_check.py --tokenizer gpt2
python pair_check.py --tokenizer gpt2 --match full,close
python pair_check.py --tokenizer o200k_base
python pair_check.py --tokenizer o200k_base --match full,close
```

The `<|endoftext|>` crash (F4): the original script dies, the audited one counts it as text.

```powershell
python -c "open('data/special.txt','w',encoding='utf-8').write('see <|endoftext|> here\n')"
python $SK\fertility.py --corpus x=data/special.txt
python fertility_audit.py --corpus x=data/special.txt
```

A1: build the corpora (IN22-Conv from Hugging Face, NTREX from GitHub).

```powershell
python prepare_corpus.py --source in22conv
python prepare_corpus.py --source ntrex
```

A3: 5 tokenizers x 4 denominators per corpus, then GPU cost per request.

```powershell
python analyze_corpus.py --corpus-dir data/corpus/in22conv --tokenizer gpt2 --tokenizer o200k_base --tokenizer hf:HuggingFaceTB/SmolLM3-3B --tokenizer hf:sarvamai/sarvam-m:fix_mistral_regex --tokenizer hf:sarvamai/sarvam-1
python analyze_corpus.py --corpus-dir data/corpus/ntrex --tokenizer gpt2 --tokenizer o200k_base --tokenizer hf:HuggingFaceTB/SmolLM3-3B --tokenizer hf:sarvamai/sarvam-m:fix_mistral_regex --tokenizer hf:sarvamai/sarvam-1
python cost_model.py --counts results/a3_in22conv_counts.csv --spec $SK\bench\model_spec.md --log $SK\bench\bench_log.csv
python cost_model.py --counts results/a3_ntrex_counts.csv --spec $SK\bench\model_spec.md --log $SK\bench\bench_log.csv
```

## Part B (run from `partB/`)

```powershell
python capacity.py --spec $SK\bench\model_spec.md --log $SK\bench\bench_log.csv | Set-Content -Encoding utf8 results.md
```

On bash or PowerShell 7, `> results.md` works too. On Windows PowerShell 5.1, `>` writes UTF-16, which GitHub can't display.

## Part C (run from `partC/`)

```powershell
python budget.py --spec $SK\bench\model_spec.md --log $SK\bench\bench_log.csv --tokenizer hf:HuggingFaceTB/SmolLM3-3B --tokenizer hf:sarvamai/sarvam-m:fix_mistral_regex
```

## Ideas I considered but did not test

Labelled so nobody mistakes them for results; each says what would test it.

- **Hinglish (Hindi typed in Latin letters):** likely what many users send, and absent from both
  corpora. Test: the same parity measurement on a romanized parallel set.
- **Bengali and Marathi parity:** NTREX has both. Test: add them to `prepare_corpus.py` and re-run A3.
- **FLM's real tokenizer:** the biggest open question (A4). Test: one `analyze_corpus.py` run with it.
- **Extending the tokenizer with Indic tokens:** could cut the Dravidian cost. Test: a Llama-family
  tokenizer with an extended Indic vocabulary on the same corpus.
- **FP8 KV cache:** halves KV bytes per token, so about twice as many requests fit (B2). Test: the same
  load test with `kv_cache_dtype="fp8"`, checking goodput and quality.
- **Prefix caching / retrieval for long shared context (B3):** test the batch-48 load with prefix
  caching on and off, on prompts that really share a prefix.
- **Lost in the middle:** long prompts may also hurt answer quality, not just speed. Test: a
  quality eval with facts placed at different depths of the prompt.
- **Six specialist rewriters (Part C):** only if compute and reviewers allow.

## Conventions

- Model and GPU numbers are read from `model_spec.md` and `bench_log.csv`, never typed in.
- Assumptions (request shapes in `cost_model.py`, reviewer timings in `budget.py`) are labelled where they are used; `budget.py` takes them as flags.
- Slowest step: `analyze_corpus.py` on NTREX, about 75 s on my laptop.