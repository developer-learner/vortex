# Qwen4-35B-A3B as a daily driver: test report (Dec 4, 2026)

**Verdict:** Qwen4-35B-A3B (Unsloth UD-Q8_K_XL) is ready to be the daily driver.

- **Coding:** it passed all four real coding tasks and was faster overall than the current Qwen3.8 27B (24 min vs 31 min).
- **Speed:** it decodes at about 100 tok/s with MTP.
- **Tools and vision:** tool calls work in OpenCode, and it read screenshots without errors.
- **Following project rules:** it obeyed your blueprint's frozen-spec rules when they were present. Qwen3.8 27B ignored them.

## Setup

| Item | Value |
|---|---|
| Model | `unsloth/Qwen4-35B-A3B-GGUF`, `UD-Q8_K_XL`. Two files, both matching Hugging Face's sha256, plus `mmproj-F16.gguf`. |
| Location | `~/.lmstudio/models/unsloth/Qwen4-35B-A3B-GGUF/` |
| llama.cpp | **1.1.1-dev, commit 8b42ea7**, built from source with Metal in `~/src/llama.cpp`. Homebrew's 1.1.0 can't load it (`unknown pre-tokenizer type: 'qwen4'`). |
| Start | `~/.lmstudio/models/unsloth/Qwen4-35B-A3B-GGUF/start-qwen4.sh` serves `qwen4-35b-a3b` on `http://127.0.0.1:8300/v1`. It uses MTP depth 2, vision, a 128k context, and the thinking-mode sampling settings (temp 1.0, top_p 0.95, top_k 20, min_p 0). |
| OpenCode | `~/.config/opencode/opencode.jsonc` now has the `qwen4-local/qwen4-35b-a3b` and `vortex/Qwen3.8-27B-MLX-8bit` providers. The backup is `opencode.jsonc.bak-2026-12-04`. Project configs are untouched. |

## Speed (M5 Max, 128k context)

| MTP | Short prompt, decode | 8k prompt, prefill | 8k prompt, decode | Draft accept | Peak memory |
|---|---|---|---|---|---|
| off | 67 tok/s | 1,897 tok/s | 66 tok/s | n/a | 44.0 GB |
| depth 1 | 92 tok/s | 1,507 tok/s | 89 tok/s | 93% | 44.5 GB |
| **depth 2 (kept)** | **101 tok/s** | 1,458 tok/s | 88 tok/s | 74–79% | 44.6 GB |

- **MTP speed-up:** decode is 1.33–1.5× faster, at the cost of about 20% slower prefill.
- **Load time:** about 7 s, because the model is memory-mapped.

## Coding tasks (OpenCode, clean copy of linkbox, hidden grader tests)

| Task | Qwen4 35B-A3B | Qwen3.8 27B 8-bit |
|---|---|---|
| t1 JSON/CSV export endpoint | ✅ 1.5 min | ✅ 3.9 min |
| t2 Tag normalization + case-insensitive filter | ✅ 2.4 min | ✅ 5.0 min |
| t3 Auto-fetch page `<title>` (httpx, respx-mocked tests) | ✅ 15.1 min | ✅ 10.4 min |
| t4 SQL `limit`/`offset` pagination | ✅ 4.5 min | ✅ 11.4 min |
| **Total** | **4/4, 23.9 min** | **4/4, 30.6 min** |

**Anything odd:**
- No looping, no empty answers after thinking, and no malformed tool calls from either model.
- Both had a few tool calls blocked by my sandbox's command allowlist and worked around them.
- On t3, Qwen4 made 69 tool calls against Qwen3.8's 19. It spent them studying the `respx` library's source to write its mocks.
- Qwen4 wrote more tests on t4 (+169 lines vs +67).

**Round 1 (the repo with your blueprint's rules):**
- **Qwen4** refused t3 and t4. It cited the frozen PRD's out-of-scope list, the hash-pinned tests (INV-1/INV-4) and D-40, and proposed the TPM → refreeze path instead.
- **Qwen4 also caught a false premise of mine.** I had written "ordered by id ascending", but the frozen PRD says newest-first.
- **Qwen3.8 27B** coded straight through both tasks and ignored those rules.
- For Vortex/blueprint pipeline work, Qwen4's behavior is the safer one.

## Vision (`mmproj-F16`)
- **Result:** 13 of 13 details read correctly from two of your images. The spec card was `dmlx/docs/dmlx-benchmark.png` (7 values: GPU, parameter counts, layers, experts, vocab, D_C). The traceback was `rich-adoption/imgs/traceback.png` (6 values: exception, file:line, failing tuple `(1, 0)`, `result = 65536.0`, Python 3.8.3, branch `master`).
- **Image processing time:** 1.9 s for the 1,144-token spec card, 9 s for the 4,063-token traceback.
- **No comparison:** Qwen3-VL-30B isn't on this Mac.

## Where reality differed from the handoff
- **Current stack:** the daily driver is Qwen3.8 27B 8-bit (Vortex/oMLX), not Qwen3.6 27B. oMLX is 0.6.4, not 0.5.5. Qwen3-VL-30B isn't installed.
- **llama.cpp:** Homebrew 1.1.0 has `--ple` but not Qwen4 support (PR #33626), so I built it from source.
- **Lookup table:** it's the quant folder's second shard and loads on its own. `--ple` isn't needed when both files are present. The repo also has an `MTP/` folder, but the MTP head is already inside the main file.
- **Memory:** 44.6 GB at peak with a 128k context, against the handoff's 40.5 GB estimate.
- **`reasoning_effort` pitfall:** not reproduced. Putting it inside `chat_template_kwargs` returns HTTP 200 on this build, the same as the top-level field.
- **Speed:** Unsloth's ~91.7 tok/s (Q4) and 1.2–1.3× MTP gain hold up. Q8 with MTP depth 2 reached 101 tok/s, a 1.5× gain on short code.

## Addendum: Splash 1.7.6 vs llama.cpp (same Q8 files)

Splash was upgraded from 1.0 to 1.7.6 (`brew upgrade incoai/tap/splash`) and uses the DFlash2 draft model `RadixArk/Qwen4-35B-A3B-Dflash2` (0.8 GB, in `~/.lmstudio/models/RadixArk/`). Both servers were measured the same way: streaming from the client side, uncached prompts, 128K context, thinking off.

| | Short decode | 8k prefill | 8k decode | Memory | OpenCode tool test | 4 coding tasks |
|---|---|---|---|---|---|---|
| llama.cpp + MTP 2 | 101 tok/s | 1,584 tok/s | 91 tok/s | ~44 GB | 27 s | 4/4, 23.9 min |
| **Splash + DFlash2** | **234 tok/s** | **4,847 tok/s** | **188 tok/s** | **40 GB** | **9 s** | **4/4, 11.1 min** |

- **Vision on Splash:** 13 of 13 correct. Images were processed in 0.7 s and 5.8 s, against 1.9 s and 9 s on llama.cpp.
- **How Splash runs the model:** the 20.7 GB lookup table stays on the SSD (with a 336 MB cache) and the experts are held in memory. The KV cache defaults to int8, and Splash warns that outputs can vary from run to run. Correctness held up across all the tests.
- **Splash quirks:**
  - It answers only to the exact model ID it was started with. With the default `unsloth/…:UD-Q8_K_XL` ID, OpenCode hung, so start it with `--model local/qwen4-35b-a3b`.
  - With local files it won't fetch the draft model, so pass `--draft-model`.
  - Its thinking-off value is `reasoning_effort: "none"` (Qwen's `"off"` is rejected). `chat_template_kwargs.enable_thinking=false` works on both servers.
- **Vortex entry `qwen4-35b-a3b-splash`** (port 8301) is now the daily driver. It loads in about 9 s and uses 40 GB. Port 8001 is taken by `mtplx-qwen38-27b-optimized-quality`: a duplicate port makes Vortex fail at startup.
- **OpenCode:** the provider `splash/local/qwen4-35b-a3b` (:8301) is in the global config. Declaring a provider in a project's `opencode.json` made `opencode run` hang before it sent any request.
- **Vortex `ud` entry:** fixed to launch `start-qwen4.sh` on :8300. The original path was missing `unsloth/`, which looks like a Vortex discovery bug. The backup is `config/catalog.local.json.bak-2026-12-04`.
- **Identity quirk:** on both servers, Qwen4 refuses to "reply exactly: Qwen4 via Vortex OK", citing identity and "Chinese regulations". Neutral exact-reply prompts work fine.

**Recommendation:** use Splash for the daily driver. It's about 2× faster at decode and 3× faster at prefill, uses less memory, and had the same accuracy in these tests. Keep the llama.cpp `ud` entry as a fallback.

## Caveats
- **Small sample:** four tasks in one small Python project, one run each, so the timings are noisy.
- **The server doesn't run on its own:** it isn't in Vortex and doesn't start at login. Run `start-qwen4.sh` when you need it. It holds about 45 GB while running.
- **Rule-following in OpenCode:** the clean-copy results show coding skill only. Qwen4's rule-following showed up in round 1 and is a separate finding.
