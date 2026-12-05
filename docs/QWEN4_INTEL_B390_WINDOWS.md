# Qwen4-35B-A3B on an Intel Arc B390 iGPU (Windows, SYCL)

This branch merges the `qwen4-35b-a3b` branch (saatvik-viniak/Strata) with the Windows B390 / unified-memory PR
(yangweijie/Strata `pr-arc-b390`), plus the fixes below. Measured on: an Arc B390 (Panther Lake), 32 GB shared
LPDDR5X, Windows 11, Intel driver 32.0.101.9175, oneAPI 2026.1.1, VS 2026, with
`Qwen4-35B-A3B-abliterated-UD-Q2_K_XL` (2 shards) at a 64K context.

| Config | Decode tok/s | Drafts accepted |
| --- | ---: | ---: |
| No MTP, `--spec 2` (suffix drafts) | 23.3-23.9 | 19% |
| MTP `--spec 2` | 33.1-33.9 | 87% |
| **MTP `--spec 3`** | **36.0-36.9** | 74% |
| MTP `--spec 4` | 32.0-33.4 | 55% |

The prompt was "write me a python radix sort in a markdown block", with thinking off, temperature 0 and 605
tokens. All four configs produced identical output. Prompt reading ran at 65-77 tok/s.

## Build and run

1. Convert the model as `docs/QWEN4_35B.md` section 2 describes. This creates `model-work/qwen4-trunk40.gguf`, `model-work/pack-trunk40` and an expert profile.
2. Write the MTP drafter from the GGUF's in-file `blk.40`:
   `python terminal/tools/mtp_qwen4_rt.py --gguf <shard 1> --out model-work/mtp-rt`
3. Run `build-qwen4-intel.bat`, which uses VS 2026 + oneAPI, a JIT build and `-DSTRATA_SYCL_XMX_SG16=ON`.
4. Start the server: `terminal\serve\server.py --engine strata --config qwen4-intel-b390.json`. Call oneAPI `setvars.bat` first.

## Fixes in this branch

- **`STRATA_SYCL_XMX_SG16` (CMake).** A JIT (SPIR-V) build used the DG2 8x8x16 joint_matrix shapes, and Xe2/Xe3 rejects them at run time: `joint_matrix ... bf16 ... Rows=16, Cols=8 is not supported`. The option selects the 8x16x16 / sub-group 16 kernels without an AOT target. AOT `ptl*` targets now select them too.
- **Config: `--stream-experts` + `STRATA_VERIFY_NO_HOST=1` + `STRATA_VERIFY_DEVICE_PLAN=1`.** All 10,240 experts sit in the iGPU's share of RAM. With the host expert arena, a GPU kernel spins on a host doorbell while the CPU computes experts. Windows' TDR watchdog (about 2 s) then resets the GPU, and the run fails with "waiting for the GPU to reach layer 1" or `DEVICE_LOST`. The resets leave `C:\Windows\LiveKernelReports\WATCHDOG` dumps and nothing in the event log.
- **`STRATA_PLE_PRELAUNCH` (`core/verify.cpp`).** This is on by default where the device reports `host_unified_memory`. The all-resident window reads its PLE (Engram) rows and raises flag 1 *before* launch. After launch, a slow SSD read sometimes outlasted the GPU's bounded spin on 1-token windows: "the GPU stopped waiting for the window's first flag (PLE rows) of layer 1". `=0` restores the old order.
- **MTP on SYCL (`core/mtp.cpp`).** The loader reads `experts.txt` "format native" and computes the drafter's experts with `native_expert_grouped`, ported from the CUDA engine. Before, the SYCL drafter always treated `experts.bin` as Q2_0 blobs, and 0% of drafts were accepted.
- **`mtp_qwen4_rt.py`.** It accepts a non-Q8_0 in-file MTP block (e.g. Q4_K from a UD GGUF) by re-quantizing it to Q8_0. It skips `token_embd`/`output`, which the engine reads from the main model, unless `--with-embd-head` is given.
- **Merge fixes:** IQ3_S accepted as an expert down format (`iq_kernels.dp.cpp`), a Qwen4 head-count guard (`qsa_decode_attn.dp.cpp`) and Windows-safe expert reads.
- **Chat template (generated pack, not in git).** The Qwen4 template rejects `reasoning_effort: medium`. Mapping `medium`→`high`, `minimal`→`low`, `none`→`off` and `max`→`xhigh` in `pack-trunk40/tokenizer/chat_template.jinja` avoids HTTP 400 errors from OpenAI-style clients.
