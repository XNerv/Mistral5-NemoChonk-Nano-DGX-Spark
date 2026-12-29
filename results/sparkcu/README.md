# spark.cu + EAGLE-3 vs our vLLM recipe, one DGX Spark

Run 2026-12-28 on the same Spark, same weights, same 30 prompts (3 each of 10 types), temp 0, `reasoning_effort: low`, 600-token cap. Every prompt starts with a unique line so nothing comes from a prefix cache. Both servers ran the same fine-tune of Mistral 5 Nano (NemoChonk Nano 95B A7B Derisked), so numbers are not directly comparable with the stock-weight tables elsewhere in this repo.

![overview](charts/engines_overview.png)

![prompt types](charts/engines_prompt_types.png)

## 1 to 8 users

| Users | Throughput, all users (tok/s) vLLM / spark.cu | Decode per user (tok/s) vLLM / spark.cu | TTFT median (s) vLLM / spark.cu | TTFT p90 (s) vLLM / spark.cu | Auto score vLLM / spark.cu |
|---|---|---|---|---|---|
| 1 | 57.2 / **111.8** | 69.2 / **126.7** | 0.37 / **0.20** | 0.51 / **0.43** | 0.867 / **0.967** |
| 2 | 87.4 / **137.6** | 52.2 / **79.3** | 0.46 / **0.25** | 1.05 / **0.60** | 0.877 / **0.921** |
| 3 | n/a / **157.9** | n/a / **57.4** | n/a / **0.26** | n/a / **0.49** | n/a / **0.954** |
| 4 | 123.5 / **173.4** | 35.8 / **47.3** | 0.54 / **0.28** | 1.25 / **0.65** | 0.872 / **0.952** |
| 5 | n/a / **186.3** | n/a / **40.2** | n/a / **0.28** | n/a / **0.66** | n/a / **0.956** |
| 6 | n/a / **194.1** | n/a / **34.3** | n/a / **0.27** | n/a / **0.65** | n/a / **0.954** |
| 7 | n/a / **204.4** | n/a / **30.7** | n/a / **0.28** | n/a / **0.65** | n/a / **0.951** |
| 8 | 163.1 / **213.9** | 23.6 / **28.0** | 0.67 / **0.29** | 1.37 / **0.70** | 0.873 / **0.954** |

No request failed on either engine. vLLM was measured at 1, 2, 4 and 8 users only. The auto score gap comes mostly from the long story and essay prompts, where many answers hit the 600-token cap; it is not a quality ranking.

## Decode by prompt type (tok/s, median of 3 prompts at 1 user)

| Type | vLLM | spark.cu | vLLM, 8 users | spark.cu, 8 users |
|---|---|---|---|---|
| json | 78 | **155** | 27 | 27 |
| html | 77 | **151** | 26 | 29 |
| coding | 72 | **136** | 24 | 30 |
| format | 72 | **136** | 24 | 30 |
| sql | 62 | **127** | 22 | 27 |
| prose | 64 | **126** | 21 | 28 |
| narrative | 54 | **123** | 18 | 27 |
| reasoning | 74 | **120** | 26 | 28 |
| summary | 68 | **108** | 24 | 27 |
| math | 73 | **104** | 25 | 28 |

## Cold prefill (tok/s, best run at each size)

| Prompt | vLLM | spark.cu |
|---|---|---|
| 8K | 3,072 | **7,622** |
| 32K | 3,209 | **8,980** |
| 128K | 2,853 | **8,393** |
| 512K | n/a | **6,099** |

## KV pool

| | vLLM | spark.cu |
|---|---|---|
| Pool (tokens) | 5,075,656 | **6,291,456** |
| Full 1M-token chats | 4.8 (not filled in this test) | 6.0 (filled) |

spark.cu takes KV memory as it fills, so a pool size only means something once it has been filled. We filled it:

| Pool asked for | Test | Result |
|---|---|---|
| 6,291,456 | 6 requests of about 1.02M tokens sent at once, each with a hidden code | **6 of 6 codes right**, pool reached 6,126,016 tokens, lowest free memory 14.6 GB, 1,375 s in total |
| 8,388,608 | 8 requests of about 1.01M tokens sent at once | **does not fit**: 4 of 8 finished (codes right), then the memory guard stopped the server at 6.74M tokens with 10 GB free |

Both tests ran with nothing else on the Spark. If another model shares the box, use a smaller pool.

## How it was run

`scripts/bench_sweep.py` and `scripts/longctx.py` are the ones from `results/concurrency/`, patched to read spark.cu's metric names and `/tokenize` format and to add the unique first line. `scripts/kvfill.py` fills the pool with N long chats at once, each with its own hidden code. `scripts/make_compare.py` draws the charts, `compare.json` has the numbers behind them.

## v12 stock upgrade (not benchmarked here)

The tables above are historical measurements from the previous pinned engine and the Derisked
fine-tune. They are not v12 stock results. The installer now defaults to spark.cu `v12.0.0` with
DFlash2 v12 for the official stock checkpoint and applies the sparkDash aliases patch. Run the
API, memory, metrics and A/B validation steps on the Spark before publishing new numbers; see
`scripts/sparkcu/patches/README.md` for the aliases and validation notes.
