# Five one-try demos made by Mistral 5 Nano

Each page was written by Nano running on one DGX Spark (spark.cu + EAGLE-3, the setup in `scripts/sparkcu/`, `reasoning_effort: high`). The weights were the Derisked fine-tune, not the stock checkpoint. One try each, and nobody fixed the code, so the broken ones are here as they came out. Open the `.html` files in Chrome. Demos 1 and 3 load Three.js from the internet.

| Demo | Tokens | Time | Result |
|---|---|---|---|
| [Voxel island](1_voxel_island.html) ([prompt](prompts/1_voxel_island.txt)) | 19,361 | 182 s | Works by day. Night is almost black. |
| [Black hole](2_black_hole.html) ([prompt](prompts/2_black_hole.txt)) * | 12,032 | 128 s | Works. Stars show through the disk in spots. |
| [Marble machine](3_marble_machine.html) ([prompt](prompts/3_marble_machine.txt)) * | 24,515 | 244 s | Broken. Nothing moves: it mixes milliseconds and seconds. |
| [Four seasons train](4_four_seasons_train.html) ([prompt](prompts/4_four_seasons_train.txt)) * | 22,847 | 214 s | Broken. It declares the variable `blend` twice, so the main script never runs. |
| [Sonar submarine](5_sonar_sub.html) ([prompt](prompts/5_sonar_sub.txt)) | 23,251 | 224 s | Half works. It calls two functions it never wrote, so the game freezes. |

\* spark.cu's repetition guard ended these three replies in the middle of a line. We sent Nano its own unfinished reply through `/v1/completions`, which runs without that guard, and it continued from the same token. To avoid the cut, start the server with `EXTRA=--no-think-guard`.
