# Tasks

## 1. Repository Scaffolding, Recipe, and Mirror Profile

- [x] 1.1 Create `.gitignore` and `.gitattributes` enforcing LF line endings for repository text, shell, JSON, Python, Markdown, and PowerShell files; verify `.gitattributes` rules and `git status` reflect only intended files.
- [x] 1.2 Author `recipes/python3.13.x86_64.json` (schema 2, CPython `3.13.18+20261110`, SHA-256 `50c774f6674740739f791c05a9177ed03e2fe02abebda9bca3512eb7309b37cc`, `strip_components: 1`, `PIP_CACHE_DIR=/tmp/pip-cache`, `registries: ["pypi"]`, `default: false`, standalone mirror note `<= 300` chars) and `mirrors/pypi.json` (schema 1, `https://pypi.org/`, `artifact_bases: [{"base_url": "https://files.pythonhosted.org/packages/"}]`, `default: false`); verify both validate cleanly against `sandbox-container/setup/toolchains.py` and `sandbox-container/setup/mirrors.py`.

## 2. Unix Installer (`build.sh`) and Unit Tests

- [x] 2.1 Implement executable `build.sh` supporting `--arch` (`amd64`/`x64`/`arm64` normalization), `--recipe-dir`, `--mirror-name`, `--mirror-default`, `--no-register-hint`, and `-h`/`--help`, with root refusal, `trusted()` ancestor validation, `0700` directory creation, atomic `0644` file installation, exact-byte default copies, and separate `--container-toolchain add` and optional `--container-mirror add`/`verify` hints (entering `tests/` when the kit's parent contains the output directory); verify syntax with `bash -n build.sh`.
- [x] 2.2 Implement `tests/test_build_sh.py` covering default install (`0700`, exact copies `python3.13-3.13.18+20261110.json` and `pypi-mirror-1.json`, no temp files), `--arch` normalization and unsupported-architecture refusal, custom `--mirror-name` and `--mirror-default` preserving `artifact_bases`, invalid mirror names, atomic reinstall, inside-kit and unsafe-ancestor refusals, home-directory `tests/` hint switching, `--no-register-hint`, and real cross-validation against `sandbox-container/setup/toolchains.py`, `setup/mirrors.py`, and `network/mirror_settings.py`; verify all tests pass with zero skips in Python 3.12 (`localhost/docgen:1.0.0`) and Rocky Linux 9 Python 3.9 (`c7307cfbcff9`) on a private `0700` tmpfs.

## 3. Windows Installer (`build.ps1`) and PowerShell Test Suite

- [x] 3.1 Implement Windows PowerShell 5.1 and 7 compatible `build.ps1` (`Set-StrictMode -Version 3`, approved PSScriptAnalyzer singular verbs/nouns, drive-letter validation, exact-byte default copy, LF UTF-8 without BOM atomic writes preserving `artifact_bases` on customization, and separate `Set-Location -LiteralPath` hints) together with `tests/build_ps1_tests.ps1` covering positive and negative installer cases; verify LF/no-BOM encoding and static PS 5.1 + PSScriptAnalyzer compliance audit.

## 4. Session Smoke Tests and Operator Documentation

- [x] 4.1 Implement executable LF-encoded `tests/smoke-python.sh` (unshadowed runtime `python3` check, `/toolchains/python3.13/env.sh` diagnostic, `3.13.18` version check, `PIP_CACHE_DIR=/tmp/pip-cache`, `ssl`/`sqlite3`/`venv` imports, offline workspace virtual environment execution, cleanup trap) and `tests/smoke-pypi-mirror.sh` (`PIP_INDEX_URL` and empty `PIP_EXTRA_INDEX_URL` checks, optional `[package-spec]` default `packaging`, temporary workspace venv `pip install` and metadata check, cleanup trap); verify with `bash -n` and targeted offline/negative shell execution tests.
- [x] 4.2 Write `README.md` covering native Linux, standalone WSL2, Windows Podman Machine, and current macOS/ARM64 status, prerequisites, `build.sh` and `build.ps1` options, separate optional PyPI mirror registration (never from `~`), opt-in `/toolchains/python3.13/env.sh` usage and workspace virtual environments, explicit mirror selection (`--mirror-default` or `.sandbox-mirrors.json`) for non-default `python3.13`, host CA trust for HTTPS archive download, removal commands, and both smoke tests; verify all documented paths, flags, and commands match implemented scripts and JSON files.

## 5. Cross-Integration and Repository Hygiene Verification

- [x] 5.1 Run end-to-end verification across the kit: confirm LF line endings and absence of UTF-8 BOM on all files, `0755` permissions on `build.sh`, `tests/smoke-python.sh`, and `tests/smoke-pypi-mirror.sh`, clean `git diff --check`, clean `python3 -m py_compile tests/test_build_sh.py`, passing `tests/test_build_sh.py` on both Python 3.12 and Rocky Linux 9 Python 3.9, and `openspec validate add-python-toolchain --strict` passing with 0 errors and 0 warnings.

## Workflow follow-up

- On a Windows host (PowerShell 5.1 and PowerShell 7), run `.\tests\build_ps1_tests.ps1` and `sandbox-container/tools/powershell.sh ../python-toolchain`.
- On a real sandbox host (`sandbox-ref-38+`), register `python3.13` and `pypi-mirror-1.json` and run `bash tests/smoke-python.sh` (offline session) and `bash tests/smoke-pypi-mirror.sh` (mirror session).
- Archive the change with `/openspec-archive-change` after implementation and review complete.
