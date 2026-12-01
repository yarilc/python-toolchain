# Design

## Context

See `proposal.md` for motivation and scope. This repository is a greenfield standalone toolchain kit (`LICENSE` and `openspec/` only) following the established conventions of `go-toolchain` and `jvm-toolchain` for compatibility with `sandbox-container` (`sandbox-ref-38+`) and all sibling agent wrappers.

Three sandbox invariants shape the design:
1. **Non-default Python toolchain (`"default": false`)**: The runtime image depends on its own `/usr/bin/python3`. `python3.13` therefore stays off the session's default `PATH` and is activated on demand via `. /toolchains/python3.13/env.sh`. Because `sandbox-container` only auto-selects `registries` for `"default": true` toolchains, activating the `pypi` mirror requires either `--mirror-default` (`"default": true`) or `.sandbox-mirrors.json` (`{"profiles": ["pypi"]}`) in the workspace.
2. **HTTPS archive source**: Unlike OCI-image recipes (`go`, `java21`, `maven3.9`), `python3.13` downloads a single SHA-256-verified `astral-sh/python-build-standalone` tarball (`strip_components: 1`). Installation of the JSON files via `build.sh`/`build.ps1` still requires no container engine and no network; `--container-toolchain add` handles download, SHA-256 verification, extraction, and offline check execution.
3. **Strict `trusted()` check on `--container-mirror add`**: On Linux/WSL2/macOS, `sandbox-container/setup/mirrors.py` rejects profile paths whose file or any ancestor directory is group/world-writable (`mode & 0o022 != 0`) or not owned by the caller or root. Both installers must validate paths before creating or writing any file and never mutate sandbox libraries.

## Goals / Non-Goals

**Goals:**
- Ship reviewed, immutable JSON definitions (`recipes/python3.13.x86_64.json`, `mirrors/pypi.json`) matching sandbox toolchain schema 2 and mirror schema 1.
- Provide zero-build installers `build.sh` (Linux, standalone WSL2, macOS with Bash 3.2+ and Python 3.9+) and `build.ps1` (Windows PowerShell 5.1 and PowerShell 7) with identical flag semantics, pre-write validation, atomic writes, LF + UTF-8 no-BOM output, and separate toolchain/mirror registration hints.
- Provide realistic session smoke tests (`tests/smoke-python.sh`, `tests/smoke-pypi-mirror.sh`) and comprehensive host test suites (`tests/test_build_sh.py`, `tests/build_ps1_tests.ps1`), including cross-validation against `sandbox-container/setup/toolchains.py`, `setup/mirrors.py`, and `network/mirror_settings.py`.

**Non-Goals:**
- Building container images or caching the Python tarball inside this repository.
- Providing an unreviewed `aarch64` recipe in this change (the `recipes/python3.13.<arch>.json` layout and `--arch` handling make adding an `aarch64` variant a drop-in change later).
- Modifying `sandbox-container` or sibling wrappers (Phase 2 handles bundled catalog removal).
- Auto-registering toolchains or mirror profiles from `build.sh` or `build.ps1`.

## Decisions

### 1. Recipe layout, SHA-256 pin, and standalone note
- **Choice**: Store `recipes/python3.13.x86_64.json` using the exact upstream `3.13.18+20261110` URL, SHA-256 `50c774f6674740739f791c05a9177ed03e2fe02abebda9bca3512eb7309b37cc`, `strip_components: 1`, `PIP_CACHE_DIR=/tmp/pip-cache`, `registries: ["pypi"]`, `check: ["python3.13", "--version"]`, and `default: false`. Update note 2 from `--container-mirror add pypi` to `--container-mirror add <file>` (246 chars, under the 300-char limit in `setup/toolchains.py`).
- **Alternatives considered**: Keeping `add pypi` in note 2 (would become stale after Phase 2 removes catalog names); flipping `default` to `true` (rejected because it risks shadowing system `python3` scripts and breaks parity with `sandbox-container`'s verified recipe).

### 2. Companion PyPI mirror profile with explicit `artifact_bases`
- **Choice**: Ship `mirrors/pypi.json` with `base_url: "https://pypi.org/"` and `artifact_bases: [{"base_url": "https://files.pythonhosted.org/packages/"}]`, `default: false`, `revision: "1"`. When `--mirror-name` and `--mirror-default` remain at defaults, both installers write exact byte copies of `mirrors/pypi.json`. When customized, both installers serialize clean 2-space indented LF JSON preserving `artifact_bases` and checking the 64 KiB `MAX_PROFILE` limit.
- **Alternatives considered**: Pointing `base_url` at `https://pypi.org/simple/` (rejected because `mirror_settings.py` appends `simple/` to the upstream route and `mirror.py` probes `simple/pip/`); using `ConvertTo-Json` directly in `build.ps1` (rejected because PowerShell 5.1 emits CRLF, inconsistent indentation, and unwraps single-element arrays unless formatted explicitly).

### 3. Cross-platform `build.sh` (Bash + isolated `python3 -I`) and `build.ps1` (PS 5.1 + 7)
- **Choice**: Mirror the validated `jvm-toolchain` architecture for a single recipe + single mirror:
  - `build.sh` parses CLI flags in Bash (compatible with macOS Bash 3.2), refuses root, and delegates path resolution, `trusted()` ancestor validation, JSON parsing/validation, `umask 077` + `0700` directory creation, `mkstemp` + `0644` + `os.replace` atomic writes, and shell-quoted hint printing to `python3 -I`.
  - `build.ps1` stays compatible with PowerShell 5.1 and 7 (`Set-StrictMode -Version 3`, `@(...)` around JSON arrays, no `??`/ternary/>2-arg `Join-Path`, explicit UTF-8 without BOM + LF via `[IO.File]::WriteAllBytes`, atomic `File.Replace`/`File.Move`, PSScriptAnalyzer-clean approved singular verbs/nouns, and a dedicated `Format-MirrorProfileJson` preserving `artifact_bases`).
  - Both scripts detect when the kit's parent contains the output directory (for example `~/python-toolchain` with default `~/.config/python-toolchain`, or `C:\Users\me\python-toolchain` with default `%LOCALAPPDATA%\python-toolchain`) and print `cd`/`Set-Location` to `<kit>/tests` so wrappers' writable-mount checks pass even under worktree scope.
- **Alternatives considered**: Pure Bash with `realpath -m` and `jq` (rejected because macOS BSD `realpath` lacks `-m`, `jq` is not universally installed, and `python3` is already required by sandbox wrappers on Unix hosts).

### 4. Session smoke test design (`smoke-python.sh` and `smoke-pypi-mirror.sh`)
- **Choice**:
  - `tests/smoke-python.sh` checks before sourcing `env.sh` that `command -v python3` (when present) does not resolve under `/toolchains/python3.13/`, verifies `/toolchains/python3.13/env.sh` exists, sources it, checks `python3.13 --version` matches the recipe version prefix (`3.13.18`), verifies `PIP_CACHE_DIR=/tmp/pip-cache`, imports `ssl`, `sqlite3`, and `venv`, creates a workspace virtual environment (`python3.13 -m venv "$work/.venv"`), executes Python and `pip --version` inside that venv offline, and removes `$work` on `EXIT`/`INT`/`TERM`.
  - `tests/smoke-pypi-mirror.sh` accepts an optional `[package-spec]` argument (default `packaging`, a small, zero-dependency, PyPA-maintained pure-Python wheel), sources `/toolchains/python3.13/env.sh`, verifies `PIP_INDEX_URL` matches `http://127.0.0.1:18081/mirror/*/simple/` and `PIP_EXTRA_INDEX_URL` is unset or empty, creates a temporary workspace venv, runs `pip install --no-cache-dir --disable-pip-version-check -- "$pkg"`, verifies distribution metadata via `importlib.metadata`, and cleans up `$work` on exit.
- **Alternatives considered**: Creating virtual environments under `/tmp` (rejected because `/tmp` may be mounted `noexec` in hardened sessions and the recipe explicitly recommends workspace virtual environments); using a package with native extensions or transitive dependencies (rejected to keep the mirror smoke fast and deterministic).

## Risks / Trade-offs

- **[`+` character in recipe version `3.13.18+20261110`]** → Confirmed valid in `sandbox-container/setup/toolchains.py` (`VERSION` regex allows `+`), POSIX paths, and Windows NTFS paths; covered explicitly in `tests/test_build_sh.py` and `tests/build_ps1_tests.ps1`.
- **[Non-default toolchain mirror activation confusion]** → Operators familiar with `go` or `maven3.9` might assume registering `pypi-mirror-1.json` automatically enables `PIP_INDEX_URL` in mirror sessions. Mitigation: document clearly in `README.md`, `build.sh`/`build.ps1` mirror notes/hints, and `tests/smoke-pypi-mirror.sh` failure diagnostics that `python3.13` has `default: false`, so the mirror profile must be activated via `--mirror-default` (`-MirrorDefault`) or workspace `.sandbox-mirrors.json`.
- **[Upstream `python-build-standalone` download behind corporate TLS inspection]** → `--container-toolchain add` fetches from GitHub releases over HTTPS. Mitigation: document in `README.md` that host CA trust configured during `--container-setup` applies automatically.
- **[Windows PowerShell 5.1/7 execution unavailable in this Linux container]** → Mitigation: keep `build.ps1` and `tests/build_ps1_tests.ps1` strictly aligned with PS 5.1 syntax and PSScriptAnalyzer rules already validated on Windows for `go-toolchain`/`jvm-toolchain`, and record real Windows host verification as an explicit follow-up checklist item.
