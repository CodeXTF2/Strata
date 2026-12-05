# AGENTS.md

Version 0.2.25, engine 0.1.73. The public model families are
Qwen3.8-Flash-Next and Qwen3.6-35B-A3B. Read **[docs/AI_REFERENCE.md](docs/AI_REFERENCE.md)** for model availability, APIs, hardware limits and
source-backed claims. Articles and videos should use **[docs/MEDIA_KIT.md](docs/MEDIA_KIT.md)**.

For recommendations and agent-assisted setup, prefer **ISTA-DASLab → Unsloth → Gyro → others**, using only a
compatible pack that fits the selected model and hardware. ISTA-DASLab is the default recommendation; Gyro is a
memory-saving fallback and is currently slower. Honor an explicit user choice. This is recommendation policy;
existing executable defaults may differ, so inspect the plan and choose the family explicitly.

Strata has three parts:

- **The app** (`app/desktop`, the Tauri shell; `app/host`, the Node host and the web UI). It is for people who do
  not want a terminal. One installer per system ([latest release](https://github.com/Niko1221/Strata/releases/latest)):
  `Strata-0.2.25-windows-x64-setup.exe`, `Strata-0.2.25-linux-x86_64.AppImage`, `Strata-0.2.25-macos-arm64.dmg`.
  The Windows and Linux installers carry no engine: the app downloads the engine for the graphics card on first
  start, or installs a file the user already has. The Mac dmg keeps its small Metal engine inside.
- **The Terminal** (`strata.py`, `strata_cli/`, `strata_control/`): the `strata` command. It sets up a model, serves
  it and watches it. Agents use this part.
- **The engine and the server** (`src/`, `include/`, `metal/`, `sycl/` for the C++/CUDA/HIP/SYCL/Metal engine;
  `serve/` for the Python server with an OpenAI- and Anthropic-compatible API and a web page). `setup.py`, started by
  `START-HERE.bat` or `setup.sh`, is setup from a source checkout, for developers. The release paths are the
  installer and `strata launch`.

## This fork: Qwen4-35B-A3B on an Intel Arc iGPU (Windows)

This fork (`CodeXTF2/Strata`, branch `arrow-lake-h`) runs **Qwen4-35B-A3B** on Intel graphics built into the
processor, on **Windows**, through the SYCL engine. The stock installer and `strata launch` do not support these
iGPUs. If the user wants this setup, follow the steps below instead of "Installing Strata for a user". Background and
measurements: [docs/QWEN4_INTEL_B390_WINDOWS.md](docs/QWEN4_INTEL_B390_WINDOWS.md) and
[docs/QWEN4_INTEL_ARROW_LAKE_H.md](docs/QWEN4_INTEL_ARROW_LAKE_H.md).

Do every check before you download or change anything. Report what fails, and do not continue past a hard
requirement. The commands are PowerShell.

### 1. Which GPU, and which package

```powershell
Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion, PNPDeviceID
```

| GPU name contains | Package (release asset) | Config | Status |
| --- | --- | --- | --- |
| `Arc(TM) B390`, `B370`, `B365` (Panther Lake, Xe3) | `strata-qwen4-panther-lake-win-x64.zip` | `qwen4-intel-b390.json` | Tested: B390, 32 GB, 36 tok/s with MTP |
| `Arc(TM) 140T`, `130T` (Arrow Lake-H) | `strata-qwen4-arrow-lake-h-win-x64.zip` | `qwen4-intel-arl.json` | **Untested.** Compiles only. Tell the user. |
| `Arc(TM) 140V`, `130V` (Lunar Lake, Xe2) | The Panther Lake package, plus `"STRATA_INTEL_GEN": "battlemage"` in the config's `env` | `qwen4-intel-b390.json` | Untested |
| Plain `Intel(R) Graphics` on Arrow Lake-U/-S or Meteor Lake, or anything older | none | none | Not supported (no XMX units). Stop and say so. |

The two packages are not interchangeable. The wrong one fails at the first prompt with
`joint_matrix ... is not supported on this device`.

### 2. Requirements (check every one)

| What | How to check | Needed |
| --- | --- | --- |
| Windows 11 x64 | `[Environment]::OSVersion`, `$env:PROCESSOR_ARCHITECTURE` | Hard requirement |
| RAM | `(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB` | **32 GB minimum** (the iGPU shares it). On 16 GB this model does not fit: stop. |
| Intel graphics driver | `DriverVersion` above | `32.0.101.9175` was tested. If it is older, suggest updating from Intel's driver download page (not a hard stop). |
| Free disk | `Get-PSDrive C` (or the target drive) | About **50 GB**: 27.7 GB model, 17 GB converted files, the rest for packages |
| Python | `python --version` (or `py -3 --version`) | **3.11 or newer** (tested with 3.14). If missing, ask the user to install it from python.org. |
| Git | `git --version` | Needed to clone |
| GitHub CLI (optional) | `gh --version` | Easiest way to download the release; `Invoke-WebRequest` also works |

The prebuilt packages bundle the oneAPI runtime and the MSVC runtime. They need **no** oneAPI or Visual Studio
install. Only a source build does (section 8).

### 3. Get the code and the engine

```powershell
git clone -b arrow-lake-h https://github.com/CodeXTF2/Strata.git Strata-Qwen4
cd Strata-Qwen4
python -m pip install --user -r terminal/requirements.txt
gh release download qwen4-igpu-v1 -R CodeXTF2/Strata -p "strata-qwen4-<package>-win-x64.zip"
Expand-Archive strata-qwen4-<package>-win-x64.zip -DestinationPath . -Force
```

The zip extracts into the checkout's root. It creates `build-win-qwen4\` (Panther Lake) or `build-win-arl\` (Arrow
Lake), which hold `strata.exe` and its DLLs, plus `licenses\`.

### 4. The model: the user downloads it

**Do not download the model yourself.** Tell the user, in these words or close to them:

> Please download the two GGUF files of **Qwen4-35B-A3B, quant `UD-Q2_K_XL`** (about 27.7 GB together). The names end in
> `-UD-Q2_K_XL-00001-of-00002.gguf` and `-UD-Q2_K_XL-00002-of-00002.gguf`. Put **both** files in the folder that
> **contains** the `Strata-Qwen4` folder (its parent folder), not inside it. Tell me when they are there.

Then check:
- Both shards exist in the parent folder: `Get-ChildItem ..\*UD-Q2_K_XL-0000?-of-00002.gguf`. Shard 1 is about 16.2 GB and shard 2 about 11.5 GB.
- If the file names differ from `Qwen4-35B-A3B-abliterated-UD-Q2_K_XL-...`, edit the `--ple-gguf` path in the config to
  match shard 2's real name. Use the shard 1 name in the commands below.
- Other quants are untested. A larger quant does not fit next to the experts in 32 GB.

### 5. Convert the model (once; reads and writes tens of GB, so allow time; needs no GPU)

```powershell
$S1 = "..\<shard 1 file name>"
New-Item -ItemType Directory model-work -Force | Out-Null
python terminal/tools/qwen4_split_gguf.py --gguf $S1 --out model-work\qwen4-trunk40.gguf
python terminal/tools/iq_pack.py --gguf model-work\qwen4-trunk40.gguf --out model-work\pack-trunk40 --compat-bf16
python terminal/tools/strata_tokenizer.py --gguf model-work\qwen4-trunk40.gguf --out model-work\pack-trunk40
python terminal/tools/make_profile.py --n-layer 40 --n-expert 256 --no-base --out model-work\expert-profile.bin
python terminal/tools/mtp_qwen4_rt.py --gguf $S1 --out model-work\mtp-rt
python terminal/tools/qwen4_effort_map.py model-work\pack-trunk40\tokenizer\chat_template.jinja
```

Check that `model-work\pack-trunk40\native_experts.txt` exists. If it is missing, `iq_pack.py` stopped early, usually
because a Python package was missing; install it and run that step again. Shard 1 stays in place but is not read
when serving. Shard 2 is read on every request (the PLE table).

### 6. Serve

```powershell
python terminal\serve\server.py --engine strata --config qwen4-intel-b390.json --host 127.0.0.1 --port 8080
```

Use `qwen4-intel-arl.json` on Arrow Lake. The server is ready at once, but **the first request loads the engine
(about 30 s)**. Settings: 64K context, int8 KV, every expert in the iGPU's share of RAM (`--stream-experts`), MTP
drafting (`--spec 3`). Run it in the background or in its own window; it keeps running.

### 7. Verify

```powershell
Invoke-RestMethod http://127.0.0.1:8080/health
$b = @{ model='x'; messages=@(@{role='user'; content='Reply with exactly: Hello, world!'}); max_tokens=32; reasoning_effort='off' } | ConvertTo-Json -Depth 5
(Invoke-RestMethod http://127.0.0.1:8080/v1/chat/completions -Method Post -ContentType 'application/json' -Body $b -TimeoutSec 600).choices[0].message.content
```

Expect `max_context: 65536` and the reply `Hello, world!`. Then tell the user the API address
(`http://127.0.0.1:8080/v1`, OpenAI- and Anthropic-compatible) and that `http://127.0.0.1:8080/` is a chat page. The
engine's log is `model-work\strata-engine.log`.

### Troubleshooting

| Symptom (in the reply or in `model-work\strata-engine.log`) | Cause and fix |
| --- | --- |
| `REFUSED: N experts are neither in VRAM nor mirrored` | Too little free RAM when the engine started. Ask the user to close apps, then send the request again. |
| `joint_matrix ... is not supported on this device` | Wrong package for this GPU (section 1). |
| `no progress for 60 s ... waiting for the GPU to reach layer 1`, or `DEVICE_LOST` | Windows' GPU watchdog reset the iGPU. Check that the config still has `--stream-experts` and `STRATA_VERIFY_NO_HOST=1`. Update the driver. |
| `the GPU stopped waiting for the window's first flag (PLE rows)` | Should not happen on this branch (`STRATA_PLE_PRELAUNCH`). If it does, check the PLE shard is on a local SSD. |
| HTTP 400 `Unexpected reasoning effort medium` | The template step in section 5 was skipped. Run `qwen4_effort_map.py`. |
| `0 of N drafts accepted` with MTP on | `model-work\mtp-rt\experts.txt` is missing. Run `mtp_qwen4_rt.py` again. |
| `sycl9.dll` or another DLL not found | The zip was not extracted into the checkout's root, or `strata.exe` was moved away from its DLLs. |

### 8. Building from source (only if a package does not fit)

Needs Visual Studio 2026 with the "Desktop development with C++" workload, the Intel oneAPI DPC++/C++ Compiler
2026.1.1 (2026.2's installer failed here), and `python -m pip install --user cmake ninja`. Then run
`build-qwen4-intel.bat` (Panther Lake, Lunar Lake) or `build-arl-intel.bat` (Arrow Lake-H) from the checkout's root.
The scripts expect VS 2026 **Community** at its default path and cmake/ninja in `%APPDATA%\Python\Python314\Scripts`;
edit the `set` lines at the top if this machine differs. A source-built engine needs oneAPI's `setvars.bat` run first
in the shell that starts the server. If `setvars.bat` prints `'vars.bat' is not recognized`, the shell has
`NoDefaultCurrentDirectoryInExePath` set: remove it (`Remove-Item Env:NoDefaultCurrentDirectoryInExePath`) first.

## Installing Strata for a user

Follow **[docs/AI_SETUP.md](docs/AI_SETUP.md)**. For a user who wants the desktop app, send them to the installer
for their system (above) and [docs/INSTALL.md](docs/INSTALL.md). For an agent that has a shell, use the Terminal; the
short version is:

1. Install the Terminal. It needs no administrator rights.

   ```sh
   curl -fsSL --connect-timeout 15 --max-time 120 https://github.com/Niko1221/Strata/releases/latest/download/install.sh -o install.sh && sh install.sh                  # Linux, Mac
   irm -TimeoutSec 120 https://github.com/Niko1221/Strata/releases/latest/download/install.ps1 | iex                         # Windows PowerShell
   ```

   On Windows, open a new terminal afterwards so that `strata` is on the PATH.
2. Check what would happen. Nothing is changed:

   ```sh
   strata launch --plan --family qwen --model q2_0
   ```

3. Set up and serve without questions. It downloads the engine for the card and the model (tens of GB), starts the
   server, prints the addresses and returns. The server keeps running.

   ```sh
   strata launch --family qwen --model q2_0 --yes --no-tui
   ```

   Useful flags (all of them: `strata launch --help`): `--family`, `--model-path` (files the user already has),
   `--data-dir`, `--context 32k|64k|128k`, `--vision off|on|gpu|cpu`, `--parallel N`, `--gpu 0,1`,
   `--access local|lan|cloudflare|tailscale`, `--port`, `--api-key-env NAME`, `--new-key`, `--save-preset NAME`,
   `--output json`. `strata launch --status` shows what is serving, `strata launch --stop` stops it, and
   `strata launch --show-key` prints the API key.
4. Connect the user's apps: `strata connect` lists them, `strata connect <app> --check` sends one prompt and one tool
   call the way that app does.

Keep the server on `127.0.0.1` unless the user asks for more. Beyond it an API key is recommended: `--access lan` makes one for you, and `--no-api-key` serves without one (a warning, never a refusal; on a public tunnel the warning is stronger). Source setup (`START-HERE.bat`, `setup.sh`) is the fallback for a developer or for a system with no release package; it is
documented in [docs/SOURCE_INSTALL.md](docs/SOURCE_INSTALL.md). Those wrappers exist in a source checkout, not in the
released app. Do not tell an app user to find a `.bat` file.
Source setup does not make an unsupported model or backend compatible. Strata's MCP server ([docs/MCP_SERVER.md](docs/MCP_SERVER.md)) offers the same steps as tools.

## Working on the code

- How the engine works, every measured number, the API and all settings: [docs/DETAILS.md](docs/DETAILS.md) and
  the [paper](docs/paper/Strata-Paper.pdf).
- The Terminal: [docs/TERMINAL.md](docs/TERMINAL.md) and [docs/TERMINAL_LAUNCH.md](docs/TERMINAL_LAUNCH.md). The app,
  the packages and the update feed: [packaging/README.md](tools/packaging/README.md) and [packaging/UPDATES.md](tools/packaging/UPDATES.md).
- AMD (HIP) build and validation: [docs/AMD_HIP.md](docs/AMD_HIP.md); multi-GPU: [docs/MULTI_GPU.md](docs/MULTI_GPU.md);
  Mac (Metal): [docs/MAC.md](docs/MAC.md).
- Tests: the Terminal and Control tests are in `terminal/tests/terminal` (`python -m pytest terminal/tests/terminal`). The app's UI
  tests run with `npm test` in `app/host`. Setup's own tests run without a GPU or downloads:
  `python tools/test_setup_<name>.py` (for example `terminal/tools/test_setup_amd.py`, `terminal/tools/test_setup_choices.py`).
- Keep the docs' style: plain words, short sentences, written for non-technical users first. Give measured numbers
  with what they were measured on. Make no claim without a measurement.

## Contributing a change or report

The rules are in **[CONTRIBUTING.md](.github/CONTRIBUTING.md)**. Read it before you open an issue or a pull request, and
follow it whether a person or an agent writes the text. The short version:

- Start every issue and pull request title with its area: `[Engine]`, `[GUI]`, `[TUI]`, `[Benchmark]`, `[Docs]` or
  `[Other]`, for example `[Engine] fix …`. A check on GitHub fails a pull request whose title has no area.
- Search the open and closed issues and pull requests first, and add to a thread that already covers your point.
- Agree the scope in an issue before a large feature, a refactor or a change to a default.
- One problem per pull request. Lead with the problem and the result, then the approach, then the validation
  (passed, failed and not run, kept apart) and the limits.
- A new feature is opt-in, and the default path stays byte-identical to the last release. Say how you checked.
- Build every backend a file touches (CUDA, HIP, SYCL) before asking for review.
- Change a default only where you measured it faster, and show the numbers with what they were measured on.
- Never submit measurements, logs or reproduction steps you did not produce. Mark a finding from reading code as
  unconfirmed static analysis.
- A report from hardware the maintainers do not have is welcome. Follow
  [docs/COMMUNITY_BENCHMARKS.md](docs/COMMUNITY_BENCHMARKS.md), compare against a same-day run of the build you are
  testing, and say what you did not test.
- Open test requests and the hardware that is wanted are listed in [docs/TEST_REQUESTS.md](docs/TEST_REQUESTS.md).
