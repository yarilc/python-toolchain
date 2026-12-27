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
`README.md` SHALL cover native Linux, standalone WSL2, the Windows Podman Machine and the Apple Silicon macOS Podman Machine. It SHALL document the prerequisites, where pip keeps its cache, `build.sh` and `build.ps1`, separate optional PyPI mirror registration that never runs from `~`, opt-in `/toolchains/python3.13/env.sh` that keeps runtime `python3` unshadowed, workspace virtual environments, and explicit mirror selection (`--mirror-default` or `.hull-mirrors.json`).

#### Scenario: Operator follows README on Linux, WSL2, or Windows
- **WHEN** an operator follows `README.md` for their host platform
- **THEN** they have verified prerequisites, exact `build.sh`/`build.ps1` usage, separate toolchain and mirror registration commands that pass wrapper location checks, opt-in `env.sh` and venv guidance, explicit mirror activation guidance, removal commands, and checks of the installation with `--hull-toolchain verify python3.13` and `--hull-mirror verify pypi`

#### Scenario: Operator checks macOS Apple Silicon status
- **WHEN** an operator reads the macOS section of `README.md`
- **THEN** it documents `recipes/python3.13.aarch64.json` as reviewed and pinned, explains that `./build.sh` normalizes `arm64` to `aarch64` natively from the Mac terminal, and shows running the printed `hull-core --hull-toolchain add` and optional `--hull-mirror add`/`verify` commands directly from the Mac terminal against a kit extracted under `~/kits/`

### Requirement: Verify Python offline and PyPI mirror in a session
The kit SHALL ship LF-encoded `tests/smoke-python.sh` and `tests/smoke-pypi-mirror.sh`, which first require `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`. The first SHALL verify offline unshadowed runtime `python3`, the toolchain's `env.sh`, version and `PIP_CACHE_DIR`, the `ssl`, `sqlite3` and `venv` modules, and a workspace venv, cleaning up on exit. The second SHALL verify the pip mirror settings and a `pip install` through the mirror in a temporary venv.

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

### Requirement: Registration hint names every Hull wrapper
When `build.sh` or `build.ps1` prints its registration commands, it SHALL name every Hull wrapper that can run them, in the order of the wrapper list in `README.md`: `hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate`.

#### Scenario: Hint printed by build.sh
- **WHEN** `./build.sh` succeeds without `--no-register-hint`
- **THEN** its output says that any sandbox wrapper (`hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate`) can run the printed commands

#### Scenario: Hint printed by build.ps1
- **WHEN** `.\build.ps1` succeeds without `-NoRegisterHint`
- **THEN** it names the same seven wrappers, in the same order, before the PowerShell commands

### Requirement: A kit outside a subdirectory stops with relocation guidance
When `build.sh` or `build.ps1` would register from the kit's `tests/` directory, because the kit's parent holds the output directory, and that directory is missing, as in a release archive extracted directly in the home directory, the script SHALL stop before writing any file. Its message SHALL name the missing directory and tell the operator to move the kit into a subdirectory such as `~/kits/` or `C:\Kits\`.

#### Scenario: Archive extracted in the home directory
- **WHEN** an operator runs `./build.sh` from `~/python-toolchain-vX.Y.Z`, extracted from the release archive, with the default recipe directory under `~/.config`
- **THEN** the script exits nonzero, writes no file, names `~/python-toolchain-vX.Y.Z/tests`, and tells the operator to move the kit into a subdirectory such as `~/kits/`

#### Scenario: Archive extracted in the Windows profile directory
- **WHEN** an operator runs `.\build.ps1` from a kit extracted directly in the profile directory that holds `%LOCALAPPDATA%`, with the default recipe directory
- **THEN** the script exits nonzero, creates no recipe directory, prints no registration command, and tells the operator to move the kit into a subdirectory such as `C:\Kits\`

#### Scenario: Archive extracted under a kit directory
- **WHEN** the operator extracts the same archive under `~/kits/` or `C:\Kits\` and runs the build script
- **THEN** the script writes its files and prints registration commands that enter the kit directory

### Requirement: Windows recipes are published read-only
`build.ps1` SHALL publish the `python3.13` recipe on Windows with the read-only attribute before it reports success, so that `--hull-toolchain add` accepts it under default DrvFS permissions. A rebuild SHALL replace a read-only recipe and leave the new one read-only. When a recipe cannot be replaced or its attribute cannot be set, the build SHALL exit nonzero, name the recipe and print no registration command.

#### Scenario: First build
- **WHEN** an operator runs `.\build.ps1` on Windows and no recipe exists
- **THEN** the build succeeds, the published recipe has the read-only attribute, and the printed `--hull-toolchain add` commands register it without a permission error

#### Scenario: Rebuild over a read-only recipe
- **WHEN** the operator reruns `.\build.ps1` and a recipe from an earlier build is read-only
- **THEN** the build replaces the recipe and the new recipe has the read-only attribute

#### Scenario: Failed rebuild
- **WHEN** the build cannot replace an existing read-only recipe
- **THEN** the build exits nonzero with a diagnostic that names the recipe, prints no registration command, and the existing recipe keeps its read-only attribute

#### Scenario: Attribute cannot be set
- **WHEN** the build cannot set the read-only attribute on a published recipe
- **THEN** the build exits nonzero with a diagnostic that names the recipe and prints no registration command

### Requirement: Operators install the kit from verified releases
For each platform, `README.md` SHALL install the kit from its published GitHub Release: download, checksum and attestation verification, extraction under `~/kits/` or `C:\Kits\`, then the build and the printed commands. Upgrade and rollback SHALL use releases. Operator sections SHALL check an installation with `--hull-toolchain verify`. `git clone`, `git pull`, smoke tests and host unit tests SHALL appear only in the maintainer section, which starts from a clone.

#### Scenario: First installation on Linux, WSL2 or macOS
- **WHEN** an operator follows the Linux and WSL2 or the macOS section for kit version `X.Y.Z`
- **THEN** the steps download `python-toolchain-vX.Y.Z.tar.gz` and `SHA256SUMS` from the kit's GitHub Release, verify the checksum with `sha256sum` (`shasum -a 256` on macOS) and the attestation with `gh attestation verify`, extract the archive under `~/kits/`, and run `./build.sh` and the printed commands from `~/kits/python-toolchain-vX.Y.Z`

#### Scenario: First installation on Windows
- **WHEN** an operator follows the Windows section for kit version `X.Y.Z`
- **THEN** the steps download `python-toolchain-vX.Y.Z.zip` and `SHA256SUMS`, compare the archive's SHA-256 with its `SHA256SUMS` line in PowerShell, verify its attestation, extract it under `C:\Kits\`, and run `.\build.ps1` and the printed commands from `C:\Kits\python-toolchain-vX.Y.Z`
- **AND** the section explains how to unblock the extracted scripts when the archive was downloaded with a browser

#### Scenario: Upgrade and rollback
- **WHEN** an operator reads "Upgrading and rolling back"
- **THEN** an upgrade installs the new release next to the previous one, builds it, registers its printed recipe, and keeps the previous directory until rollback is no longer needed
- **AND** a rollback builds the previous release again in its directory and registers its printed recipe

#### Scenario: Operator steps use only archive files
- **WHEN** an operator follows any operator section of `README.md` from an extracted archive
- **THEN** every file and command it uses is in the archive or installed by the wrappers, and the installation is checked with `--hull-toolchain verify python3.13`
- **AND** `git clone`, `git pull`, the smoke tests and the host unit tests appear only under "Maintainers: working from a clone"

### Requirement: README states the minimum Hull
The prerequisites of each platform section in `README.md` SHALL name Hull `v1.2.0` or later, whose sessions set `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`, and SHALL give the command that shows both variables in a session. `README.md` SHALL name no `hull-ref-N` tag.

#### Scenario: Operator checks the minimum Hull
- **WHEN** an operator reads the prerequisites of the Linux and WSL2, Windows or macOS section
- **THEN** they name a Hull release at `v1.2.0` or later and the two session variables, say that `echo "$HULL_CACHE_DIR $HULL_SCRATCH_DIR"` must print `/hull-cache /hull-scratch` in a session, and name no `hull-ref-N` tag

### Requirement: README describes the libraries and Podman Machine recovery
`README.md` SHALL say where the toolchain and mirror libraries live: on the host on native Linux and standalone WSL2, and, through the Windows or macOS Podman Machine, extracted toolchains inside the machine with mirror profiles and recipe snapshots on the host. After the machine is recreated, it SHALL restore toolchains through the `--hull-setup` prompt or `hull-core --hull-toolchain restore`, with no new registration. Windows host CA commands SHALL name the `hull` machine.

#### Scenario: Library locations
- **WHEN** an operator reads the start of the Operators section of `README.md`
- **THEN** it names `~/.local/share/hull-toolchains` and `~/.local/share/hull-mirrors` for native Linux and standalone WSL2, and `%USERPROFILE%\.config\hull\shared\` and `~/.config/hull/shared/` as the host directories of the Windows and macOS Podman Machine

#### Scenario: Podman Machine recreated on Windows
- **WHEN** an operator reads the Windows section after recreating the Podman Machine
- **THEN** it says that the extracted toolchains are removed, that mirror profiles stay in `%USERPROFILE%\.config\hull\shared\mirrors\` and recipe snapshots in `%USERPROFILE%\.config\hull\shared\toolchains\`, and that rerunning `--hull-setup` and accepting its restore prompt, or running `hull-core --hull-toolchain restore`, restores the toolchains with no new `add`

#### Scenario: Podman Machine recreated on macOS
- **WHEN** an operator reads the macOS section after recreating the Podman Machine
- **THEN** it says that the extracted toolchains are removed, that mirror profiles stay in `~/.config/hull/shared/mirrors/` and recipe snapshots in `~/.config/hull/shared/toolchains/`, and that rerunning `--hull-setup` and accepting its restore prompt, or running `hull-core --hull-toolchain restore`, restores the toolchains with no new `add`

#### Scenario: Host CA import on Windows
- **WHEN** an operator behind a TLS-intercepting proxy reads the Windows prerequisites
- **THEN** they enable host CA trust in `--hull-install` / `--hull-setup`, or run `podman machine stop hull`, `podman machine set hull --import-native-ca` and `podman machine start hull`, and no `podman machine stop`, `set` or `start` command in `README.md` omits the machine name
