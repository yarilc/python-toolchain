# Tasks

## 1. ARM64 Python 3.13 recipe and host tests

- [x] 1.1 Create `recipes/python3.13.aarch64.json` (LF, UTF-8 without BOM) pinning `cpython-3.13.18%2B20261110-aarch64-unknown-linux-gnu-install_only.tar.gz` with verified SHA-256 `d25a65036d5e149db902fa52ad65878d0c00e9301360ec197832f99063087e9e`; update `tests/test_build_sh.py` (including sibling `sandbox-container` cross-validation) and `tests/build_ps1_tests.ps1` to test `recipes/python3.13.aarch64.json`, `--arch aarch64` / `--arch arm64` (`-Arch aarch64` / `-Arch arm64`), and unsupported-architecture errors listing `aarch64, x86_64`, and verify with `python3 -m unittest discover -s tests -v`.

## 2. macOS Model B and dual-architecture documentation

- [x] 2.1 Update `README.md` (intro, Architecture status table, and `macOS (Apple Silicon Podman Machine)` section) for dual-architecture support and the native Mac terminal workflow (Model B, `sandbox-ref-47+` and `sandbox-ref-48+`), update `ReadmeTests` in `tests/test_build_sh.py`, and verify with `python3 -m unittest discover -s tests -v` (with `SANDBOX_CONTAINER_DIR` set), ShellCheck, `git diff --check`, and `openspec validate add-aarch64-and-macos-support --strict`.

## Follow-up after closure

- On an Apple Silicon Mac (`libkrun` Podman Machine, SELinux `Enforcing`, `sandbox-ref-48+`): run `./build.sh` from a shared checkout (`~/kits/python-toolchain`), register `python3.13` and optionally `pypi`, and run `bash tests/smoke-python.sh` and `bash tests/smoke-pypi-mirror.sh`.
- On Windows PowerShell 5.1 / 7: run `tests\build_ps1_tests.ps1`.
