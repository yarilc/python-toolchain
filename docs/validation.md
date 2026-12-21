# Validation record

## Kit pin refresh (2026-12-21)

Maintenance update on branch `refresh-kit-pins` (edit commit `302f31f`),
applying the admitted `python-build-standalone` build refresh from the
family-wide "Kit update check (2026-12-21)" in `hull-core` `docs/validation.md`
and naming Hull `v1.2.0` as the minimum Hull prerequisite in `README.md` and
`CHANGELOG.md` (per `toolchain-kit-storage`). Removed the superseded OpenSpec
plan `openspec/changes/refresh-python-standalone-build` per
`define-two-cycle-process`.

### Environment

- Hull session on Linux `aarch64` (Debian 12 runtime image), Python 3.11.2,
  OpenSpec 2.3.0, with network access enabled for the `aarch64` archive
  verification.
- PowerShell checks ran offline in `localhost/powershell:1.0.0` (PowerShell
  7.6.11 LTS, PSScriptAnalyzer 1.25.0).
- ShellCheck 0.12.0 ran offline via `hull-core/tools/shellcheck.sh`
  (`docker.io/koalaman/shellcheck@sha256:f619045892a01fc24fca1f0e496db18fc4f8db6f71bd691d3042ad33bfac6514`,
  `linux/amd64` under emulation).

### Admission

Check time: `2026-12-21T16:19Z` (36-hour threshold: `2026-12-20T04:19Z`).

| Input | Previous pin | Releases after the pin (publication time, source) | Excluded (condition, source read) | Decision | Pending (candidate at) |
| --- | --- | --- | --- | --- | --- |
| `astral-sh/python-build-standalone` CPython 3.13 (`recipes/python3.13.{x86_64,aarch64}.json`) | `3.13.18+20261210` (12-10T18:35Z) | `20261211` (12-11T16:06Z), `20261215` (12-15T21:46:23Z); GitHub `published_at` | none; release notes read (`20261211` macOS-only; `20261215` fixes `sys.exec_prefix` on Linux for CPython 3.11–3.13 when `python` is a symlink or `libpython` is embedded; CPython stays `3.13.18`) | admit `3.13.18+20261215` (`x86_64` SHA-256 `f047c0214cc4e037b2189b0d48be9e499bb51d8342fe981d4584b2e1414f9740`, `aarch64` SHA-256 `afa942232391bfac4d2be350fc27cb5d9cff324ec3f1e6c512d7d3d9d59d8737`) | none |

### Main spec lines updated in place

`openspec/specs/python-toolchain/spec.md`:

- Lines 10, 12, 14, 16, 18: build tag `3.13.18+20261210` -> `3.13.18+20261215`, release URLs (`20261210` -> `20261215`), and `x86_64`/`aarch64` SHA-256 values.
- Lines 36, 40, 44: installed recipe filename `python3.13-3.13.18+20261210.json` -> `python3.13-3.13.18+20261215.json`.

### Verification

Unit tests ran in a `Gemini Hydrogen` subagent from a prepared script with its
own scratch directory and log; the report was verified directly against the
log.

| Check | Result |
| --- | --- |
| `python3 -B -m unittest discover -v -s tests -p 'test_*.py'` | Pass: 29 tests, OK |
| `hull-core/setup/toolchains.py validate_recipe` on `recipes/python3.13.{x86_64,aarch64}.json` | Pass |
| Real `aarch64` `cpython-3.13.18+20261215` download, SHA-256 check, extraction (`strip_components=1`), `python3.13 --version`, `ssl`, `sqlite3`, `venv`, and `sys.exec_prefix` check | Pass: SHA-256 `afa942232391…`, `Python 3.13.18`, `ssl`/`sqlite3`/`venv` and `sys.exec_prefix` OK |
| `hull-core/tools/shellcheck.sh` (ShellCheck 0.12.0, warning level) | Pass: 0 findings |
| PSScriptAnalyzer 1.25.0 (warning/error) on `build.ps1` and `tests/build_ps1_tests.ps1` | Pass: 0 findings |
| `tests/build_ps1_tests.ps1` (PowerShell 7.6.11 on Linux) | Pass: 11 passed, 0 failed |
| `openspec validate --all` | Pass: 1 passed, 0 failed (only pre-existing >500-char requirement warnings unchanged from `main`) |
| Reproducible packaging dry-run (`package_kit.py` twice + `sha256sum -c` + `cmp SHA256SUMS`), `--check-version`, `--check-tag` | Pass |
| `legacy-names.py`, CRLF check, `git diff --cached --check`, `privacy.py identity`, `privacy.py staged` | Pass |

### Unavailable in this session

- **`x86_64` archive execution, Windows PowerShell 5.1, and host `--hull-toolchain add` / offline & mirror smokes:**
  session is `aarch64` without a Windows host or host wrapper CLI.

### Follow-up

- Merged locally into `main`, awaiting push by the user and confirmation of
  hosted CI `verify` on the pushed commit.
- Candidate `v1.1.0` packaging and operator smokes on `x86_64` and `aarch64`
  (covering `move-kit-caches-to-hull-cache` under Hull `v1.2.0`) when the user
  starts the next kit release.

## Release v1.1.0 candidate (2026-12-21)

Release candidate preparation on branch `prepare-v1.1.0` (edit commit
`a9d950d`). The previous pin refresh on `main` (`a367676e5002`) passed hosted
GitHub Actions `ci.yml` (`verify`, run `50848670671`, attempt 1).

### Changes

- Bumped `VERSION` from `1.0.0` to `1.1.0`, promoted `## [Unreleased]` in
  `CHANGELOG.md` to `## [1.1.0] - 2026-12-21` with pinned components, and
  updated `README.md` and `tests/build_ps1_tests.ps1` to `1.1.0`.
- Left `release-smoke.json` unchanged pending operator smoke runs on `x86_64`
  and `aarch64` against the merged candidate commit.

### Verification

Unit tests and metadata/packaging checks ran in a `Gemini Hydrogen` subagent
from a prepared script with its own scratch directory and log; every result
was verified directly against the log.

| Check | Result |
| --- | --- |
| `package_kit.py --check-version`, `--check-tag v1.1.0`, `--extract-notes 1.1.0`, `--report-smoke` | Pass (`python-toolchain 1.1.0`, `v1.1.0`; `--report-smoke` notes `release-smoke.json` does not yet record `1.1.0`) |
| Reproducible packaging dry-run (`v1.1.0` x2 + `sha256sum -c` + `cmp SHA256SUMS`, 9 files) | Pass |
| Host unit tests (`test_build_sh` 26, `test_reference_copy` 2, `test_release` 1) | Pass: 29 tests, OK |
| PSScriptAnalyzer 1.25.0 (0 findings) and `tests/build_ps1_tests.ps1` (PowerShell 7.6.11 on Linux) | Pass: 11 passed, 0 failed |
| `openspec validate --all`, `legacy-names.py`, CRLF check, `git diff --check`, `privacy.py` | Pass |

### Follow-up

- Merged locally into `main`, awaiting push and hosted CI `verify` on the
  candidate commit.
- Operator smoke runs on `x86_64` and `aarch64` (`tests/smoke-python.sh`
  under Hull `v1.2.0`), then record only `release-smoke.json`, push, verify
  CI, and tag `v1.1.0`.
