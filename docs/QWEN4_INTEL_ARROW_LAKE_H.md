# Qwen4-35B-A3B on an Arrow Lake-H iGPU (Arc 130T / 140T): UNTESTED

> **Status:** this compiles, but nobody has run it on Arrow Lake hardware yet. It extends the B390 setup in
> [QWEN4_INTEL_B390_WINDOWS.md](QWEN4_INTEL_B390_WINDOWS.md). Please report results, good or bad, as an issue.

## Why a separate build

The Arrow Lake-H iGPU (Xe-LPG+) uses Alchemist's EUs with XMX added: 8-lane systolic arrays, so its matrix shape is
DG2's **8x8x16 on sub-group 8**. The B390 (Xe3) and Lunar Lake (Xe2) need **8x16x16 on sub-group 16**. The SYCL engine fixes the
shape at compile time, so one `strata.exe` cannot serve both:

| GPU | Build | XMX shape |
| --- | --- | --- |
| Arc B390 / B370 (Panther Lake, Xe3) | `build-qwen4-intel.bat` (`STRATA_SYCL_XMX_SG16=ON`) | 8x16x16, SG16 |
| **Arc 130T / 140T (Arrow Lake-H, Xe-LPG+)** | **`build-arl-intel.bat`** (`STRATA_SYCL_XMX_SG16=OFF`, `STRATA_SYCL_I8_ESIMD=OFF`) | 8x8x16, SG8 |
| Arrow Lake-U / -S, Meteor Lake (Xe-LPG, no XMX) | not supported | none |

Running the wrong build fails at the first prompt with `joint_matrix ... is not supported on this device`.

## What this branch changes

- `intel_gpu_gen()` (`engine/sycl/include/strata/sycl_queue.hpp`) classes the device the runtime reports as
  `intel_gpu_arl_h` as **Alchemist**. It then gets the DG2 kernels and the Alchemist defaults: large-GRF GR/MMVQ,
  more GR work-groups, and the fused grouped-XMX prompt path (`STRATA_PF_XMX=2`). Those defaults were measured on a
  discrete A770, not this iGPU. `STRATA_INTEL_GEN=unknown` returns the GPU to the generic kernels, and the individual
  switches (`STRATA_GR_LARGE_GRF=0`, `STRATA_MMVQ_LARGE_GRF=0`, `STRATA_GR_MORE_GROUPS=0`, `STRATA_PF_XMX=0`) turn
  off one default at a time.
- `build-arl-intel.bat` builds into `build-win-arl/`. The fused int8 ESIMD expert kernels (DPAS s8 8x16x32, Xe2 and
  later only) are left out.
- `qwen4-intel-arl.json` is the B390 config pointing at that build. Everything iGPU-related is detected from the
  device itself (dedicated memory under 1 GiB, `host_unified_memory`): stream-experts, NO_HOST, PLE prelaunch, MTP
  `--spec 3`.

## Memory

Arrow Lake-H laptops often use socketed DDR5. Windows lets the iGPU use about half of the RAM as shared GPU memory.
This model keeps 12.4 GiB of experts, about 1 GiB of MTP drafter and the dense weights in that share, so plan on
**32 GB of RAM as the minimum and 48-64 GB to be comfortable**. Too little memory ends the start with how many experts are short. Do not
fall back to the host expert arena (`STRATA_VERIFY_NO_HOST=0`) on Windows: the GPU then waits on the CPU inside a kernel,
and Windows' TDR watchdog resets it.

## Expectations

The 140T has 8 Xe cores against the B390's 12 Xe3 cores, and DDR5 SODIMMs have less bandwidth than Panther Lake's
LPDDR5X. Expect noticeably lower decode speed than the B390's 36 tok/s with MTP (not measured).
