## B1: KV-cache capacity

```
KV bytes/token = 2 x 28 layers x 8 KV heads x 128 x 2 B = 114,688 B (112 KiB)
weights        = 4.2B params x 2 B = 8.40 GB
KV pool        = 24 GB x 0.92 - 8.40 GB weights - 1.6 GB overhead = 12.08 GB
one 4096-token sequence = 469.8 MB
sequences that fit = 12.08 GB / 469.8 MB = 25.72 -> 25 at full length

check: using 24 Q heads instead of 8 KV heads -> 8.6 fit (3x too few)
check: reading 24 GB as GiB -> 29.2 fit
```

Reconciliation with bench_log.csv (predicted from the numbers above):

| batch | prompt+gen | KV needed / pool | logged kv_cache_util | predicted preempted | logged preempted_seqs |
|---|---|---|---|---|---|
| 1 | 768 | 0.01 | 0.01 | 0 | 0 |
| 2 | 768 | 0.01 | 0.01 | 0 | 0 |
| 4 | 768 | 0.03 | 0.03 | 0 | 0 |
| 8 | 768 | 0.06 | 0.06 | 0 | 0 |
| 16 | 768 | 0.12 | 0.12 | 0 | 0 |
| 32 | 768 | 0.23 | 0.23 | 0 | 0 |
| 64 | 768 | 0.47 | 0.47 | 0 | 0 |
| 4 | 4096 | 0.16 | 0.16 | 0 | 0 |
| 8 | 4096 | 0.31 | 0.31 | 0 | 0 |
| 16 | 4096 | 0.62 | 0.62 | 0 | 0 |
| 24 | 4096 | 0.93 | 0.93 | 0 | 0 |
| 32 | 4096 | 1.24 | 0.97 | 7 | 7 |
| 48 | 4096 | 1.87 | 0.97 | 23 | 23 |

## B3: reported_tok_s vs goodput

| batch | prompt | reported_tok_s | N x (prompt+gen) / wall | goodput N x gen / wall |
|---|---|---|---|---|
| 1 | 512 | 70.2 | 70.2 | 23.4 |
| 2 | 512 | 132.3 | 132.3 | 44.1 |
| 4 | 512 | 261.0 | 261.0 | 87.0 |
| 8 | 512 | 495.4 | 495.5 | 165.2 |
| 16 | 512 | 883.2 | 883.4 | 294.5 |
| 32 | 512 | 1489.6 | 1489.5 | 496.5 |
| 64 | 512 | 2267.3 | 2267.2 | 755.7 |
| 4 | 3584 | 565.4 | 565.4 | 70.7 |
| 8 | 3584 | 902.6 | 902.7 | 112.8 |
| 16 | 3584 | 1311.4 | 1311.5 | 163.9 |
| 24 | 3584 | 1607.4 | 1607.3 | 200.9 |
| 32 | 3584 | 1384.0 | 1383.9 | 173.0 |
| 48 | 3584 | 1298.5 | 1298.5 | 162.3 |

```
batch 24, long prompts:
  way 1 (requests x gen_len / wall_clock) = 24 x 512 / 61.16 s = 200.9 tok/s
  way 2 (latency columns only) = 24 x 512 / (24 x 500.5 ms + 511 x 96.07 ms = 61.10 s) = 201.1 tok/s
  the counter: 1607.4 x 512/4096 = 200.9 tok/s

batch 16 short: reported 883.2 tok/s, goodput 294.5 tok/s
batch 16 long: reported 1311.4 tok/s, goodput 163.9 tok/s
highest reported_tok_s in the log: 2267.3 (batch 64, prompt 512)
batch 48 is already in the log: reported 1298.5, goodput 162.3 tok/s

data check: e2e_ms_p95 is longer than the whole run's wall_clock_s in 12 of 13 rows (a request cannot outlast the run it is in)
```

## B2: predicted effect of capping concurrency at 24

Identical requests finish together, so a cap of C runs the batch in waves:
full waves of C, then one smaller wave. Each wave's time is read from the
measured row with that batch size (no extrapolation).

| batch | measured wall (s) | waves | predicted wall (s) | goodput now | goodput capped | change |
|---|---|---|---|---|---|---|
| 32 | 94.71 | 24+8 | 97.46 | 173.0 | 168.1 | -2.8% |
| 48 | 151.41 | 24+24 | 122.32 | 162.3 | 200.9 | +23.8% |

## B2: which cap? every cap whose waves all have a measured row

| batch | cap | waves | predicted wall (s) | goodput | vs no cap |
|---|---|---|---|---|---|
| 32 | 4 | 4+4+4+4+4+4+4+4 | 231.84 | 70.7 | -59.1% |
| 32 | 8 | 8+8+8+8 | 145.20 | 112.8 | -34.8% |
| 32 | 16 | 16+16 | 99.94 | 163.9 | -5.2% |
| 32 | 24 | 24+8 | 97.46 | 168.1 | -2.8% |
| 48 | 4 | 4+4+4+4+4+4+4+4+4+4+4+4 | 347.76 | 70.7 | -56.5% |
| 48 | 8 | 8+8+8+8+8+8 | 217.80 | 112.8 | -30.5% |
| 48 | 16 | 16+16+16 | 149.91 | 163.9 | +1.0% |
| 48 | 24 | 24+24 | 122.32 | 200.9 | +23.8% |
| 48 | 32 | 32+16 | 144.68 | 169.9 | +4.7% |
