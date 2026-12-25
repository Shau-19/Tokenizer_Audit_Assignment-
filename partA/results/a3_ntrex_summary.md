# A3 results: ntrex (1997 aligned sentences)

Bootstrap: 2000 paired resamples of rows, seed 0.
Ratios are language / English; per sentence = tokens for the same meaning.

## gpt2

English: 26.10 tokens/sentence, 1.240 tokens/word

| lang | tokens/sentence | per sentence [95% CI] | per word [95% CI] | per grapheme | per byte |
|---|---|---|---|---|---|
| hin | 199.92 | 7.66x [7.60, 7.72] | 6.20x [6.16, 6.24] | 10.94x | 2.82x |
| kan | 354.01 | 13.56x [13.45, 13.67] | 17.86x [17.71, 18.00] | 19.58x | 4.65x |
| tam | 422.82 | 16.20x [16.03, 16.35] | 20.54x [20.37, 20.70] | 20.21x | 4.73x |
| tel | 331.38 | 12.70x [12.59, 12.80] | 16.78x [16.66, 16.91] | 22.44x | 4.72x |

## o200k_base

English: 25.97 tokens/sentence, 1.234 tokens/word

| lang | tokens/sentence | per sentence [95% CI] | per word [95% CI] | per grapheme | per byte |
|---|---|---|---|---|---|
| hin | 41.94 | 1.61x [1.60, 1.63] | 1.31x [1.30, 1.31] | 2.31x | 0.59x |
| kan | 50.04 | 1.93x [1.91, 1.94] | 2.54x [2.52, 2.55] | 2.78x | 0.66x |
| tam | 54.27 | 2.09x [2.07, 2.11] | 2.65x [2.63, 2.67] | 2.61x | 0.61x |
| tel | 47.51 | 1.83x [1.81, 1.84] | 2.42x [2.40, 2.43] | 3.23x | 0.68x |

## hf:HuggingFaceTB/SmolLM3-3B

English: 26.16 tokens/sentence, 1.243 tokens/word

| lang | tokens/sentence | per sentence [95% CI] | per word [95% CI] | per grapheme | per byte |
|---|---|---|---|---|---|
| hin | 68.77 | 2.63x [2.61, 2.65] | 2.13x [2.12, 2.14] | 3.76x | 0.97x |
| kan | 231.11 | 8.84x [8.76, 8.91] | 11.63x [11.54, 11.73] | 12.76x | 3.03x |
| tam | 208.46 | 7.97x [7.89, 8.04] | 10.11x [10.02, 10.19] | 9.95x | 2.33x |
| tel | 212.44 | 8.12x [8.05, 8.19] | 10.74x [10.66, 10.82] | 14.36x | 3.02x |

## hf:sarvamai/sarvam-m:fix_mistral_regex

English: 27.03 tokens/sentence, 1.284 tokens/word

| lang | tokens/sentence | per sentence [95% CI] | per word [95% CI] | per grapheme | per byte |
|---|---|---|---|---|---|
| hin | 49.85 | 1.84x [1.83, 1.86] | 1.49x [1.48, 1.50] | 2.64x | 0.68x |
| kan | 60.00 | 2.22x [2.20, 2.24] | 2.92x [2.90, 2.94] | 3.21x | 0.76x |
| tam | 63.22 | 2.34x [2.32, 2.36] | 2.97x [2.94, 2.99] | 2.92x | 0.68x |
| tel | 59.85 | 2.21x [2.20, 2.23] | 2.93x [2.91, 2.95] | 3.91x | 0.82x |

## hf:sarvamai/sarvam-1

English: 31.33 tokens/sentence, 1.489 tokens/word

| lang | tokens/sentence | per sentence [95% CI] | per word [95% CI] | per grapheme | per byte |
|---|---|---|---|---|---|
| hin | 35.62 | 1.14x [1.13, 1.14] | 0.92x [0.91, 0.92] | 1.62x | 0.42x |
| kan | 36.58 | 1.17x [1.16, 1.18] | 1.54x [1.52, 1.55] | 1.69x | 0.40x |
| tam | 37.97 | 1.21x [1.20, 1.22] | 1.54x [1.52, 1.55] | 1.51x | 0.35x |
| tel | 34.82 | 1.11x [1.10, 1.12] | 1.47x [1.46, 1.48] | 1.96x | 0.41x |

