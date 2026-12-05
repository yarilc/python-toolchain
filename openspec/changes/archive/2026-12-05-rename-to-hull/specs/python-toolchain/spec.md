# Spec Delta

## MODIFIED Requirements

### Requirement: Publish a pinned Python 3.13 recipe
The project SHALL publish schema 2 recipes `recipes/python3.13.<arch>.json` for both `x86_64` and `aarch64`. Each recipe SHALL pin the `astral-sh/python-build-standalone` `3.13.18+20261110` HTTPS archive by SHA-256 with `strip_components: 1`, set `path: ["bin"]`, `PIP_CACHE_DIR=/tmp/pip-cache`, `registries: ["pypi"]`, `check: ["python3.13", "--version"]`, and `default: false`, with notes under 300 characters referencing `--hull-mirror add <file>`.

#### Scenario: Recipe pins CPython 3.13.18+20261110 by SHA-256
- **WHEN** an operator or test inspects `recipes/python3.13.x86_64.json`
- **THEN** it conforms to sandbox toolchain schema 2, pins `https://github.com/astral-sh/python-build-standalone/releases/download/20261110/cpython-3.13.18%2B20261110-x86_64-unknown-linux-gnu-install_only.tar.gz` with SHA-256 `50c774f6674740739f791c05a9177ed03e2fe02abebda9bca3512eb7309b37cc`, sets `default: false` and `registries: ["pypi"]`, and validates under sandbox toolchain policy

#### Scenario: Recipe pins CPython 3.13.18+20261110 for aarch64 by SHA-256
- **WHEN** an operator or test inspects `recipes/python3.13.aarch64.json`
- **THEN** it conforms to sandbox toolchain schema 2, pins `https://github.com/astral-sh/python-build-standalone/releases/download/20261110/cpython-3.13.18%2B20261110-aarch64-unknown-linux-gnu-install_only.tar.gz` with SHA-256 `d25a65036d5e149db902fa52ad65878d0c00e9301360ec197832f99063087e9e` and `strip_components: 1`, and keeps the same version, `default`, `path`, `env`, `registries`, `notes`, and `check` as `recipes/python3.13.x86_64.json`

#### Scenario: Register the Python 3.13 toolchain
- **WHEN** an operator runs the printed `--hull-toolchain add` command for `python3.13` with any shared wrapper
- **THEN** `/toolchains/python3.13` is installed, verified offline against the runtime image, listed in `/toolchains/toolchains.md` as non-default, and leaves `/usr/bin/python3` first on default `PATH`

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
`README.md` SHALL cover native Linux, standalone WSL2, Windows Podman Machine, and Apple Silicon macOS Podman Machine. It SHALL document prerequisites, `build.sh` and `build.ps1`, separate optional PyPI mirror registration (never advising `add` from `~`), opt-in `/toolchains/python3.13/env.sh` usage keeping runtime `python3` unshadowed, workspace virtual environments, explicit mirror selection (`--mirror-default` or `.hull-mirrors.json`), and both smoke tests.

#### Scenario: Operator follows README on Linux, WSL2, or Windows
- **WHEN** an operator follows `README.md` for their host platform
- **THEN** they have verified prerequisites, exact `build.sh`/`build.ps1` usage, separate toolchain and mirror registration commands that pass wrapper location checks, opt-in `env.sh` and venv guidance, explicit mirror activation guidance, removal commands, and session smoke tests

#### Scenario: Operator checks macOS Apple Silicon status
- **WHEN** an operator reads the macOS section of `README.md`
- **THEN** it documents `recipes/python3.13.aarch64.json` as reviewed and pinned, explains that `./build.sh` normalizes `arm64` to `aarch64` natively from the Mac terminal, and shows running the printed `hull-core --hull-toolchain add` and optional `--hull-mirror add`/`verify` commands directly from the Mac terminal against a shared checkout under `$HOME`
