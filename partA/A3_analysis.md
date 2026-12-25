# A3: Corrected analysis

    python analyze_corpus.py --corpus-dir data/corpus/in22conv --tokenizer gpt2 --tokenizer o200k_base \
        --tokenizer hf:HuggingFaceTB/SmolLM3-3B --tokenizer hf:sarvamai/sarvam-m:fix_mistral_regex \
        --tokenizer hf:sarvamai/sarvam-1
    (same for data/corpus/ntrex)
    python cost_model.py --counts results/a3_in22conv_counts.csv --spec ... --log ...

Full tables: `results/a3_in22conv_summary.md`, `results/a3_ntrex_summary.md`,
`results/cost_in22conv.md`, `results/cost_ntrex.md`. Text as typed (no lowercasing),
no special tokens, 95% intervals from 2,000 paired bootstrap resamples of rows.

## Tokenizers

| tokenizer | vocab | why |
|---|---|---|
| gpt2 | 50,257 | the intern's |
| SmolLM3 (Llama-3 tokenizer) | 128,256 | stand-in for FLM-4B: Llama 3.2 3B matches the spec's layers, d_model, heads, KV heads, head_dim and "128k" vocab (not the 4.2B params, so it is a stand-in, not a fact) |
| Sarvam-M (Mistral Tekken) | 131,072 | the other reading of "128k" (= 128 x 1024) |
| Sarvam-1 | 68,096 | Indic-specialised (research licence) |
| o200k_base | ~200k | modern multilingual reference |

**Why SmolLM3 stands in for Llama 3.2.** SmolLM3 and Llama 3.2 (ungated copy `unsloth/Llama-3.2-3B`) have the same 128,256-token vocabulary and tokenize all 17,500 lines of my corpus (IN22-Conv + NTREX, 5 languages) identically, so every SmolLM3 count is a Llama-3.2 count.

    cd partA
    python -c "from transformers import AutoTokenizer as A; import glob; a=A.from_pretrained('HuggingFaceTB/SmolLM3-3B'); b=A.from_pretrained('unsloth/Llama-3.2-3B'); L=[l.strip() for f in glob.glob('data/corpus/*/*.txt') for l in open(f,encoding='utf-8')]; print(len(a), len(b)); print(sum(a.encode(l,add_special_tokens=False)==b.encode(l,add_special_tokens=False) for l in L), 'of', len(L), 'lines identical')"
    # 128256 128256
    # 17500 of 17500 lines identical

One tokenizer per family: models that share a tokenizer give identical counts (as SmolLM3 and
Llama 3.2 do above), so testing more of them would repeat the same measurement. Other models
likely in these families (Mistral NeMo, Ministral and Krutrim-2 for Tekken) are not verified here.
Sarvam-M loads with a warning that its split pattern is wrong; with `fix_mistral_regex` the
warning goes and the counts are unchanged at two decimals on these corpora.

## Results: tokens for the same sentence, relative to English

| tokenizer | corpus | Hindi | Kannada | Tamil | Telugu |
|---|---|---|---|---|---|
| gpt2 | IN22-Conv | 6.60x | 12.18x | 14.01x | 11.23x |
| | NTREX | 7.66x | 13.56x | 16.20x | 12.70x |
| **SmolLM3 / Llama-3** | IN22-Conv | **2.27x** | **7.97x** | **6.98x** | **7.23x** |
| | NTREX | 2.63x | 8.84x | 7.97x | 8.12x |
| Sarvam-M / Tekken | IN22-Conv | 1.59x | 2.36x | 2.15x | 2.08x |
| | NTREX | 1.84x | 2.22x | 2.34x | 2.21x |
| Sarvam-1 | IN22-Conv | 1.10x | 1.46x | 1.15x | 1.12x |
| | NTREX | 1.14x | 1.17x | 1.21x | 1.11x |
| o200k_base | IN22-Conv | 1.43x | 2.11x | 1.89x | 1.75x |
| | NTREX | 1.61x | 1.93x | 2.09x | 1.83x |

95% intervals are within about ±2% of each value (e.g. SmolLM3 Hindi, IN22-Conv:
2.27x [2.24, 2.30]); the domain difference (IN22-Conv vs NTREX, up to 16%) is far larger than
sampling noise. Each interval comes from re-drawing the 1,503 sentences with replacement 2,000
times and keeping the middle 95% of the results: a different sample of sentences would move
these numbers by about 2% at most, while switching from conversation to news moves them up to 16%.

**Findings.**

1. **The tokenizer decides the answer.** Same text, Hindi ranges from 1.10x to 7.66x.
2. **With Flam's likely tokenizer (Llama-3 family), Hindi is ~2.3x, not 5.9x, and the
   Dravidian languages are the real cost problem (7-9x).** The report pointed at the wrong
   language.
3. **If "128k" means the Tekken tokenizer, every Indic language is ~1.6-2.4x.** The two
   readings of the spec give very different routing decisions, so the first thing to
   confirm is which tokenizer FLM-4B actually uses.
4. **Sarvam-1 is near parity, but costs English 13% more** (13.82 vs 12.27 tokens per
   sentence with SmolLM3) and its licence is non-commercial.

## Denominators (SmolLM3, IN22-Conv)

| lang | per sentence | per word | per grapheme | per UTF-8 byte |
|---|---|---|---|---|
| hin | 2.27x | 2.06x | 3.46x | 0.89x |
| kan | 7.97x | 10.94x | 11.87x | 2.77x |
| tam | 6.98x | 9.80x | 9.34x | 2.15x |
| tel | 7.23x | 10.33x | 13.25x | 2.78x |

Same tokens, four answers. Per word moves Hindi down 9% and Kannada up 37% (A2/C2).
Per grapheme and per byte measure the script's storage, not the content: per byte says
Hindi is *cheaper* than English (0.89x; with o200k 0.56x), which no bill would show.

## The single number for routing and cost

**Tokens per same-meaning request relative to English, measured with the tokenizer that is
actually served** (the "per sentence" column).

- It holds the **content** constant, which is what a user asks for and what is the same
  across languages; words, graphemes and bytes all change with the language itself.
- It is what the GPU pays for: every prompt token is prefilled, every reply token is a decode
  step, every token holds KV memory. Per-word, per-grapheme and per-byte ratios have no direct
  link to any of these.
- It must be measured on the served tokenizer: the same metric spans 1.1x to 7.7x across
  tokenizers.

**But parity is not the cost multiplier.** `cost_model.py` (fitted on bench_log.csv,
checked by fitting on short-prompt rows and predicting long-prompt rows within 2.1%, and
the reverse within 3.8%) converts parity into GPU-seconds per request. SmolLM3, IN22-Conv:

| request shape (assumed) | Hindi | Kannada | Tamil | Telugu |
|---|---|---|---|---|
| chat: 300-token English system prompt + 60-token question + 200-token reply in the user's language | 2.28x | 13.22x | 10.45x | 11.07x |
| same, reply in English | 1.08x | 1.45x | 1.39x | 1.40x |
| long input: + 1,500-token pasted text, 300-token reply | **does not fit** in 4,096 | does not fit | does not fit | does not fit |

- Cost grows **faster** than tokens when the reply is in the user's language: Kannada needs
  8x the tokens but 13x the GPU time, because longer requests make every decode step slower
  and fewer requests fit in KV memory.
- Reading the prompt is cheap (0.14 ms per token); **the reply language decides most of the cost.**
- With the Llama-3 tokenizer, a long Hindi request (4,387 tokens) exceeds `max_model_len`
  4,096 while the same English request needs 2,100: Indic users hit the context limit first.

### How the cost model works, from first principles

A request costs two kinds of GPU work. **Reading the prompt** happens all at once: 0.1396 ms per
prompt token (time to first token / prompt length in bench_log.csv). **Writing the reply**
happens one token at a time, and every step re-reads the 8.4 GB of weights plus every running
request's KV cache at an effective 195 GB/s (fitted on the same log; one request alone gives
8.4 GB / 195 GB/s = 43 ms per step, and the log's batch-1 step is 43.5 ms). Requests running
together share each step, so a batch's time is divided by how many requests fit.

Chat example (Llama-3 tokenizer): English is a 360-token prompt and a 200-token reply. Hindi
needs 2.27x the tokens for the same sentences, so the question grows to 136 tokens (prompt 436)
and the reply to 454. Both run 64 at a time; per request English costs 0.238 s and Hindi
0.543 s: **2.28x**, mostly because the reply takes 454 steps instead of 200, each a little
slower (bigger KV caches to read). Kannada needs 7.97x: prompt 778, reply 1,595, so each
request's KV cache reaches ~272 MB, only 44 fit, and every step is slower: 3.148 s per request,
**13.22x** for 7.97x the tokens.

Assumptions (labelled in `cost_model.py`): request shapes; system prompt kept in English and
not prefix-cached (prefix caching would make it nearly free); batches of one language at a
time; at most 64 concurrent (the largest measured batch).