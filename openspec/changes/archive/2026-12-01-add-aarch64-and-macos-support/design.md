# Design

## Context

See `proposal.md` for motivation. `python-toolchain` already implements architecture discovery in `build.sh` and `build.ps1` (normalizing `amd64`/`x64` to `x86_64` and `arm64` to `aarch64`, scanning `recipes/python3.13.*.json`).

Direct upstream verification on 2026-12-01 downloaded `cpython-3.13.18+20261110-aarch64-unknown-linux-gnu-install_only.tar.gz` from `astral-sh/python-build-standalone` release `20261110`, confirmed its SHA-256 (`d25a65036d5e149db902fa52ad65878d0c00e9301360ec197832f99063087e9e`) matches the official `SHA256SUMS` file, and confirmed the archive layout (`python/` top-level directory with `python/bin/python3.13`, matching `strip_components: 1`).

## Goals / Non-Goals

**Goals:**
- Publish `recipes/python3.13.aarch64.json` pinned by verified SHA-256.
- Document the native Apple Silicon macOS Model B workflow (`sandbox-ref-47+` and `sandbox-ref-48+`) in `README.md`.
- Verify `recipes/python3.13.aarch64.json` through both host unit tests and sibling `sandbox-container` schema/policy cross-validation.

**Non-Goals:**
- Changing the Python release (`3.13.18+20261110`), modifying `build.sh`/`build.ps1`, or altering `mirrors/pypi.json`.

## Decisions

1. **Match the `install_only` glibc archive layout used on `x86_64`.**
   - `cpython-3.13.18+20261110-aarch64-unknown-linux-gnu-install_only.tar.gz` matches `recipes/python3.13.x86_64.json` in layout (`strip_components: 1`), `default: false`, `PIP_CACHE_DIR=/tmp/pip-cache`, `registries: ["pypi"]`, and `check: ["python3.13", "--version"]`.
2. **Document native macOS Model B workflow.**
   - Operators clone `~/kits/python-toolchain` under `$HOME` on the Mac, run `./build.sh` natively (`arm64` -> `aarch64`), and run the printed `sandbox-container --container-toolchain add` and optional `--container-mirror add`/`verify` commands directly from the Mac terminal.

## Risks / Trade-offs

- [Real Apple Silicon execution of `python3.13` cannot run inside this x86_64 WSL2 session] → Archive SHA-256 and internal layout were verified directly from upstream, and host unit + `sandbox-container` policy cross-validation verify the recipe; full Apple Silicon registration and `smoke-python.sh` / `smoke-pypi-mirror.sh` follow in hardware validation.
