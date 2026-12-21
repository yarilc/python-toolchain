# python-toolchain Specification

## Purpose

Provides a standalone, reproducible Python 3.13 toolchain recipe and a companion PyPI dependency mirror profile for the shared sandbox toolchain and mirror libraries.

## Requirements

### Requirement: Publish a pinned Python 3.13 recipe
The project SHALL publish schema 2 recipes `recipes/python3.13.<arch>.json` for both `x86_64` and `aarch64`. Each recipe SHALL pin the `astral-sh/python-build-standalone` `3.13.18+20261215` HTTPS archive by SHA-256 with `strip_components: 1`, set `path: ["bin"]`, `PIP_CACHE_DIR=/hull-cache/pip`, `registries: ["pypi"]`, `check: ["python3.13", "--version"]`, and `default: false`, with notes under 300 characters referencing `--hull-mirror add <file>`.

#### Scenario: Recipe pins CPython 3.13.18+20261215 by SHA-256
- **WHEN** an operator or test inspects `recipes/python3.13.x86_64.json`
- **THEN** it conforms to sandbox toolchain schema 2, pins `https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-x86_64-unknown-linux-gnu-install_only.tar.gz` with SHA-256 `f047c0214cc4e037b2189b0d48be9e499bb51d8342fe981d4584b2e1414f9740`, sets `default: false` and `registries: ["pypi"]`, and validates under sandbox toolchain policy

#### Scenario: Recipe pins CPython 3.13.18+20261215 for aarch64 by SHA-256
- **WHEN** an operator or test inspects `recipes/python3.13.aarch64.json`
- **THEN** it conforms to sandbox toolchain schema 2, pins `https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-aarch64-unknown-linux-gnu-install_only.tar.gz` with SHA-256 `afa942232391bfac4d2be350fc27cb5d9cff324ec3f1e6c512d7d3d9d59d8737` and `strip_components: 1`, and keeps the same version, `default`, `path`, `env`, `registries`, `notes`, and `check` as `recipes/python3.13.x86_64.json`

#### Scenario: Register the Python 3.13 toolchain
- **WHEN** an operator runs the printed `--hull-toolchain add` command for `python3.13` with any shared wrapper
- **THEN** `/toolchains/python3.13` is installed, verified offline against the runtime image, listed in `/toolchains/toolchains.md` as non-default, and leaves `/usr/bin/python3` first on default `PATH`

### Requirement: Publish a companion PyPI mirror profile
The project SHALL ship `mirrors/pypi.json` conforming to sandbox mirror schema 1 with `name: "pypi"`, `revision: "1"`, `default: false`, and one PyPI upstream (`id: "pypi"`, `ecosystem: "pypi"`, `base_url: "https://pypi.org/"`, and `artifact_bases` approving `https://files.pythonhosted.org/packages/`). The profile SHALL declare no LAN `addresses` or credentials.

#### Scenario: Inspect the bundled PyPI mirror profile
- **WHEN** an operator or test loads `mirrors/pypi.json`
- **THEN** it validates under sandbox mirror policy with `default: false`, `base_url: "https://pypi.org/"`, and `artifact_bases: [{"base_url": "https://files.pythonhosted.org/packages/"}]`

### Requirement: Install recipe and mirror profile outside the kit
`build.sh` (Linux, standalone WSL2, macOS) and `build.ps1` (Windows PowerShell 5.1 and 7) SHALL install the architecture-matched `python3.13` recipe and PyPI mirror profile without calling Podman or building images. Each SHALL support `--arch`/`-Arch` (auto-detected, normalizing `amd64`/`x64` and `arm64`), `--recipe-dir`/`-RecipeDir`, optional `--mirror-name`/`-MirrorName` and `--mirror-default`/`-MirrorDefault`, and `0700` directory permissions on Unix.

#### Scenario: Default install on Linux or WSL2
- **WHEN** a non-root operator runs `./build.sh` on `x86_64` with `XDG_CONFIG_HOME` unset
- **THEN** `~/.config/python-toolchain` exists with mode `0700`, holds exact byte copies `python3.13-3.13.18+20261215.json` and `pypi-mirror-1.json`, and leaves no temporary files behind

#### Scenario: Install on aarch64 or Apple Silicon macOS
- **WHEN** a non-root operator runs `./build.sh` on an `aarch64` Linux host or an Apple Silicon Mac (`arm64`), or passes `--arch aarch64` / `--arch arm64` (or `-Arch aarch64` / `-Arch arm64` in `build.ps1`)
- **THEN** `python3.13-3.13.18+20261215.json` matches `recipes/python3.13.aarch64.json` byte for byte alongside `pypi-mirror-1.json` without calling Podman

#### Scenario: Default install on Windows
- **WHEN** an operator runs `.\build.ps1` on `x86_64` from Windows PowerShell 5.1 or PowerShell 7 with the kit on a local drive
- **THEN** `%LOCALAPPDATA%\python-toolchain` holds `python3.13-3.13.18+20261215.json` and `pypi-mirror-1.json` (LF, UTF-8 without BOM) without using the Podman machine

#### Scenario: Custom mirror name and default flag
- **WHEN** an operator passes `--mirror-name corporate-pypi --mirror-default` (or PowerShell equivalents)
- **THEN** `corporate-pypi-mirror-1.json` is written atomically with `"name": "corporate-pypi"`, `"default": true`, and preserved `artifact_bases`, while invalid mirror names fail before writing any file

#### Scenario: Atomic reinstall of the same versions
- **WHEN** the installed files already exist and the operator reruns `build.sh` or `build.ps1`
- **THEN** both files are replaced atomically so readers never observe a partial file

#### Scenario: Unsupported architecture or unsafe path refused
- **WHEN** the requested architecture lacks a reviewed `python3.13` recipe (for example `--arch riscv64`), `--recipe-dir`/`-RecipeDir` is inside the kit, `build.sh` runs as root or under a group/world-writable ancestor, or `build.ps1` uses a non-drive-letter path
- **THEN** the script exits nonzero before creating or modifying any file and reports an actionable diagnostic

### Requirement: Print separate toolchain and mirror registration commands
Unless `--no-register-hint`/`-NoRegisterHint` is given, each script SHALL print both installed file paths and shell-quoted registration commands from the kit directory (or `tests/` when the kit's parent contains the output directory): first `--hull-toolchain add` for `python3.13`, and separately optional `--hull-mirror add` and `verify` commands for the mirror profile. Neither script SHALL mutate sandbox libraries.

#### Scenario: Printed commands on Linux or WSL2
- **WHEN** `./build.sh` succeeds with the kit at `~/kits/python-toolchain`
- **THEN** stdout prints `cd <kit> && hull-core --hull-toolchain add <python3.13>`, followed separately by `cd <kit> && hull-core --hull-mirror add <mirror-profile>` and `hull-core --hull-mirror verify pypi`

#### Scenario: Kit cloned directly in the home directory
- **WHEN** the kit's parent directory contains the output directory (for example `~/python-toolchain` or `C:\Users\me\python-toolchain` with the default recipe directory)
- **THEN** every printed registration command enters the kit's `tests` directory so both `--hull-toolchain add` and `--hull-mirror add` pass the wrappers' writable-mount check even with worktree scope enabled

#### Scenario: Printed commands on Windows
- **WHEN** `.\build.ps1` succeeds
- **THEN** stdout prints PowerShell commands using `Set-Location -LiteralPath '...'` and single-quoted Windows paths (with apostrophes doubled) for `python3.13`, and separately for optional `--hull-mirror add` and `verify`

#### Scenario: Registration hint suppressed or script failed
- **WHEN** `--no-register-hint`/`-NoRegisterHint` is passed or either script exits nonzero
- **THEN** no registration command is printed

### Requirement: Document operator workflows across host platforms
`README.md` SHALL cover native Linux, standalone WSL2, Windows Podman Machine, and Apple Silicon macOS Podman Machine. It SHALL document prerequisites, including the Hull release it needs (sessions that set `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`, without naming a `hull-ref-N` tag) and where pip keeps its cache, `build.sh` and `build.ps1`, separate optional PyPI mirror registration (never advising `add` from `~`), opt-in `/toolchains/python3.13/env.sh` usage keeping runtime `python3` unshadowed, workspace virtual environments, explicit mirror selection (`--mirror-default` or `.hull-mirrors.json`), and both smoke tests.

#### Scenario: Operator follows README on Linux, WSL2, or Windows
- **WHEN** an operator follows `README.md` for their host platform
- **THEN** they have verified prerequisites, exact `build.sh`/`build.ps1` usage, separate toolchain and mirror registration commands that pass wrapper location checks, opt-in `env.sh` and venv guidance, explicit mirror activation guidance, removal commands, and session smoke tests

#### Scenario: Operator checks macOS Apple Silicon status
- **WHEN** an operator reads the macOS section of `README.md`
- **THEN** it documents `recipes/python3.13.aarch64.json` as reviewed and pinned, explains that `./build.sh` normalizes `arm64` to `aarch64` natively from the Mac terminal, and shows running the printed `hull-core --hull-toolchain add` and optional `--hull-mirror add`/`verify` commands directly from the Mac terminal against a shared checkout under `$HOME`

### Requirement: Verify Python offline and PyPI mirror in a session
The project SHALL provide LF-encoded `tests/smoke-python.sh` and `tests/smoke-pypi-mirror.sh`. Both SHALL first require `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`. `tests/smoke-python.sh` SHALL verify unshadowed runtime `python3`, `/toolchains/python3.13/env.sh`, pinned version, `PIP_CACHE_DIR`, `ssl`/`sqlite3`/`venv` imports, and offline workspace venv execution, cleaning up on exit. `tests/smoke-pypi-mirror.sh` SHALL verify `PIP_INDEX_URL`, empty `PIP_EXTRA_INDEX_URL`, and `pip install` through the local mirror in a temporary venv.

#### Scenario: Offline Python smoke test passes
- **WHEN** a developer runs `bash tests/smoke-python.sh` inside an offline sandbox session with `python3.13` registered
- **THEN** it verifies `python3` is not under `/toolchains/python3.13` before sourcing `env.sh`, sources `/toolchains/python3.13/env.sh`, verifies `3.13.18`, `PIP_CACHE_DIR=/hull-cache/pip`, imports `ssl`, `sqlite3`, and `venv`, creates and runs a temporary workspace virtual environment offline, exits `0`, and removes its temporary directory

#### Scenario: Offline smoke test reports missing toolchain
- **WHEN** `bash tests/smoke-python.sh` runs in a session where `/toolchains/python3.13/env.sh` is absent
- **THEN** it exits nonzero naming `python3.13` with a diagnostic pointing to `README.md` and leaves no temporary directory behind

#### Scenario: Smoke test in a session of an older Hull
- **WHEN** `bash tests/smoke-python.sh` or `bash tests/smoke-pypi-mirror.sh` runs in a session without `HULL_CACHE_DIR=/hull-cache` or `HULL_SCRATCH_DIR=/hull-scratch`
- **THEN** it exits nonzero before using the toolchain, with a message naming both variables and the README prerequisites, and leaves no file behind

#### Scenario: Mirror smoke test installs a PyPI package
- **WHEN** a developer runs `bash tests/smoke-pypi-mirror.sh [package-spec]` in a `mirror` or `provider` session with an active PyPI mirror profile
- **THEN** it verifies `PIP_INDEX_URL` targets `http://127.0.0.1:18081/mirror/.../simple/` and `PIP_EXTRA_INDEX_URL` is empty or unset, installs the requested package (default `packaging`) into a temporary workspace virtual environment using `python3.13`, verifies the installed distribution metadata, exits `0`, and removes its temporary directory
