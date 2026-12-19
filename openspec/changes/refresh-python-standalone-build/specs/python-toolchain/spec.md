# Spec Delta

## MODIFIED Requirements

### Requirement: Publish a pinned Python 3.13 recipe
The project SHALL publish schema 2 recipes `recipes/python3.13.<arch>.json` for both `x86_64` and `aarch64`. Each recipe SHALL pin the `astral-sh/python-build-standalone` `3.13.18+20261215` HTTPS archive by SHA-256 with `strip_components: 1`, set `path: ["bin"]`, `PIP_CACHE_DIR=/hull-cache/pip`, `registries: ["pypi"]`, `check: ["python3.13", "--version"]`, and `default: false`, with notes under 300 characters referencing `--hull-mirror add <file>`.

#### Scenario: Recipe pins CPython 3.13.18+20261210 by SHA-256
- **WHEN** an operator inspects a previously installed x86_64 recipe for the 20261210 build after installing the new kit
- **THEN** the previous versioned recipe keeps its original source URL and checksum

#### Scenario: Recipe pins CPython 3.13.18+20261210 for aarch64 by SHA-256
- **WHEN** an operator inspects a previously installed aarch64 recipe for the 20261210 build after installing the new kit
- **THEN** the previous versioned recipe keeps its original aarch64 source URL and checksum

#### Scenario: Recipe pins CPython 3.13.18+20261215 by SHA-256
- **WHEN** an operator or test inspects `recipes/python3.13.x86_64.json`
- **THEN** it conforms to sandbox toolchain schema 2, pins `https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-x86_64-unknown-linux-gnu-install_only.tar.gz` with SHA-256 `f047c0214cc4e037b2189b0d48be9e499bb51d8342fe981d4584b2e1414f9740`, sets `default: false` and `registries: ["pypi"]`, and validates under sandbox toolchain policy

#### Scenario: Recipe pins CPython 3.13.18+20261215 for aarch64 by SHA-256
- **WHEN** an operator or test inspects `recipes/python3.13.aarch64.json`
- **THEN** it conforms to sandbox toolchain schema 2, pins `https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-aarch64-unknown-linux-gnu-install_only.tar.gz` with SHA-256 `afa942232391bfac4d2be350fc27cb5d9cff324ec3f1e6c512d7d3d9d59d8737` and `strip_components: 1`, and keeps the same version, `default`, `path`, `env`, `registries`, `notes`, and `check` as `recipes/python3.13.x86_64.json`

#### Scenario: Register the Python 3.13 toolchain
- **WHEN** an operator runs the printed `--hull-toolchain add` command for `python3.13` with any shared wrapper
- **THEN** `/toolchains/python3.13` is installed, verified offline against the runtime image, listed in `/toolchains/toolchains.md` as non-default, and leaves `/usr/bin/python3` first on default `PATH`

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
