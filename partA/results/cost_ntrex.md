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
| chat | gpt2 | hin | 7.66x | 760 | 1532 | yes | 45 | 2.948 | 12.38x |
| chat | gpt2 | kan | 13.56x | 1114 | 2712 | yes | 27 | 8.424 | 35.37x |
| chat | gpt2 | tam | 16.20x | 1272 | 3240 | **no (4512)** | - | - | - |
| chat | gpt2 | tel | 12.70x | 1062 | 2539 | yes | 29 | 7.403 | 31.08x |
| chat | o200k_base | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat | o200k_base | hin | 1.61x | 397 | 323 | yes | 64 | 0.378 | 1.59x |
| chat | o200k_base | kan | 1.93x | 416 | 385 | yes | 64 | 0.454 | 1.91x |
| chat | o200k_base | tam | 2.09x | 425 | 418 | yes | 64 | 0.496 | 2.08x |
| chat | o200k_base | tel | 1.83x | 410 | 366 | yes | 64 | 0.430 | 1.81x |
| chat | hf:HuggingFaceTB/SmolLM3-3B | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat | hf:HuggingFaceTB/SmolLM3-3B | hin | 2.63x | 458 | 526 | yes | 64 | 0.640 | 2.69x |
| chat | hf:HuggingFaceTB/SmolLM3-3B | kan | 8.84x | 830 | 1767 | yes | 40 | 3.800 | 15.95x |
| chat | hf:HuggingFaceTB/SmolLM3-3B | tam | 7.97x | 778 | 1594 | yes | 44 | 3.146 | 13.21x |
| chat | hf:HuggingFaceTB/SmolLM3-3B | tel | 8.12x | 787 | 1624 | yes | 43 | 3.264 | 13.70x |
| chat | hf:sarvamai/sarvam-m:fix_mistral_regex | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat | hf:sarvamai/sarvam-m:fix_mistral_regex | hin | 1.84x | 411 | 369 | yes | 64 | 0.434 | 1.82x |
| chat | hf:sarvamai/sarvam-m:fix_mistral_regex | kan | 2.22x | 433 | 444 | yes | 64 | 0.530 | 2.22x |
| chat | hf:sarvamai/sarvam-m:fix_mistral_regex | tam | 2.34x | 440 | 468 | yes | 64 | 0.561 | 2.36x |
| chat | hf:sarvamai/sarvam-m:fix_mistral_regex | tel | 2.21x | 433 | 443 | yes | 64 | 0.528 | 2.22x |
| chat | hf:sarvamai/sarvam-1 | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat | hf:sarvamai/sarvam-1 | hin | 1.14x | 368 | 227 | yes | 64 | 0.268 | 1.12x |
| chat | hf:sarvamai/sarvam-1 | kan | 1.17x | 370 | 233 | yes | 64 | 0.274 | 1.15x |
| chat | hf:sarvamai/sarvam-1 | tam | 1.21x | 373 | 242 | yes | 64 | 0.284 | 1.19x |
| chat | hf:sarvamai/sarvam-1 | tel | 1.11x | 367 | 222 | yes | 64 | 0.262 | 1.10x |
| chat_reply_en | gpt2 | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat_reply_en | gpt2 | hin | 7.66x | 760 | 200 | yes | 64 | 0.341 | 1.43x |
| chat_reply_en | gpt2 | kan | 13.56x | 1114 | 200 | yes | 64 | 0.432 | 1.81x |
| chat_reply_en | gpt2 | tam | 16.20x | 1272 | 200 | yes | 64 | 0.472 | 1.98x |
| chat_reply_en | gpt2 | tel | 12.70x | 1062 | 200 | yes | 64 | 0.418 | 1.76x |
| chat_reply_en | o200k_base | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat_reply_en | o200k_base | hin | 1.61x | 397 | 200 | yes | 64 | 0.248 | 1.04x |
| chat_reply_en | o200k_base | kan | 1.93x | 416 | 200 | yes | 64 | 0.253 | 1.06x |
| chat_reply_en | o200k_base | tam | 2.09x | 425 | 200 | yes | 64 | 0.255 | 1.07x |
| chat_reply_en | o200k_base | tel | 1.83x | 410 | 200 | yes | 64 | 0.251 | 1.05x |
| chat_reply_en | hf:HuggingFaceTB/SmolLM3-3B | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat_reply_en | hf:HuggingFaceTB/SmolLM3-3B | hin | 2.63x | 458 | 200 | yes | 64 | 0.263 | 1.11x |
| chat_reply_en | hf:HuggingFaceTB/SmolLM3-3B | kan | 8.84x | 830 | 200 | yes | 64 | 0.359 | 1.51x |
| chat_reply_en | hf:HuggingFaceTB/SmolLM3-3B | tam | 7.97x | 778 | 200 | yes | 64 | 0.345 | 1.45x |
| chat_reply_en | hf:HuggingFaceTB/SmolLM3-3B | tel | 8.12x | 787 | 200 | yes | 64 | 0.348 | 1.46x |
| chat_reply_en | hf:sarvamai/sarvam-m:fix_mistral_regex | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat_reply_en | hf:sarvamai/sarvam-m:fix_mistral_regex | hin | 1.84x | 411 | 200 | yes | 64 | 0.251 | 1.05x |
| chat_reply_en | hf:sarvamai/sarvam-m:fix_mistral_regex | kan | 2.22x | 433 | 200 | yes | 64 | 0.257 | 1.08x |
| chat_reply_en | hf:sarvamai/sarvam-m:fix_mistral_regex | tam | 2.34x | 440 | 200 | yes | 64 | 0.259 | 1.09x |
| chat_reply_en | hf:sarvamai/sarvam-m:fix_mistral_regex | tel | 2.21x | 433 | 200 | yes | 64 | 0.257 | 1.08x |
| chat_reply_en | hf:sarvamai/sarvam-1 | eng | 1.00x | 360 | 200 | yes | 64 | 0.238 | 1.00x |
| chat_reply_en | hf:sarvamai/sarvam-1 | hin | 1.14x | 368 | 200 | yes | 64 | 0.240 | 1.01x |
| chat_reply_en | hf:sarvamai/sarvam-1 | kan | 1.17x | 370 | 200 | yes | 64 | 0.241 | 1.01x |
| chat_reply_en | hf:sarvamai/sarvam-1 | tam | 1.21x | 373 | 200 | yes | 64 | 0.242 | 1.01x |
| chat_reply_en | hf:sarvamai/sarvam-1 | tel | 1.11x | 367 | 200 | yes | 64 | 0.240 | 1.01x |
| long_input | gpt2 | eng | 1.00x | 1800 | 300 | yes | 50 | 0.852 | 1.00x |
| long_input | gpt2 | hin | 7.66x | 11788 | 2298 | **no (14086)** | - | - | - |
| long_input | gpt2 | kan | 13.56x | 20643 | 4069 | **no (24712)** | - | - | - |
| long_input | gpt2 | tam | 16.20x | 24597 | 4859 | **no (29456)** | - | - | - |
| long_input | gpt2 | tel | 12.70x | 19343 | 3809 | **no (23152)** | - | - | - |
| long_input | o200k_base | eng | 1.00x | 1800 | 300 | yes | 50 | 0.852 | 1.00x |
| long_input | o200k_base | hin | 1.61x | 2722 | 484 | yes | 32 | 1.873 | 2.20x |
| long_input | o200k_base | kan | 1.93x | 3190 | 578 | yes | 27 | 2.548 | 2.99x |
| long_input | o200k_base | tam | 2.09x | 3435 | 627 | yes | 25 | 2.940 | 3.45x |
| long_input | o200k_base | tel | 1.83x | 3044 | 549 | yes | 29 | 2.310 | 2.71x |
| long_input | hf:HuggingFaceTB/SmolLM3-3B | eng | 1.00x | 1800 | 300 | yes | 50 | 0.852 | 1.00x |
| long_input | hf:HuggingFaceTB/SmolLM3-3B | hin | 2.63x | 4244 | 789 | **no (5033)** | - | - | - |
| long_input | hf:HuggingFaceTB/SmolLM3-3B | kan | 8.84x | 13553 | 2651 | **no (16204)** | - | - | - |
| long_input | hf:HuggingFaceTB/SmolLM3-3B | tam | 7.97x | 12255 | 2391 | **no (14646)** | - | - | - |
| long_input | hf:HuggingFaceTB/SmolLM3-3B | tel | 8.12x | 12483 | 2437 | **no (14920)** | - | - | - |
| long_input | hf:sarvamai/sarvam-m:fix_mistral_regex | eng | 1.00x | 1800 | 300 | yes | 50 | 0.852 | 1.00x |
| long_input | hf:sarvamai/sarvam-m:fix_mistral_regex | hin | 1.84x | 3067 | 553 | yes | 29 | 2.335 | 2.74x |
| long_input | hf:sarvamai/sarvam-m:fix_mistral_regex | kan | 2.22x | 3630 | 666 | **no (4296)** | - | - | - |
| long_input | hf:sarvamai/sarvam-m:fix_mistral_regex | tam | 2.34x | 3809 | 702 | **no (4511)** | - | - | - |
| long_input | hf:sarvamai/sarvam-m:fix_mistral_regex | tel | 2.21x | 3622 | 664 | **no (4286)** | - | - | - |
| long_input | hf:sarvamai/sarvam-1 | eng | 1.00x | 1800 | 300 | yes | 50 | 0.852 | 1.00x |
| long_input | hf:sarvamai/sarvam-1 | hin | 1.14x | 2005 | 341 | yes | 44 | 1.048 | 1.23x |
| long_input | hf:sarvamai/sarvam-1 | kan | 1.17x | 2051 | 350 | yes | 43 | 1.093 | 1.28x |
| long_input | hf:sarvamai/sarvam-1 | tam | 1.21x | 2118 | 364 | yes | 42 | 1.160 | 1.36x |
| long_input | hf:sarvamai/sarvam-1 | tel | 1.11x | 1967 | 333 | yes | 45 | 1.010 | 1.18x |
