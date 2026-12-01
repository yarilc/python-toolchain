# Proposal

## Why

The `python3.13` toolchain recipe and `pypi` dependency mirror profile are currently bundled inside `sandbox-container`, coupling Python release updates and PyPI mirror guidance to the core sandbox repository. Extracting them into this standalone `python-toolchain` kit aligns Python with the existing standalone toolchain repositories, allows independent Python release updates, and preserves the security boundary between read-only toolchain registration and operator-approved mirror destinations.

## What Changes

- Publish the reviewed schema 2 Python 3.13 recipe at `recipes/python3.13.x86_64.json`, pinning CPython `3.13.18+20261110` (`astral-sh/python-build-standalone` `install_only` tarball verified by SHA-256), keeping `"default": false` so the runtime image's system `python3` remains unshadowed on default `PATH`, configuring `PIP_CACHE_DIR=/tmp/pip-cache`, declaring `registries: ["pypi"]`, and updating its mirror note for standalone file-path registration.
- Publish the companion schema 1 PyPI mirror profile at `mirrors/pypi.json` (`name: "pypi"`, `revision: "1"`, `default: false`, index `https://pypi.org/`, and wheel/sdist artifact prefix `https://files.pythonhosted.org/packages/`), with no LAN exceptions or credentials.
- Add zero-build host installer scripts `build.sh` (Linux, standalone WSL2, macOS) and `build.ps1` (Windows PowerShell 5.1 and 7) that install the architecture-matched Python recipe and companion PyPI mirror profile atomically outside the kit (enforcing `0700` permissions and `trusted()` ancestor checks on Unix and local drive-letter checks on Windows) and print two separate registration blocks: `--container-toolchain add` and separately optional `--container-mirror add` plus `--container-mirror verify`.
- Add `README.md` covering native Linux, standalone WSL2, Windows Podman Machine, and current macOS/ARM64 status, including opt-in `/toolchains/python3.13/env.sh` activation, workspace virtual environments, explicit mirror selection (`--mirror-default` or `.sandbox-mirrors.json`) required because `python3.13` is non-default, and offline/mirror smoke testing.
- Add offline session smoke test (`tests/smoke-python.sh`), PyPI mirror session smoke test (`tests/smoke-pypi-mirror.sh`), host installer test suites (`tests/test_build_sh.py` and `tests/build_ps1_tests.ps1`), and repository configuration (`.gitignore`, `.gitattributes`).

## Capabilities

### New Capabilities
- `python-toolchain`: Standalone Python 3.13 sandbox toolchain recipe, companion PyPI dependency mirror profile, cross-platform zero-build host installers, operator documentation, and offline/mirror verification suites.

### Modified Capabilities

## Impact

- New files are scoped exclusively to the `python-toolchain` repository; `sandbox-container` and sibling wrappers are not modified by this change (removal of the bundled catalog entries from `sandbox-container` is tracked as a separate later phase).
- Works with all shared sandbox wrappers (`sandbox-container`, `claude-container`, `codex-container`, `opencode-container`, `pi-container`, `antigravity-container`) supporting toolchain schema 2 and dependency mirror schema 1 via file-path `--container-toolchain add` and `--container-mirror add`.
- Neither `build.sh` nor `build.ps1` requires Podman or network access; `--container-toolchain add` downloads and SHA-256-verifies the pinned `python-build-standalone` HTTPS archive on demand during registration.
