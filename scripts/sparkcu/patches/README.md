# spark.cu v12 sparkDash compatibility patch

`sparkdash-aliases-v12.patch` targets spark.cu `v12.0.0` at commit
`ec12ecead8182401eb5ea7a41566a8206ce788d8`. The installer applies it after checkout and
removes it before changing refs, so rollback and repeated installs remain possible.

The patch adds vLLM-compatible aliases for metrics consumed by MiaAI-Lab/sparkDash:

- `vllm:cache_config_info` with `kv_cache_size_tokens` and `kv_cache_memory_bytes`.
  Bytes are computed from the engine's actual trunk/MTP KV layout.
- `vllm:prefix_cache_hits_total` and `vllm:prefix_cache_queries_total`, using the
  same token-granular semantics as vLLM.
- `vllm:prompt_tokens_by_source_total` with `local_compute`, `local_cache_hit`, and
  `external_kv_transfer` sources.
- `vllm:spec_decode_num_accepted_tokens_total` and
  `vllm:spec_decode_num_draft_tokens_total` from the native MTP counters.
- `vllm:request_success_total` with `stop`, `error`, and `abort` series computed from
  the engine's success/error/cancellation totals, so the dashboard's success/failure
  calculation remains correct even when cancellation has another finish reason.
- `vllm:num_preemptions_total` as zero (spark.cu does not preempt requests), and the
  legacy `vllm:gpu_cache_usage_perc` alias.
- `vllm:request_time_per_output_token_seconds`, computed as each request's mean
  decode latency divided by its completion tokens.
- `vllm:inter_token_latency_seconds`, measured from the actual intervals between
  token emissions in `HttpServer::dispatch_generation` (not from an average).

Aliases are suppressed when the metrics namespace is `vllm`, matching the upstream
duplicate-suppression rule; use the default `spark_cu` namespace for sparkDash
compatibility.

Validation performed in the Windows workspace: the patch was applied to a clean
`v12.0.0` worktree, reversed and reapplied, and `git diff --check` passed. Python/Bash
syntax checks and metrics compatibility tests also passed. A CUDA build and live Spark
tests still need to be run on the DGX Spark.
