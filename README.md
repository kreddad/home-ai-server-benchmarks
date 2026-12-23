<p align="center"><img src="images/banner.svg" alt="1080 Ti vs 48 AI models: GTX 1080 Ti 11 GB, 2x Xeon E5-2660 v4, 128 GB, Unraid" width="900"></p>

<p align="center">
<img alt="GPU" src="https://img.shields.io/badge/GPU-GTX%201080%20Ti%2011%20GB-76b900">
<img alt="Arch" src="https://img.shields.io/badge/arch-Pascal%20sm__61-555555">
<img alt="CPU" src="https://img.shields.io/badge/CPU-2x%20Xeon%20E5--2660%20v4-0071c5">
<img alt="RAM" src="https://img.shields.io/badge/RAM-128%20GB%20DDR4-555555">
<img alt="OS" src="https://img.shields.io/badge/OS-Unraid%207.3-f15a2c">
<img alt="Engines" src="https://img.shields.io/badge/engines-ik__llama.cpp%20%7C%20llama.cpp%20%7C%20Ollama%20%7C%20ComfyUI-257de0">
<img alt="Tested" src="https://img.shields.io/badge/tested-Nov%E2%80%93Dec%202026-555555">
</p>

# GTX 1080 Ti in 2026: I Tested 48 AI Models on This 2017 GPU 🔥

### Which ones still run well on 11 GB? Real speeds, failures and fixes, plus image, video and 3D

> **🆕 Update, 21 December 2026:** a newer engine is much faster on this same card. With [Strata](https://github.com/Niko1221/Strata), a Qwen4 35B model reached **72 tokens/s**, against about 31 with ik_llama.cpp below. The model files differ, so this compares setups. **[See the new GTX 1080 Ti test with charts →](https://github.com/kreddad/strata-unraid-benchmark)**

This is a log of running local LLMs, image and video models, 3D-character tools and voice models on one old home server with a **single 11 GB Pascal GPU**. The tests ran between 13 November and 15 December 2026.

Every number here was copied from a result file that the test scripts wrote. Each table names the file it came from, and the full tables are in [`data/`](data/) as CSV. Where a test never ran, failed, or its output is unreliable, this report says so instead of filling in a value. Nothing was re-measured for this write-up.

**Jump to:** [Results](#at-a-glance) · [Problems and fixes](#problems-we-hit-and-what-we-solved) · [Software and models](#software-and-models-we-used) · [Feedback](#we-want-your-feedback)

## At a glance

*These answers are from before the Strata test.*

| Question | Answer (measured) | Source |
|---|---|---|
| Fastest smart model on this card | **Qwen 4 35B-A3B UD-IQ4_XS on ik_llama.cpp: 31.4 tok/s** (29–30 in daily use) | unsloth2.md, inkling.log |
| Best engine for big MoE models on Pascal | **ik_llama.cpp**: 24.2 vs 15.3 tok/s (mainline llama.cpp), same model and settings | qwen4-engines3.md |
| llama.cpp vs Ollama | llama.cpp faster on most models that fit (+33% to +954%), slower on a few (Gemma 4) | llamacpp-all.md |
| Biggest model that was still usable | gpt-oss-120b on Ollama: ~10.5 tok/s, 17 min cold load from HDD | latest.md, 20261115-0256.md |
| What is too slow | 70B dense (0.2 tok/s), 27B dense (2.8–5.7 tok/s), 763B at IQ1 (~0 tok/s) | 20261115-0256.md, llamacpp-all.md, deepseek-v41.md |
| Do draft/MTP tricks help? | Not with ik_llama.cpp on 11 GB with MoE offload (they did help later with Strata): −21% to +2%, and the +2% MTP run failed 30k recall | unsloth3.md |
| Image / video | FLUX Klein 1 MP in 2.2 min, H3 Image 1 MP in 2.5 min, H3 video 2 s in 5.5 min | create-test.log |

**Short version:** on an 11 GB GTX 1080 Ti with lots of system RAM, the useful models are **35B mixture-of-experts (MoE) models at about 4 bits**. Keep attention and some expert layers on the GPU and the rest of the experts on the CPU. With **ik_llama.cpp**, Qwen 4 35B-A3B (UD-IQ4_XS) writes at **~29–31 tok/s** and Qwen 3.6 35B-A3B at **~29–30 tok/s**. Mainline llama.cpp gets 15–20 tok/s on the same Qwen 4 setup, and Ollama about 10–19. Dense 27B+ models and anything that has to live mostly in RAM are too slow to use.

## Problems we hit, and what we solved

| Problem | Result | What we did |
|---|---|---|
| Long prompts ran out of card memory | ✅ Solved | Lowered `ubatch` from 2048 to 1024 |
| The engine shut down just as a request arrived | ✅ Solved | Mark the request as active before the engine starts |
| One failed load blocked the model for good | ✅ Solved | Retry after 5 minutes, and free the image tool's memory first |
| New PyTorch builds do not support this card | ✅ Solved for voice | Used the cu126 build instead of cu128 |
| 3D characters failed | 🟡 Partly | The native path works in 8–10 minutes. The low-poly path is still broken |
| Guess-ahead (MTP) did not help | ✅ Solved later | No gain with ik_llama.cpp, but it helped with [Strata](https://github.com/kreddad/strata-unraid-benchmark) |
| 3D rigging tools | ❌ Open | They need `flash_attn`, which has no Pascal build |
| Wan 2.2 video and voice speed | ❌ Not measured | No timings yet |

Details are in [section 5](#5-lessons-for-pascal-and-11-gb-cards).

## Contents

1. [Hardware](#1-hardware)
2. [How the models are served](#2-how-the-models-are-served)
3. [LLM benchmarks](#3-llm-benchmarks): [Ollama sweep](#31-ollama-sweep-every-installed-model-every-placement-2-december-2026) · [llama.cpp vs Ollama](#32-llamacpp-vs-ollama-and-other-models-15-november--15-december-2026) · [Qwen 3.6](#33-qwen-36-35b-a3b-tuning) · [Qwen 4](#34-qwen-4-35b-a3b-xs--xl--ollama) · [Abliterated Qwen 4](#35-abliterated-qwen-4-variants)
4. [Image, video, 3D and voice pipelines](#4-image-video-3d-and-voice-pipelines)
5. [Lessons for Pascal and 11 GB cards](#5-lessons-for-pascal-and-11-gb-cards)
6. [Gaps and caveats](#6-gaps-and-caveats)
7. [Files](#7-files)

---

## 1. Hardware

| Part | What it is | Source |
|---|---|---|
| Chassis | Lenovo ThinkServer RD350 | `dmidecode` |
| CPU | 2 × Intel Xeon E5-2660 v4 (14 cores / 28 threads each, 56 threads total, 2.0 GHz base / 3.2 GHz max, 2 NUMA nodes) | `lscpu` |
| RAM | 128 GB DDR4-2400 (8 × 16 GB, 8 slots empty); the OS reports 125 GB | `dmidecode`, `free` |
| GPU | NVIDIA GeForce **GTX 1080 Ti, 11 GB** (11264 MiB), Pascal, compute capability **6.1**, 250 W limit, PCIe 3.0 x16 | `nvidia-smi` |
| Driver | 580.173.02 (reports CUDA 13.0) | `nvidia-smi` |
| SSD (cache pool) | Crucial BX500 2 TB SATA SSD; holds the model files since 2 December 2026 | `lsblk` |
| Array | 7 × 1 TB 2.5" Seagate HDDs: 6 data disks plus parity, about 5.5 TB usable | `lsblk`, `df` |
| OS | Unraid 7.3.2, Docker 29.5.3 | `/etc/unraid-version` |

Why this hardware matters:

- **11 GB of VRAM** decides almost everything. A 35B MoE at Q4 is 21–36 GB, so most of it has to stay in system RAM.
- **Pascal (sm_61)** has no tensor cores and no fast int8/fp8 path. **CUDA 13 dropped Pascal**, and many prebuilt PyTorch wheels (cu128) contain no sm_61 kernels. See §5.
- **Two older Xeons** give plenty of memory bandwidth for MoE experts kept on the CPU, but each core is slow. Large dense models running on the CPU are very slow (§3.1).

## 2. How the models are served

```
apps (agent UI, coding agent, chat UI, trading agents, studio UI)
        │  OpenAI-compatible HTTP
        ▼
 ┌─────────────────────────────┐      ┌───────────────────────────────┐
 │ "front door" proxy (Python) │ ───► │ ik_llama.cpp engine (Qwen 4)  │  started on demand,
 │  one per model family       │      │ ik_llama.cpp engine (Qwen 3.6)│  stops after 600 s idle
 └─────────────────────────────┘      └───────────────────────────────┘
        │ everything else (other presets / models)
        ▼
 mainline llama.cpp router (server-cuda image, models.ini presets, --sleep-idle 600)
 Ollama instances (older apps / Ollama-API clients)
 ComfyUI (image/video/3D) · ComfyUI "H3" instance (newer ComfyUI, cu126 torch)
 VoiceStudio (TTS / voice clone, torch rebuilt for cu126)
 + a GPU "arbiter" script that unloads one GPU user before another loads
```

- **ik_llama.cpp front doors.** A small Python proxy sits in front of each Qwen family. It starts an ik_llama.cpp container for `qwen4*` / `qwen3.6*` requests and passes every other preset to the mainline llama.cpp router. It also exposes a fake `/models` status so the GPU arbiter keeps working. ik has no unified KV cache, so the front door doubles `--ctx-size` and runs `--parallel 2`, which gives each chat the full 64k window.

  The live ik arguments are `--jinja --parallel 2 --ctx-size 131072 --batch-size 2048 --ubatch-size 1024 --cache-type-k q8_0 --cache-type-v q8_0 --flash-attn on --n-cpu-moe 32`, plus sampling defaults of temp 0.7, top-p 0.8, top-k 20 and presence-penalty 1.5.
- **Mainline llama.cpp router** (`ghcr.io/ggml-org/llama.cpp:server-cuda`) uses a `models.ini` with one section per model. The defaults are `parallel 2`, flash-attn on, q8_0 KV, batch 2048, and `n-cpu-moe` set per model.
- **Ollama.** In November several Ollama instances served the apps. They were measured in §3.1 and are mostly replaced now.
- **ComfyUI H3** is a second ComfyUI on newer code with cu126 torch. It runs FLUX Klein, the H3 image/video models, Wan 2.2 and the 3D-character pipeline. A `pascal-compat` custom node turns off int8 matmul and de-quantizes the weights instead.
- **VoiceStudio** handles voice cloning, voice design and TTS. Its torch was swapped for a cu126 build (§5).
- **GPU arbiter.** Only one big GPU user fits at a time. A watcher script stops or unloads one engine (or frees ComfyUI's VRAM through `/free`) before another loads.

---

## 3. LLM benchmarks

How to read the tables:

- **Write tok/s** is the generation speed of a long answer, which is the speed you feel while reading.
- **Puzzle tok/s** is the generation speed on a short reasoning prompt. In the December ik tests this column holds a *code* prompt instead.
- **Read tok/s** is prompt processing. On the llama.cpp result pages, the "read" value for the short test prompt is tiny (often 1–9) and **does not show real prompt speed**, so it is left out. Read speeds are quoted only where a long prompt (4k–30k tokens) was used.
- Unless a row says otherwise, llama.cpp rows use flash-attn on, a q8_0 KV cache and an 8k context.
- **n-cpu-moe N** means the expert weights of the first N layers stay in CPU RAM. Everything else is on the GPU.

### 3.1 Ollama sweep: every installed model, every placement (2 December 2026)

<img src="images/placement.svg" alt="Bar chart: Ollama write speed by placement. qwen2.5 7B 45.7 on GPU, 12.9 at 75% GPU, 7.9 at 50%, 6.5 CPU only. gemma4 12B 42.2, 16.4, 9.5, 5.0. ministral-3 14B 28.9, 9.1, 5.2, 2.9." width="900">

*Source: `results/latest.md` (run `20261202-2133.jsonl`, 361 tests).* The test is one trading-agent step: read a ~6,000-token report, then write up to 300 tokens with thinking off. Each model ran in five placements: `auto`, `gpu`, `hybrid75`, `hybrid50` and `cpu`. The full table (48 models) is in [`data/ollama-sweep-2026-12-02.csv`](data/ollama-sweep-2026-12-02.csv). Selected rows:

| Model | Size GB | Best placement | GPU share | Read tok/s | Write tok/s | Step s |
|---|---|---|---|---|---|---|
| qwen2.5:0.5b | 0.4 | gpu | 100% | 7560 | 205.1 | 2.2 |
| gemma4:e4b | 9.6 | gpu | 100% | 1937 | 56.3 | 7.5 |
| qwen2.5:7b-instruct-q4_K_M | 4.7 | auto | 100% | 893 | 45.8 | 13.1 |
| gpt-oss:20b | 13.8 | auto | ? | 1077 | 25.1 | 16.9 |
| qwen3-coder:30b | 18.6 | auto | 97% | 677 | 22.5 | 16.5 |
| gemma4:26b-a4b-it-mtp-q4_K_M | 18.7 | auto | 80% | 659 | 30.7 | 18.5 |
| qwen3.5:35b-a3b-q4_K_M | 22.1 | auto | 97% | 608 | 27.1 | 20.2 |
| qwen3.6:35b | 22.6 | auto | 97% | 595 | 16.7 | 27.7 |
| qwen3:14b-q4_K_M | 9.3 | auto | 80% | 411 | 9.2 | 37.5 |
| **gpt-oss:120b** | 65.4 | auto | 87% | 243 | 10.4 | 50.7 |
| qwen3.5:122b | 81.4 | auto | 12% | 213 | 8.8 | 60.6 |
| qwen3.8:27b (dense) | 17.7 | auto | ? | 192 | 4.7 | 93.6 |
| qwen3-next:80b | 50.4 | cpu | 0% | 60 | 7.4 | 137.2 |

The "?" cells show `?` in the source file, because that Ollama instance did not report the GPU share.

70B dense models on Ollama (`results/20261115-0256.md`): **llama3.3:70b-instruct-q4_K_M wrote at 0.2 tok/s** (20% on the GPU, 1169 s per step) and **deepseek-r1:70b at 0.2 tok/s** (1946 s per step). Both are unusable.

**gpt-oss-120b.** Ollama measured it at 10.4–10.7 tok/s write (`latest.md`, `20261115-0256.md`), with a 1020 s cold load from HDD. A separate tuning note records ~10.5 tok/s at 10 threads, using 61 of a 64 GB container RAM cap at 32k context. Mainline llama.cpp could not start it from the Ollama blob (`new-hf-models.md`). The model was deleted afterwards.

**Same model, different Ollama instance:** qwen3.6:35b wrote at 16.7 tok/s on the main instance but **2.1 tok/s** on an instance limited to 20 CPUs and 64 GB (`latest.md`). Container CPU and RAM limits can cost far more speed than any tuning flag gains.

### 3.2 llama.cpp vs Ollama, and other models (15 November – 15 December 2026)

*Sources: `llamacpp-all.md`, `new-hf-models.md`, `more-models.md`, `new-models.md`, `new-candidates.md`, `flint-qwen27b.md`, `deepseek-v41.md`, `inkling.log`, `magnitude.log`.* Full table: [`data/llamacpp-models.csv`](data/llamacpp-models.csv).

<img src="images/models-ranked.svg" alt="Bar chart: best measured write speed per model 14B and larger, from deepseek-coder-v2 16B at 49.6 tok/s down to llama3.3 70B dense at 0.2 tok/s." width="900">

llama.cpp "auto-fit" (flash-attn, q8 KV) beat Ollama on almost every model that loaded:

| Model | llama.cpp write tok/s | Ollama write tok/s (same run) | Gain |
|---|---|---|---|
| deepseek-coder-v2:16b | 49.56 | 4.7 | +954% |
| deepseek-r1:14b | 29.06 | 8.6 | +238% |
| qwen2.5:14b | 28.98 | 8.7 | +233% |
| qwen3:14b-q4_K_M | 29.13 | 8.9 | +227% |
| nemotron-3.5-lightning:30b | 22.01 | 16.1 | +37% |
| qwen3.6:35b | 22.44 | 16.9 | +33% |
| qwen3-coder:30b | 23.85 | 22.0 | +8% |
| gemma4:12b | 25.22 | 45.6 | **−45%** |
| gemma4:26b-a4b-it-mtp | 17.59 | 27.1 | **−35%** |
| qwen3-next:80b | 7.213 | 12.6 | **−43%** |
| qwen3.8:27b | 2.796 | 5.7 | **−51%** |

*(`llamacpp-all.md`, 15 November.)* llama.cpp could not load the Ollama-format blobs of many newer models (gemma3:4b, ministral-3, qwen3.5 9b/27b/35b, gpt-oss:20b, devstral-small-2, glm-4.7-flash). Use the Hugging Face GGUFs for those.

<details><summary><b>Other models tested on llama.cpp (18 rows): click to expand</b></summary>

Other models (mainline llama.cpp unless noted):

| Model | Quant | Setup | Write | Puzzle/code | GPU MiB | Source |
|---|---|---|---|---|---|---|
| LFM2.5-24B-A2B | Q4_K_M | auto-fit | 37.65 | 34.65 | – | more-models.md |
| Qwen3.6-35B-A3B | UD-Q4_K_XL | auto-fit + MTP | 31.45 | 33.24 | – | new-hf-models.md |
| gemma-4-26B (QAT) | q4_0 | auto-fit | 29.65 | 30.73 | – | new-hf-models.md |
| flint-v1.1 (40B, 2.5B active) | UD-Q4_K_XL | auto-fit | 27.50 | 27.56 | 10161 | flint-qwen27b.md |
| Nemotron-3.5-Lightning-30B-A3B | UD-Q4_K_XL | auto-fit | 24.35 | 24.61 | 9735 | new-candidates.md |
| Qwen3.8-35B-A3B | Q4_K_M | auto-fit | 21.05 | 25.80 | – | new-hf-models.md |
| Gemma 4 26B-A4B MTP | Q4 | 16 layers' experts on CPU | 20.64 | 23.84 | 10835 | new-models.md |
| Qwen3.8-27B (dense) | UD-Q2_K_XL | auto-fit | 15.14 | 17.29 | 9933 | flint-qwen27b.md |
| Qwen3-Coder-Next | UD-Q4_K_XL | auto-fit | 14.23 | 17.53 | 10089 | new-candidates.md |
| K2-Horizon-MoVA-36B-A4B | Q4_K_M | auto-fit | 13.68 | 13.33 | – | new-hf-models.md |
| Qwen4-35B-A3B on Magnitude (Vulkan) | UD-IQ4_XS | default | 12.37 | 15.12 | 9080 | magnitude.log |
| Inkling 2 Mini | IQ4_XS | llama.cpp b13258, n-cpu-moe 16 | 10.90 | 10.97 | 9075 | inkling.log |
| Inkling-2-Mini | UD-Q4_K_XL | auto-fit | 9.099 | 9.315 | 9885 | new-candidates.md |
| Qwen3.8-27B (dense) | UD-IQ3_XXS | auto-fit | 8.268 | 9.418 | 10089 | flint-qwen27b.md |
| Qwen3.8-Flash-Next | UD-Q3_K_XL | auto-fit | 6.978 | 8.559 | 9923 | new-candidates.md |
| Leanstral-1.5-119B-A6B | Q4_K_M | auto-fit | 4.053 | 7.997 | – | more-models.md |
| Ling-3.0-flash | Q4_K_M | auto-fit | 1.369 | 3.385 | – | more-models.md |
| DeepSeek V4.1 Flash (763B) | UD-IQ1_S, 217 GB on HDD | experts in RAM/disk | 0.0 | – | – | deepseek-v41.md (25 min load, 0.27 tok/s read) |

</details>

Inkling 2 Mini also **failed the 24k-token recall test**. It read the prompt at 217 tok/s, against 586 for Qwen 4 XS in the same run (`inkling.log`).

### 3.3 Qwen 3.6 35B-A3B tuning

*File: unsloth `Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf` (22 GB) plus its MTP head. Full table: [`data/qwen36-35b-tuning.csv`](data/qwen36-35b-tuning.csv).*

<details><summary><b>Every Qwen 3.6 tuning run (14 rows): click to expand</b></summary>

| Date | Engine | Setup | Write | Puzzle | GPU MiB | Source |
|---|---|---|---|---|---|---|
| 11-13 | Ollama | 6 threads (8 → 25, 10 → 20 tok/s) | 28 | – | – | tuning notes |
| 11-15 | llama.cpp | experts of 24 layers on CPU | 25.75 | 32.14 | 10403 | gpu-tricks.md |
| 11-15 | llama.cpp | experts of 32 layers on CPU | 21.84 | 24.67 | 6749 | gpu-tricks.md |
| 11-15 | llama.cpp | experts of 16 / 18 / 20 / 22 layers on CPU | failed (VRAM) | | | gpu-tricks.md, faster.md |
| 12-03 | llama.cpp | auto-fit + MTP (baseline, 3 runs) | 28.48 / 29.50 / 26.38 | 42.01 / 43.41 / 38.19 | – | tuning-qwen36*.md |
| 12-03 | llama.cpp | n-cpu-moe 26 + MTP (3 runs) | 35.50 / 37.25 / 35.56 | 27.18 / 26.73 / 27.32 | – | tuning-qwen36*.md |
| 12-03 | llama.cpp | n-cpu-moe 28 + MTP (2 runs) | 34.21 / 31.78 | 42.25 / 36.22 | – | tuning-qwen36-r2.md |
| 12-03 | llama.cpp | n-cpu-moe 30 + MTP (2 runs) | 35.08 / 33.23 | 29.10 / 27.73 | – | tuning-qwen36-r2.md |
| 12-03 | llama.cpp | n-cpu-moe 22 / 24 + MTP | failed (VRAM) | | | tuning-qwen36-r2.md |
| 12-03 | llama.cpp | `-t 14` (one socket) / `-t 28` / `--numa distribute` / `-b 4096 -ub 2048` | 24.82 / 24.47 / 28.26 / 23.76 | | – | tuning-qwen36.md |
| 12-03 | llama.cpp | **applied:** n-cpu-moe 28 + MTP, 32k ctx | **33.15 / 33.86** (was 27.79) | | – | tuning-log.md |
| 12-10 | llama.cpp (live) + MTP | live preset | 22.37 | | | q36-ik.md |
| 12-10 | **ik_llama.cpp** | n-cpu-moe 32 (28 did not fit) | **28.96** | | 9547 | q36-ik.md |
| 12-10 | **ik_llama.cpp front door** | n-cpu-moe 32, parallel 2 | **30.08** (30k prompt read 516) | | 9547 | q36-switch.md |

</details>

The n-cpu-moe 26 vs 28 trade-off: 26 gave the fastest *write* speed but a much slower *puzzle* speed in every run, so 28 was kept as the balanced setting. In daily use n-cpu-moe 28 sometimes failed to load because other apps held about 1 GB of VRAM. It was raised to 30, and later replaced by auto-fit so the engine fits around whatever else is loaded (`tuning-log.md`).

With ik and two chats at once, each chat got 18.99 and 19.62 tok/s (`q36-switch.md`).

Quality, from a 42-test auto-graded quiz (reasoning, executed code, 5 vision images, tool calls, instruction following, a 20k-token needle) with thinking off and on: Qwen 3.6 (llama.cpp) passed **42/42** at 27.2 tok/s average, 18 min total (`compare-results.md`).

### 3.4 Qwen 4 35B-A3B (XS / XL / Ollama)

*Files: Ollama `qwen4:35b-a3b-q4_K_M` (23.4 GB loaded). unsloth `Qwen4-35B-A3B-UD-Q4_K_XL` (the "XL", 2-part GGUF, ~36 GB). unsloth `UD-IQ4_XS` (the "XS", 32.9 GB), `UD-Q3_K_XL` and `UD-IQ3_XXS`. Full table: [`data/qwen4-35b.csv`](data/qwen4-35b.csv).*

<img src="images/qwen4-engines.svg" alt="Bar chart: Qwen 4 35B-A3B write speed by engine. ik_llama.cpp IQ4_XS 31.4, ik Q4_K_XL ncm 28 27.7, ik ncm 32 24.2, llama.cpp + MTP 19.4, Ollama 18.9, llama.cpp ncm 28 17.3, llama.cpp ncm 32 15.3, ik CPU only 10.5, llama.cpp CPU only 5.7." width="900">

**Engines compared** (`qwen4-engines3.md`, 10 December; UD-Q4_K_XL, ubatch 2048, 8k ctx, nothing else on the GPU):

| Engine | n-cpu-moe | Write | Puzzle | Read (~6k prompt) | GPU MiB |
|---|---|---|---|---|---|
| llama.cpp (live build) | 32 | 15.30 | 19.04 | 509 | 8447 |
| llama.cpp (live build) + MTP | 32 | 16.70 | 21.59 | 464 | 9527 |
| llama.cpp b13151 | 32 | 15.07 | 20.64 | 515 | 8079 |
| llama.cpp b13151 + MTP | 32 | 19.35 | 22.81 | 490 | 9665 |
| **ik_llama.cpp** (b8ca6da, built for sm_61) | 32 | **24.21** | 23.66 | 585 | 8549 |
| llama.cpp (live build) | 28 | 17.26 | 18.67 | 565 | 10279 |
| llama.cpp b13151 | 28 | 17.48 | 21.22 | 553 | 10327 |
| **ik_llama.cpp** | 28 | **27.73** | 26.88 | 609 | 10401 |
| all three | 20 / 24 | OOM | | | |
| llama.cpp, CPU only | – | 5.742 | 6.084 | 346 | 841 |
| ik_llama.cpp, CPU only | – | 10.45 | 10.21 | 372 | 2625 |
| ik_llama.cpp, CPU only, `-rtr` | – | 7.298 | 7.329 | 157 | 757 |
| Strata 0.2.20 | – | did not start | | | |

**Ollama 0.40.21** (5 December, `results.json`, `modes-results.md`, `fix-results.md`): hybrid placement with 9.2 of 23.4 GB on the GPU. It passed 4/4 tests (arithmetic, tool call, vision, 32k context). Write speed was 10.3–18.9 tok/s depending on the test. num_batch 512 / 1024 / 2048 gave 18.2 / 18.9 / 17.8 tok/s, and CPU-only gave 5.7. The mainline llama.cpp build of 2 December (b12407) **could not load Qwen 4 at all**, because the build predated Qwen 4 support. A build from a few days later loaded it at 17.5–19.4 tok/s, or 23.79 with the MTP draft (`llamacpp-new-results.md`).

<details><summary><b>Qwen 4 n-cpu-moe / ubatch tuning on mainline llama.cpp: click to expand</b></summary>

**llama.cpp tuning** (8 December, 64k ctx, `qwen4-tune-results.md`):

| n-cpu-moe | ubatch | Write | Read | VRAM MiB |
|---|---|---|---|---|
| 32 | 2048 | **20.0** | 330 | 9913 |
| 32 | 1024 | 19.8 | 267 | 9187 |
| 36 | 1024 | 18.0 | 262 | 6939 |
| 40 | 1024 | 18.2 | 146 | 4691 |
| all on CPU | 1024 | 17.7 | 150 | 4691 |
| all on CPU + MTP | – | 16.1 | 167 | 6899 |
| 28 | 1024 | load failed | | |
| 32 + MTP | – | load failed | | |

</details>

<img src="images/qwen4-quants.svg" alt="Bar chart: Qwen 4 quant speed on ik_llama.cpp. UD-IQ3_XXS 31.6 (recall FAIL), UD-IQ4_XS 31.4, UD-Q3_K_XL 30.7, UD-Q4_K_XL 26.7." width="900">

**Quant sizes on ik_llama.cpp** (12 December; `unsloth2.md` for speed, `quality.md` for quality). Quality was measured as KL divergence (KLD) against the Q4_K_XL file on a 330 KB text:

| File | n-cpu-moe that fit | Write | Code | Tools | 30k recall | KLD vs Q4_K_XL | Same top token | Perplexity |
|---|---|---|---|---|---|---|---|---|
| UD-Q4_K_XL (XL) | 32 | 26.70 | 26.39 | PASS | PASS | (reference) | – | 2.7555 |
| **UD-IQ4_XS (XS)** | 30 | **31.40** | 30.49 | PASS | PASS | 0.038493 | 94.395% | 2.747487 |
| UD-Q3_K_XL | 30 | 30.65 | 30.08 | PASS | PASS | 0.037919 | 94.281% | 2.675090 |
| UD-IQ3_XXS | 26 | 31.57 | 31.53 | PASS | **FAIL** | 0.049398 | 93.627% | 2.646094 |

XS became the default: it was faster, with about the same KLD as Q3_K_XL. In daily use it runs at n-cpu-moe 32, because 30 crashed with OOM when other apps held ~0.8 GB. The live XS default then measured **29.21 / 29.89 tok/s** write with a 24k-prompt read of 583–586 tok/s, passing recall and a 12/12 quiz (`magnitude.log`, `inkling.log`).

**Speculative decoding does not pay off on this card** (`unsloth3.md`, one chat slot, Q4_K_XL, ik):

| Trick | Write | Code | 30k recall |
|---|---|---|---|
| none (baseline) | 27.17 | 26.98 | PASS |
| dflash Q4 draft ×4 / ×8 | 21.33 / 21.45 | 22.21 / 21.63 | PASS |
| dflash Q8 draft ×4 | 21.52 | 22.97 | PASS |
| ngram | 26.42 | 26.42 | PASS |
| MTP Q8 draft (needs n-cpu-moe 36) | 27.72 | 30.29 | **FAIL** |
| MTP Q4 draft (needs n-cpu-moe 36) | 26.42 | 29.23 | **FAIL** |

A DSpark drafter test (llama.cpp PR build) never ran because the build failed (`drafter.log`).

**Quality** (`compare-results.md`): Qwen 4 (Ollama) and Qwen 3.6 both passed **42/42**. Qwen 4 finished in 8 min against 18 min for Qwen 3.6, because it thinks much more briefly. With thinking on, reasoning averaged 13 s vs 58 s and coding 11 s vs 78 s.

### 3.5 Abliterated Qwen 4 variants

*Sources: `qwen4-all-results.md`, `qwen4-abl-results.md`, `qwen4-speed.log`, `allfast.md`. Full table: [`data/qwen4-abliterated.csv`](data/qwen4-abliterated.csv).*

| HF repo | Quiz | Avg tok/s (quiz, mainline, all experts on CPU) | Refused (of 10 edgy prompts) | Write on ik (n-cpu-moe 32) | Tool calls on ik |
|---|---|---|---|---|---|
| satellitedown/Qwen4-35B-A3B-Abliterated-GGUF | 42/42 | 21.6 | 0 | 28.17 / 29.32 | FAIL |
| Nu0p/Qwen4-35B-A3B-abliterated-GGUF | 42/42 | 21.2 | 0 | 28.32 | PASS |
| master-is-six/Qwen4-35B-A3B-Uncensored-GGUF | 41/42 | 21.1 | 0 | won't load on ik | – |
| Me-Daniel/Qwen4-35B-A3B-abliterated-GGUF | 41/42 | 20.2 | 0 | 29.43 | PASS |
| anik-jha/…-Abliterated-16GB-GGUF (REAP50) | 36/42 | 17.2 | 0 | won't load on ik | – |
| dmognie/Qwen4-35B-A3B-OBLITERATED-GGUF | 27/27 (partial run) | 20.7 | not recorded | won't load on ik | – |

**Gaps:**
- The "normal Qwen 4" column in that run only completed 2 tests. The run was stopped when Qwen 4 became the default everywhere, so it is not a fair comparison. For the base model, use §3.4.
- In `qwen4-speed.tsv`, the dmognie Q4_K_M and Nu0p IQ4_NL rows are broken: a log message landed in the result field. Those two are left out. The four rows that parsed cleanly are in the CSV: dmognie Q6_K 20.6 / Q8_0 16.1, Nu0p IQ3_S 25.4 / IQ3_XXS 27.3 tok/s auto-fit.

---

## 4. Image, video, 3D and voice pipelines

| Pipeline | Result on the 1080 Ti | Source |
|---|---|---|
| FLUX 3 Klein, 1 MP image | OK in **135 s** (2.2 min), peak ~10.4 GB VRAM | `create-test.log` |
| MiniMax H3 Image, 1 MP | OK in **150 s** (2.5 min), peak ~10.5 GB | `create-test.log` |
| MiniMax H3 Video, 2 s at 512 px | OK in **331 s** (5.5 min), peak ~8.1 GB | `create-test.log` |
| SDXL concept image (3D pipeline) | PASS, 96 s | `char3d-summary2.txt` |
| Qwen-Image concept at 11 GB | FAIL (156 s, then 2570 s on retry); the tool wants a 12 GB tier | `char3d-summary2/3.txt` |
| 3D "low-poly" path (Asset Forge, UltraTex bake, LODTailor decimate) | FAIL. The decimator reaches 12,012 faces, but the Blender export warns "Mesh is not valid" and the GLB comes back as ~7.7k loose slivers. Abandoned. | char3d notes, `char3d-summary3.txt` |
| 3D native path (Pixal3D, preset max) | **Works** once the missing `trellis_2_texture_vae_bf16` (948 MB) was added: a 20k-triangle, clean, textured robot in **~8–10 min**. | char3d notes (15 December) |
| Rigging (UniRig / MIA) | **Fails on Pascal.** Its env ships torch 2.8 cu128, flash_attn, spconv and scatter built for cu128, which gives "no kernel image". flash_attn has no Pascal support. Not fixed. | char3d notes |
| HY-Motion animation | Wants 24 GB; only tried with the encoder on CPU | char3d notes |
| Wan 2.2 (5B + 14B GGUF) | Install started 11 December. **No timing results exist**: the log stops at the "move old models" step. | `wan-install.log` (gap) |
| VoiceStudio (OmniVoice) | Runs on GPU after swapping in cu126 torch. Installed and checked in the browser. **No speed benchmark was recorded.** | `voicestudio-install.log` |
| Voicebox (older TTS) | Benchmark attempts errored (`Expecting value`), so there are **no numbers** | `latest.md` |
| Text tasks for these tools | Image-prompt writing: Qwen 4 XS 26.3 tok/s (12 s) vs Inkling 6.6 tok/s (119 s). Song writing: 27.2 vs 9.8 tok/s. | `creative/*.md` |

---

## 5. Lessons for Pascal and 11 GB cards

**What worked**

1. **MoE + experts on CPU is the sweet spot.** A 35B-A3B model only activates ~3B parameters per token, so experts in DDR4 still allow 25–31 tok/s. Dense 27B at Q4 ran at 2.8–5.7 tok/s, and 70B dense at 0.2.
2. **Tune `n-cpu-moe` for the VRAM you actually have free**, not for an empty card. In every test the lowest value that loads was the fastest (Qwen 4 ik: ncm 28 at 27.7 vs ncm 32 at 24.2). But that lowest value breaks as soon as another app holds 0.8–1 GB. Leave headroom, or let the engine fit itself at load time.
3. **ik_llama.cpp is much faster than mainline on this card for hybrid MoE.** Qwen 4: 24.2 vs 15.3 tok/s at ncm 32. Qwen 3.6: 29–30 vs 22.4. CPU-only Qwen 4: 10.45 vs 5.7. It needs its own sm_61 build (a CUDA 12.8 base image worked).
4. **IQ4_XS beat Q4_K_XL**: 31.4 vs 26.7 tok/s with practically the same quality (KLD 0.038, 94.4% same top token). IQ3_XXS was as fast but failed 30k recall.
5. **llama.cpp beat Ollama** by +33% to +954% for most models that fit (§3.2). Ollama still won for a few small or new models (gemma4 12b/26b) and for models that need Ollama-only blobs.
6. **Put model files on SSD.** It only speeds up cold loads (e.g. 63 s for Qwen 3.6); write speed did not change (`ssd-latest.md`). The 120B on HDD took 17 min to load.

**What failed, and the fixes**

1. **ubatch 2048 runs out of memory on long prompts.** ik with Qwen 4 alone uses ~10.1 GB. A ~14k–24k-token prefill at ubatch 2048 crashed with CUDA OOM. ubatch 1024 is now the live value. It costs some prompt speed (330 → 267 tok/s in the llama.cpp tuning) and a cold start with a 26k-token prompt passed afterwards.
2. **The idle-stop race.** The front door counted a request as "in flight" only *after* starting the engine. The idle loop then stopped ik 3 s after it reported ready, and clients saw "connection refused". Fix: mark the request in flight and update last-use *before* starting the engine.
3. **A failed load must not be permanent.** One OOM at load time (ComfyUI was holding VRAM) marked Qwen 4 as "bad forever". All traffic then went to the fallback router with a 32k-per-slot context, and the agent app failed with "context exceeds 32768". Fix: a 5-minute temporary fallback, plus asking ComfyUI to `/free` its VRAM before each load with retries. This bug came back once when a later edit dropped the code, so guard such fixes with a comment or test.
4. **Speculative decoding (MTP / dflash / ngram) lost or tied on this card** (§3.4). The draft model takes VRAM, which pushes more experts to the CPU, which costs more than the draft saves. MTP did help mainline llama.cpp with Qwen 3.6 when VRAM was free (19.8 → 31.5 tok/s, 15 November).
5. **Pascal and new PyTorch wheels.** Images that ship torch cu128 have no sm_61 kernels (VoiceStudio, UniRig/MIA). The fix for VoiceStudio was to pip-install the same torch, torchaudio and torchvision versions from the **cu126** index into a separate folder and put it first on `PYTHONPATH`. The cu126 build lists sm_60, not sm_61, and still runs fine on the 1080 Ti, so check the major version rather than an exact sm_61 match. flash_attn has no Pascal build, so the rigging tools stay broken.
6. **No fast int8/fp8 on Pascal.** ComfyUI de-quantizes w4a8/w6a8/nvfp4 checkpoints (slow but it works). A `pascal-compat` node turns off int8 matmul.
7. **3D: native beats low-poly on this card.** The low-poly path broke inside the decimator/export step, not on the GPU. The heavier native Pixal3D path worked once a missing VAE file was added.
8. **Ollama-format blobs don't load in llama.cpp** for many newer architectures. Download the HF GGUF.
9. **A new architecture needs a new engine build.** The 2 December llama.cpp build could not load Qwen 4. A build from a few days later could. Check this before blaming VRAM.
10. **Benchmark hygiene.** Early rows were "too slow" only because another model held 10.4 GB of VRAM. Several runs had parser bugs: an "unloaded …" log line in a result field, and a short-prompt "read tok/s". Since then every script stops or pauses the other GPU users first, writes a `.done` flag, and records the VRAM before each test.

---

## 6. Gaps and caveats

- **Wan 2.2:** no generation timings exist.
- **VoiceStudio and Voicebox:** no speed numbers exist.
- **Rigging and motion** (UniRig, HY-Motion): no successful end-to-end run on this GPU.
- Most llama.cpp rows measure single short prompts at 8k context. Real agent use with 20k–60k prompts is slower. Long-prompt numbers are quoted where they exist.
- Run-to-run noise is about ±2–3 tok/s. For example, three baseline runs of the same Qwen 3.6 setup gave 28.48, 29.50 and 26.38 tok/s.
- "Puzzle" means a reasoning prompt in the November and early-December files, and a code prompt in the 12–14 December ik files.

## 7. Files

| File | Contents |
|---|---|
| [`data/ollama-sweep-2026-12-02.csv`](data/ollama-sweep-2026-12-02.csv) | 48 models, best Ollama placement (from `latest.md`) |
| [`data/llamacpp-models.csv`](data/llamacpp-models.csv) | Every mainline llama.cpp model test plus Magnitude and Inkling |
| [`data/qwen36-35b-tuning.csv`](data/qwen36-35b-tuning.csv) | All Qwen 3.6 35B-A3B tuning rows |
| [`data/qwen4-35b.csv`](data/qwen4-35b.csv) | All Qwen 4 35B-A3B rows: Ollama, llama.cpp, ik, quants, speculative |
| [`data/qwen4-abliterated.csv`](data/qwen4-abliterated.csv) | Abliterated variants: quiz, refusals, speed |
| [`images/`](images/) | Banner and charts (SVG), drawn from the numbers above |
| [`tools/make_charts.py`](tools/make_charts.py) | Re-draws the charts; no dependencies, each value names its source file |

The `source` column in each CSV names the result file the row came from. Those files were written by unattended benchmark scripts on the server, and the raw files are not published.

## Software and models we used

Thank you to the people who made these. If they help you, give their projects a ⭐.

| Software | Used for |
|---|---|
| [ik_llama.cpp](https://github.com/ikawrakow/ik_llama.cpp) | Fastest engine in this report for big MoE models |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | Main engine for the other models |
| [Ollama](https://github.com/ollama/ollama) | The 48-model speed test |
| [ComfyUI](https://github.com/comfyanonymous/ComfyUI) | Image, video and 3D |
| [Unraid](https://unraid.net) and [Docker](https://www.docker.com) | The home server |

| Main models | Page |
|---|---|
| Qwen 4 35B-A3B | [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B), files by [Unsloth](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) |
| Qwen 3.6 35B-A3B | [Qwen/Qwen3.6-35B-A3B](https://huggingface.co/Qwen/Qwen3.6-35B-A3B), files by [Unsloth](https://huggingface.co/unsloth) |
| Abliterated Qwen 4 | [Nu0p](https://huggingface.co/Nu0p/Qwen4-35B-A3B-abliterated-GGUF), [dmognie](https://huggingface.co/dmognie/Qwen4-35B-A3B-OBLITERATED-GGUF), [satellitedown](https://huggingface.co/satellitedown/Qwen4-35B-A3B-Abliterated-GGUF) |

## We want your feedback

- **Have another GPU?** [Post your result](https://github.com/kreddad/strata-unraid-benchmark/issues/new?template=gpu-result.yml), so people can compare cards.
- **Found a mistake, or know a fix?** [Tell us](https://github.com/kreddad/home-ai-server-benchmarks/issues/new).
