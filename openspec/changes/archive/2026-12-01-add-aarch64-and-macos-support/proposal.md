# Proposal

## Why

`python-toolchain` currently pins only `recipes/python3.13.x86_64.json`, so running `./build.sh` on an Apple Silicon Mac (`arm64` -> `aarch64`) or a native Linux `aarch64` host fails with an unsupported-architecture error. With `sandbox-container` `sandbox-ref-47` (native macOS managed command) and `sandbox-ref-48` (enforcing SELinux toolchain library labeling), Apple Silicon operators can install and register Python 3.13 natively from the Mac terminal once a reviewed `aarch64` variant is published.

## What Changes

- Publish `recipes/python3.13.aarch64.json` pinning the official `astral-sh/python-build-standalone` `3.13.18+20261110` `aarch64-unknown-linux-gnu-install_only.tar.gz` archive by its verified SHA-256 (`d25a65036d5e149db902fa52ad65878d0c00e9301360ec197832f99063087e9e`, `strip_components: 1`), matching `recipes/python3.13.x86_64.json` across `default`, `path`, `env`, `registries`, `notes`, and `check`.
- Update `README.md` to document dual-architecture (`x86_64` and `aarch64`) support and the native Apple Silicon macOS operator workflow (Model B, running `./build.sh` and the printed registration commands directly from the Mac terminal).
- Extend `tests/test_build_sh.py` (including sibling `sandbox-container` cross-validation) and `tests/build_ps1_tests.ps1` to validate `recipes/python3.13.aarch64.json`, `--arch aarch64` / `--arch arm64` (`-Arch aarch64` / `-Arch arm64`) installation, updated unsupported-architecture reporting (`aarch64, x86_64`), and updated `README.md` coverage.

## Capabilities

### New Capabilities

### Modified Capabilities
- `python-toolchain`: Add a reviewed `recipes/python3.13.aarch64.json` variant, update architecture selection and unsupported-architecture scenarios, and document the native Apple Silicon macOS workflow.

## Impact

- New recipe file: `recipes/python3.13.aarch64.json` (zero changes required to `build.sh`, `build.ps1`, `mirrors/pypi.json`, or `tests/smoke-*.sh`).
- Updated documentation: `README.md`.
- Updated host tests: `tests/test_build_sh.py` and `tests/build_ps1_tests.ps1`.
- No breaking changes for `x86_64` operators.
