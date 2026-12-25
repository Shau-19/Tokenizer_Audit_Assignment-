# GPU cost per request

## Cost model check

| fitted on | predicting | batch | measured wall (s) | predicted (s) | error |
|---|---|---|---|---|---|
| short prompts | long | 4 | 28.98 | 28.93 | -0.2% |
| short prompts | long | 8 | 36.3 | 35.59 | -1.9% |
| short prompts | long | 16 | 49.97 | 48.93 | -2.1% |
| short prompts | long | 24 | 61.16 | 62.27 | +1.8% |
| long prompts | short | 1 | 10.94 | 11.00 | +0.5% |
| long prompts | short | 2 | 11.61 | 11.17 | -3.8% |
| long prompts | short | 4 | 11.77 | 11.50 | -2.3% |
| long prompts | short | 8 | 12.4 | 12.16 | -1.9% |
| long prompts | short | 16 | 13.91 | 13.49 | -3.0% |
| long prompts | short | 32 | 16.5 | 16.15 | -2.1% |
| long prompts | short | 64 | 21.68 | 21.46 | -1.0% |

Fitted on all 11 clean rows: prefill 0.1396 ms per prompt token, effective decode bandwidth 195 GB/s.

## Cost per request vs English

Shapes (English tokens; assumptions): **chat** = system 300 + user 60 + reply 200 (reply in user language); **chat_reply_en** = system 300 + user 60 + reply 200 (reply in English); **long_input** = system 300 + user 1500 + reply 300 (reply in user language)
System prompt stays in English. Concurrency = as many as fit in KV memory, at most 64.

| shape | tokenizer | lang | token parity | prompt | reply | fits 4096? | concurrent | GPU-s / request | cost vs English |
|---|---|---|---|---|---|---|---|---|---|
| chat | gpt2 | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat | gpt2 | hin | 6.60x | 696 | 1321 | yes | 52 | 2.245 | 9.43x |
| chat | gpt2 | kan | 12.18x | 1031 | 2436 | yes | 30 | 6.865 | 28.83x |
| chat | gpt2 | tam | 14.01x | 1140 | 2801 | yes | 26 | 8.987 | 37.74x |
| chat | gpt2 | tel | 11.23x | 974 | 2246 | yes | 32 | 5.931 | 24.90x |
| chat | o200k_base | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat | o200k_base | hin | 1.43x | 386 | 285 | yes | 64 | 0.334 | 1.40x |
| chat | o200k_base | kan | 2.11x | 426 | 421 | yes | 64 | 0.500 | 2.10x |
| chat | o200k_base | tam | 1.89x | 414 | 379 | yes | 64 | 0.447 | 1.88x |
| chat | o200k_base | tel | 1.75x | 405 | 351 | yes | 64 | 0.412 | 1.73x |
| chat | hf:HuggingFaceTB/SmolLM3-3B | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat | hf:HuggingFaceTB/SmolLM3-3B | hin | 2.27x | 436 | 454 | yes | 64 | 0.543 | 2.28x |
| chat | hf:HuggingFaceTB/SmolLM3-3B | kan | 7.97x | 778 | 1595 | yes | 44 | 3.148 | 13.22x |
| chat | hf:HuggingFaceTB/SmolLM3-3B | tam | 6.98x | 719 | 1395 | yes | 49 | 2.489 | 10.45x |
| chat | hf:HuggingFaceTB/SmolLM3-3B | tel | 7.23x | 734 | 1445 | yes | 48 | 2.637 | 11.07x |
| chat | hf:sarvamai/sarvam-m:fix_mistral_regex | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat | hf:sarvamai/sarvam-m:fix_mistral_regex | hin | 1.59x | 395 | 318 | yes | 64 | 0.372 | 1.56x |
| chat | hf:sarvamai/sarvam-m:fix_mistral_regex | kan | 2.36x | 442 | 473 | yes | 64 | 0.568 | 2.39x |
| chat | hf:sarvamai/sarvam-m:fix_mistral_regex | tam | 2.15x | 429 | 430 | yes | 64 | 0.511 | 2.15x |
| chat | hf:sarvamai/sarvam-m:fix_mistral_regex | tel | 2.08x | 425 | 416 | yes | 64 | 0.493 | 2.07x |
| chat | hf:sarvamai/sarvam-1 | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat | hf:sarvamai/sarvam-1 | hin | 1.10x | 366 | 219 | yes | 64 | 0.259 | 1.09x |
| chat | hf:sarvamai/sarvam-1 | kan | 1.46x | 388 | 292 | yes | 64 | 0.342 | 1.43x |
| chat | hf:sarvamai/sarvam-1 | tam | 1.15x | 369 | 231 | yes | 64 | 0.272 | 1.14x |
| chat | hf:sarvamai/sarvam-1 | tel | 1.12x | 367 | 223 | yes | 64 | 0.263 | 1.11x |
| chat_reply_en | gpt2 | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat_reply_en | gpt2 | hin | 6.60x | 696 | 200 | yes | 64 | 0.324 | 1.36x |
| chat_reply_en | gpt2 | kan | 12.18x | 1031 | 200 | yes | 64 | 0.410 | 1.72x |
| chat_reply_en | gpt2 | tam | 14.01x | 1140 | 200 | yes | 64 | 0.438 | 1.84x |
| chat_reply_en | gpt2 | tel | 11.23x | 974 | 200 | yes | 64 | 0.396 | 1.66x |
| chat_reply_en | o200k_base | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat_reply_en | o200k_base | hin | 1.43x | 386 | 200 | yes | 64 | 0.245 | 1.03x |
| chat_reply_en | o200k_base | kan | 2.11x | 426 | 200 | yes | 64 | 0.255 | 1.07x |
| chat_reply_en | o200k_base | tam | 1.89x | 414 | 200 | yes | 64 | 0.252 | 1.06x |
| chat_reply_en | o200k_base | tel | 1.75x | 405 | 200 | yes | 64 | 0.250 | 1.05x |
| chat_reply_en | hf:HuggingFaceTB/SmolLM3-3B | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat_reply_en | hf:HuggingFaceTB/SmolLM3-3B | hin | 2.27x | 436 | 200 | yes | 64 | 0.258 | 1.08x |
| chat_reply_en | hf:HuggingFaceTB/SmolLM3-3B | kan | 7.97x | 778 | 200 | yes | 64 | 0.345 | 1.45x |
| chat_reply_en | hf:HuggingFaceTB/SmolLM3-3B | tam | 6.98x | 719 | 200 | yes | 64 | 0.330 | 1.39x |
| chat_reply_en | hf:HuggingFaceTB/SmolLM3-3B | tel | 7.23x | 734 | 200 | yes | 64 | 0.334 | 1.40x |
| chat_reply_en | hf:sarvamai/sarvam-m:fix_mistral_regex | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat_reply_en | hf:sarvamai/sarvam-m:fix_mistral_regex | hin | 1.59x | 395 | 200 | yes | 64 | 0.247 | 1.04x |
| chat_reply_en | hf:sarvamai/sarvam-m:fix_mistral_regex | kan | 2.36x | 442 | 200 | yes | 64 | 0.259 | 1.09x |
| chat_reply_en | hf:sarvamai/sarvam-m:fix_mistral_regex | tam | 2.15x | 429 | 200 | yes | 64 | 0.256 | 1.07x |
| chat_reply_en | hf:sarvamai/sarvam-m:fix_mistral_regex | tel | 2.08x | 425 | 200 | yes | 64 | 0.255 | 1.07x |
| chat_reply_en | hf:sarvamai/sarvam-1 | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat_reply_en | hf:sarvamai/sarvam-1 | hin | 1.10x | 366 | 200 | yes | 64 | 0.240 | 1.01x |
| chat_reply_en | hf:sarvamai/sarvam-1 | kan | 1.46x | 388 | 200 | yes | 64 | 0.245 | 1.03x |
| chat_reply_en | hf:sarvamai/sarvam-1 | tam | 1.15x | 369 | 200 | yes | 64 | 0.240 | 1.01x |
| chat_reply_en | hf:sarvamai/sarvam-1 | tel | 1.12x | 367 | 200 | yes | 64 | 0.240 | 1.01x |
| long_input | gpt2 | eng | 1.00x | 1800 | 300 | yes | 50 | 0.852 | 1.00x |
| long_input | gpt2 | hin | 6.60x | 10204 | 1981 | **no (12185)** | - | - | - |
| long_input | gpt2 | kan | 12.18x | 18569 | 3654 | **no (22223)** | - | - | - |
| long_input | gpt2 | tam | 14.01x | 21310 | 4202 | **no (25512)** | - | - | - |
| long_input | gpt2 | tel | 11.23x | 17143 | 3369 | **no (20512)** | - | - | - |
| long_input | o200k_base | eng | 1.00x | 1800 | 300 | yes | 50 | 0.852 | 1.00x |
| long_input | o200k_base | hin | 1.43x | 2438 | 428 | yes | 36 | 1.518 | 1.78x |
| long_input | o200k_base | kan | 2.11x | 3460 | 632 | yes | 25 | 2.973 | 3.49x |
| long_input | o200k_base | tam | 1.89x | 3140 | 568 | yes | 28 | 2.454 | 2.88x |
| long_input | o200k_base | tel | 1.75x | 2930 | 526 | yes | 30 | 2.150 | 2.52x |
| long_input | hf:HuggingFaceTB/SmolLM3-3B | eng | 1.00x | 1800 | 300 | yes | 50 | 0.852 | 1.00x |
| long_input | hf:HuggingFaceTB/SmolLM3-3B | hin | 2.27x | 3706 | 681 | **no (4387)** | - | - | - |
| long_input | hf:HuggingFaceTB/SmolLM3-3B | kan | 7.97x | 12261 | 2392 | **no (14653)** | - | - | - |
| long_input | hf:HuggingFaceTB/SmolLM3-3B | tam | 6.98x | 10766 | 2093 | **no (12859)** | - | - | - |
| long_input | hf:HuggingFaceTB/SmolLM3-3B | tel | 7.23x | 11141 | 2168 | **no (13309)** | - | - | - |
| long_input | hf:sarvamai/sarvam-m:fix_mistral_regex | eng | 1.00x | 1800 | 300 | yes | 50 | 0.852 | 1.00x |
| long_input | hf:sarvamai/sarvam-m:fix_mistral_regex | hin | 1.59x | 2687 | 477 | yes | 33 | 1.816 | 2.13x |
| long_input | hf:sarvamai/sarvam-m:fix_mistral_regex | kan | 2.36x | 3844 | 709 | **no (4553)** | - | - | - |
| long_input | hf:sarvamai/sarvam-m:fix_mistral_regex | tam | 2.15x | 3524 | 645 | **no (4169)** | - | - | - |
| long_input | hf:sarvamai/sarvam-m:fix_mistral_regex | tel | 2.08x | 3422 | 624 | yes | 26 | 2.880 | 3.38x |
| long_input | hf:sarvamai/sarvam-1 | eng | 1.00x | 1800 | 300 | yes | 50 | 0.852 | 1.00x |
| long_input | hf:sarvamai/sarvam-1 | hin | 1.10x | 1944 | 329 | yes | 46 | 0.986 | 1.16x |
| long_input | hf:sarvamai/sarvam-1 | kan | 1.46x | 2489 | 438 | yes | 35 | 1.582 | 1.86x |
| long_input | hf:sarvamai/sarvam-1 | tam | 1.15x | 2030 | 346 | yes | 44 | 1.069 | 1.25x |
| long_input | hf:sarvamai/sarvam-1 | tel | 1.12x | 1973 | 335 | yes | 45 | 1.016 | 1.19x |
