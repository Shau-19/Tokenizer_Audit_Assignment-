# A4: Tokenizer cost: what to tell leadership

**Short version.** Hindi does not cost ~6x more. The 5.89x came from GPT-2 (a tokenizer
we don't serve), tokens-per-*word*, and sample files that aren't line-aligned (only 3 of 10 English lines
have a full translation in the Hindi file, none on the same line).
Measured on the same 1,503 conversational sentences, the cost depends on which tokenizer FLM
really uses, and the language to worry about is Kannada/Tamil/Telugu, not Hindi.

## Corrected numbers

Tokens for the same sentence, relative to English (IN22-Conv conversational; NTREX news in
brackets; 95% intervals about ±2%). From `results/a3_*_summary.md`.

| tokenizer | Hindi | Kannada | Tamil | Telugu |
|---|---|---|---|---|
| Llama-3 family (closest match to FLM-4B's spec) | **2.27x** (2.63) | **7.97x** (8.84) | 6.98x (7.97) | 7.23x (8.12) |
| Mistral Tekken (the other reading of "128k") | 1.59x (1.84) | 2.36x (2.22) | 2.15x (2.34) | 2.08x (2.21) |
| GPT-2 (what the report used) | 6.60x (7.66) | 12.18x (13.56) | 14.01x (16.20) | 11.23x (12.70) |

GPU cost per request is not the same as the token ratio (`results/cost_in22conv.md`,
model fitted on bench_log.csv; Llama-3 tokenizer; assumed shape: 300-token English system
prompt, 60-token question, 200-token reply):

| | Hindi | Kannada | Tamil | Telugu |
|---|---|---|---|---|
| reply in the user's language | 2.28x | 13.22x | 10.45x | 11.07x |
| reply in English | 1.08x | 1.45x | 1.39x | 1.40x |

Reading the prompt is cheap; generating the reply is what costs, and long replies also mean
fewer requests fit on the GPU. A long Hindi request (1,500-token pasted text) needs 4,387
tokens and does not fit `max_model_len` 4,096; the English one needs 2,100.

## Recommendation

1. **Don't route "all Indic" as one group and don't budget a flat 6x.** Budget per language
   from measured cost per request.
2. **First, confirm FLM's real tokenizer** (one run of `analyze_corpus.py` with it on
   the same corpus). The decision depends on it.
3. **If it is Llama-3-like:** keep Hindi on FLM (~2.3x tokens, ~2.3x GPU cost per chat
   request). Kannada, Tamil and Telugu are the real cost and context problem (7-9x tokens,
   10-13x GPU cost): that is where a model with better Indic token coverage pays off (a
   Tekken-style tokenizer measures 2.1-2.4x on the same text).
5. **Whatever the tokenizer, send fewer tokens** (Indic tokens cost 2-8x): retrieve only the
   relevant parts of long documents (RAG) instead of pasting them, which also keeps Indic
   requests under 4,096, and prefix-cache the shared system prompt. (Not measured.)
4. **If it is Tekken-like:** no separate routing is needed; budget ~1.6x Hindi and ~2.1-2.4x
   for the Dravidian languages on chat-style requests.

## Biggest caveat

**We don't know FLM's tokenizer.** Llama 3.2 3B matches the spec's layers, hidden size, heads,
KV heads, head_dim and vocabulary size, but not its 4.2B parameters, so it is a stand-in. The
two plausible readings of "128k" give Hindi 2.3x vs 1.6x and Kannada 8x vs 2.4x, which leads to
different routing. Smaller caveats: the corpus is translated text, not what users type (no
Hinglish), and request shapes are assumptions.

## One metric to watch in production

**Generated (completion) tokens per request, by language, divided by English, for the same
intents**, taken from per-request serving logs with a language tag. If the Hindi/English ratio
settles near 1.5x or below (instead of ~2.3x), or Kannada near 2-2.5x (instead of ~8x), the
Llama-3 assumption is wrong and the routing above should follow the measured numbers.