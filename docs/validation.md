# Validation record

## align-archive-kits-scripts-docs-and-specs (2026-12-27)

### Environment

- Linux `aarch64`, Python 3.11.2, OpenSpec 2.4.1.
- Unit tests ran in a fresh private `0700` directory under the workspace
  `.scratch/<topic>/`, given as `TMPDIR`, `HULL_TEST_TMPDIR` and
  `PYTHON_TOOLCHAIN_TEST_TMPDIR`, with `HULL_REFERENCE_DIR=<hull-core>`.
- PowerShell checks ran offline in `localhost/powershell:1.1.0`
  (`--network=none --pull=never --user 1000:1000`, read-only checkout,
  `/work` tmpfs): PowerShell 7.6.11, PSScriptAnalyzer 1.25.0.

### Verification

| Check | Result |
| --- | --- |
| Task 1.1 red: wrapper-list assertions | Python suite: `Ran 29 tests`, `FAILED (failures=1)` on `test_default_install_creates_0700_dir_and_separate_registration_hints` (missing `any sandbox wrapper (hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate)`); PowerShell: `Summary: 10 passed, 1 failed` with `registration hint does not name all seven Hull wrappers`. |
| Task 1.2 green: wrapper list in `build.sh` and `build.ps1` | Python suite: `Ran 29 tests`, `OK`; PowerShell: `Summary: 11 passed, 0 failed`; `grep -c 'hull-opal' build.sh build.ps1` reported 1 for each file; `git diff main -- build.sh build.ps1` changed only those two lines. |
| Task 2.1 red: README library and recovery tests | `Ran 31 tests`, `FAILED (failures=12)` in `test_readme_describes_libraries_and_podman_machine_recreation` (2 Operators, 6 Windows, 3 macOS checks and the obsolete-sentence check); `test_readme_names_the_minimum_hull_in_every_platform_section` passed. |
| Task 2.2 green: README library locations, recovery and CA commands | `Ran 31 tests`, `OK`; all 4 `ReadmeTests` passed; `grep -n 'its toolchain and mirror libraries are removed' README.md` found nothing. |
| Task 2.3: `CHANGELOG.md` `### Fixed` entries | `tests/test_release.py`: `Ran 1 test`, `OK`; `git diff main -- CHANGELOG.md` adds lines only between `## [Unreleased]` and `## [1.1.0]`; the `1.1.0` and earlier sections are unchanged. |
| Task 3.1: requirement-to-test coverage | Every named Python test and PowerShell case exists and passed (mapping below), checked against the full suite and offline PowerShell runs. |
| Task 4.1: `python3 -I -B -m unittest discover -s tests -v` | Passed: `Ran 31 tests in 1.549s`, `OK`, 0 skips, exit 0; the private temporary directory was empty afterwards. |
| Task 4.2: `tests/build_ps1_tests.ps1` offline and PSScriptAnalyzer 1.25.0 via hull-core `tools/powershell.sh` | Passed: `Summary: 11 passed, 0 failed`, exit 0; PSScriptAnalyzer exit 0 with no findings. |
| Task 4.3: `bash -n build.sh` and ShellCheck | `bash -n build.sh` exit 0; ShellCheck unavailable (recorded below). |
| Task 4.4: `package_kit.py` checks and dry run | `--check-version` printed `python-toolchain 1.1.0`; `--check-tag v1.1.0` printed `python-toolchain v1.1.0`; `--extract-notes 1.1.0` matched the unchanged `1.1.0` section; dry run printed `Packaged python-toolchain-v1.1.0.tar.gz and python-toolchain-v1.1.0.zip (9 files)` and `sha256sum -c SHA256SUMS` reported both `OK`. Dry-run digests (not release digests): tar `67143151ca72fb1ab6f3f46150ab04bc0ee51cb52511bb77ab4dc67d845463be`, zip `211fc8cff05e9bb0bd712383ba24b51194831ce19fed442c865a4bd05938fd4e`. |
| Task 4.5: `hull-core/tools/update-check.py inventory` | Passed: exit 0; `Inventory gaps` and `Copies that differ` empty; no gap or differing copy for `python-toolchain`. |
| Task 4.6: text checks | `git diff --check main` exit 0; no CRLF or UTF-8 BOM in changed files; Markdown link, anchor and GFM table-cell check on `README.md`, `CHANGELOG.md`, `AGENTS.md` and `docs/validation.md`: `checked 4 files; problems 0`; no unescaped pipe in a table code span needed a fix. |
| Task 4.7: scope | `git diff --exit-code main -- VERSION recipes/ mirrors/ .github/ release.json release-smoke.json tests/smoke-*.sh` exit 0; `git diff main --stat` lists only `build.sh`, `build.ps1`, `README.md`, `CHANGELOG.md`, `docs/validation.md`, `tests/test_build_sh.py`, `tests/build_ps1_tests.ps1` and `openspec/changes/align-archive-kits-scripts-docs-and-specs/`; `CHANGELOG.md` `1.1.0` unchanged. |
| Task 4.8: OpenSpec validation and archive simulation | `openspec validate align-archive-kits-scripts-docs-and-specs --strict` reported the change valid (exit 0); pre-archive `openspec validate --all --strict` listed only the 2 pre-archive `>500`-character `spec/python-toolchain` warnings and no errors (strict exit 1); on a scratch copy, `openspec archive align-archive-kits-scripts-docs-and-specs --yes` applied `+ 6 added, ~ 2 modified` and post-archive `openspec validate --all --strict` reported `Totals: 1 passed, 0 failed (1 items)` with 0 errors and 0 warnings. |
| Task 4.9: no workstation path, personal detail or AI model | Scan of added lines reported 0 findings. |
| Task 4.11: privacy checks | `python3 -I .github/scripts/privacy.py staged` exited 0 before each commit; `python3 -I .github/scripts/privacy.py check --ref refs/heads/align-archive-kits-scripts-docs-and-specs` exited 0 on implementation commit `c175377814e87ce75fa6dbaf24abe30b1fda5b1d` and on the final record commit. |

**Requirement-to-test mapping (task 3.1).**

- **A kit outside a subdirectory stops with relocation guidance:** Python
  tests `test_kit_in_home_without_tests_directory_is_refused` and
  `test_kit_cloned_in_home_uses_tests_as_register_dir`; PowerShell cases
  "Kit placed directly under home without tests directory is refused before
  writing" and "Kit cloned directly under home parent uses tests directory
  for registration".
- **Windows recipes are published read-only:** PowerShell case "Windows
  recipes are published read-only, also over a read-only recipe"; it checks
  the replacement here and the attribute only on Windows. The failed-rebuild
  and attribute cases have no automated test and move to the follow-up.
- **Operators install the kit from verified releases:** Python test
  `test_readme_installs_the_release_of_version`.
- **Registration hint names every Hull wrapper, README states the minimum
  Hull and README describes the libraries and Podman Machine recovery:** the
  tests of groups 1 and 2: `test_default_install_creates_0700_dir_and_separate_registration_hints`,
  `test_readme_describes_libraries_and_podman_machine_recreation` and
  `test_readme_names_the_minimum_hull_in_every_platform_section`.

### Unavailable in this session

- **ShellCheck (task 4.3):** the pinned ShellCheck image
  (`docker.io/koalaman/shellcheck@sha256:f619045892a01fc24fca1f0e496db18fc4f8db6f71bd691d3042ad33bfac6514`)
  is not in the session's engine (`podman image exists` exited 1); `bash -n
  build.sh` ran instead.
- **markdownlint (task 4.6):** markdownlint is not installed in this session;
  the relative-link, anchor and GFM table-cell check replaced it and reported
  no error.
- **Live Hull session smoke tests:** no live Hull session with a registered
  kit is available in this session; `recipes/` and `tests/smoke-*.sh` did not
  change.
- **Windows PowerShell 5.1, Windows-only read-only cases, and recreated
  Podman Machine on Windows and macOS:** these checks need a Windows host and
  those hosts; the Linux run covers the replacement path of the read-only
  case only.

### Follow-up

- On Windows, run `tests\build_ps1_tests.ps1` with Windows PowerShell 5.1 and
  PowerShell 7. Check the read-only attribute after a first build and a
  rebuild, and that a failed replacement keeps the earlier recipe read-only.
- On Windows and on macOS, recreate the `hull` Podman Machine with the recipe
  and the mirror profile registered. Rerun `--hull-setup`, accept the restore
  prompt, and check that `--hull-toolchain list` and `--hull-mirror list` show
  them with no new `add`.
- ShellCheck with the pinned image, hosted CI, and the session smoke tests of
  the next kit release.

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
