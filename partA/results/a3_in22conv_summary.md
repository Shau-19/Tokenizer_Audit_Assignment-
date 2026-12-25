# A3 results: in22conv (1503 aligned sentences)

Bootstrap: 2000 paired resamples of rows, seed 0.
Ratios are language / English; per sentence = tokens for the same meaning.

## gpt2

English: 12.28 tokens/sentence, 1.243 tokens/word

| lang | tokens/sentence | per sentence [95% CI] | per word [95% CI] | per grapheme | per byte |
|---|---|---|---|---|---|
| hin | 81.10 | 6.60x [6.52, 6.68] | 5.99x [5.93, 6.04] | 10.08x | 2.58x |
| kan | 149.59 | 12.18x [12.03, 12.33] | 16.71x [16.53, 16.90] | 18.13x | 4.24x |
| tam | 172.03 | 14.01x [13.82, 14.20] | 19.67x [19.43, 19.88] | 18.75x | 4.32x |
| tel | 137.91 | 11.23x [11.10, 11.36] | 16.04x [15.86, 16.23] | 20.58x | 4.32x |

## o200k_base

English: 12.01 tokens/sentence, 1.215 tokens/word

| lang | tokens/sentence | per sentence [95% CI] | per word [95% CI] | per grapheme | per byte |
|---|---|---|---|---|---|
| hin | 17.11 | 1.43x [1.41, 1.44] | 1.29x [1.28, 1.30] | 2.18x | 0.56x |
| kan | 25.30 | 2.11x [2.08, 2.13] | 2.89x [2.86, 2.92] | 3.14x | 0.73x |
| tam | 22.74 | 1.89x [1.87, 1.92] | 2.66x [2.63, 2.69] | 2.53x | 0.58x |
| tel | 21.05 | 1.75x [1.73, 1.77] | 2.51x [2.48, 2.53] | 3.21x | 0.67x |

## hf:HuggingFaceTB/SmolLM3-3B

English: 12.27 tokens/sentence, 1.242 tokens/word

| lang | tokens/sentence | per sentence [95% CI] | per word [95% CI] | per grapheme | per byte |
|---|---|---|---|---|---|
| hin | 27.85 | 2.27x [2.24, 2.30] | 2.06x [2.04, 2.08] | 3.46x | 0.89x |
| kan | 97.81 | 7.97x [7.88, 8.07] | 10.94x [10.82, 11.07] | 11.87x | 2.77x |
| tam | 85.59 | 6.98x [6.89, 7.07] | 9.80x [9.68, 9.90] | 9.34x | 2.15x |
| tel | 88.65 | 7.23x [7.14, 7.31] | 10.33x [10.20, 10.44] | 13.25x | 2.78x |

## hf:sarvamai/sarvam-m:fix_mistral_regex

English: 12.46 tokens/sentence, 1.261 tokens/word

| lang | tokens/sentence | per sentence [95% CI] | per word [95% CI] | per grapheme | per byte |
|---|---|---|---|---|---|
| hin | 19.83 | 1.59x [1.57, 1.61] | 1.44x [1.43, 1.46] | 2.43x | 0.62x |
| kan | 29.44 | 2.36x [2.33, 2.39] | 3.24x [3.21, 3.28] | 3.52x | 0.82x |
| tam | 26.78 | 2.15x [2.12, 2.18] | 3.02x [2.99, 3.05] | 2.88x | 0.66x |
| tel | 25.93 | 2.08x [2.06, 2.11] | 2.97x [2.94, 3.01] | 3.81x | 0.80x |

## hf:sarvamai/sarvam-1

English: 13.82 tokens/sentence, 1.399 tokens/word

| lang | tokens/sentence | per sentence [95% CI] | per word [95% CI] | per grapheme | per byte |
|---|---|---|---|---|---|
| hin | 15.14 | 1.10x [1.08, 1.11] | 0.99x [0.98, 1.00] | 1.67x | 0.43x |
| kan | 20.16 | 1.46x [1.44, 1.48] | 2.00x [1.98, 2.03] | 2.17x | 0.51x |
| tam | 15.93 | 1.15x [1.14, 1.17] | 1.62x [1.60, 1.64] | 1.54x | 0.36x |
| tel | 15.41 | 1.12x [1.10, 1.13] | 1.59x [1.57, 1.61] | 2.04x | 0.43x |

