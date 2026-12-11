# python-toolchain

A zero-build dual-architecture (`x86_64` and `aarch64`) Python 3.13 toolchain kit providing CPython `3.13.18+20261210` (`astral-sh/python-build-standalone`) and the companion PyPI dependency mirror profile for the sandbox toolchain and mirror libraries (`hull-core` and its sibling wrappers).

Both recipes pin the official `python-build-standalone` `install_only` archives by SHA-256 (`68dec75089e0cf3614071671a383e26ea5b7b76cf803da893f1b2b2fb1f832ea` for `x86_64` and `a0f158111561cb8d9d4b6dcfc28713cc2027d81606b3ff0691b0888f801fbef5` for `aarch64`) without building any image on the host. Each sets `"default": false` so the runtime image's own `/usr/bin/python3` remains unshadowed on default `PATH`, configures `PIP_CACHE_DIR=/tmp/pip-cache`, and declares `"registries": ["pypi"]`.

## Architecture status

| Target Linux architecture | Recipe | Status |
| --- | --- | --- |
| `x86_64` (`amd64`) | `recipes/python3.13.x86_64.json` | Reviewed and pinned (`3.13.18+20261210`) |
| `aarch64` (`arm64`) | `recipes/python3.13.aarch64.json` | Reviewed and pinned (`3.13.18+20261210`) |

`build.sh` and `build.ps1` auto-detect the host architecture (normalizing `amd64`/`x64` to `x86_64` and `arm64` to `aarch64`) and accept `--arch` / `-Arch`. Unsupported architectures (such as `riscv64`) exit nonzero before writing anything and list `aarch64, x86_64` as available.

## Operators

Every sandbox wrapper (`hull-core`, `hull-amber`, `hull-jade`, `hull-slate`, `hull-quartz`, or `hull-cobalt`) shares one host toolchain library (`~/.local/share/hull-toolchains`) and one host mirror library (`~/.local/share/hull-mirrors`).

`build.sh` (Linux, standalone WSL2, macOS) and `build.ps1` (Windows PowerShell 5.1 and 7) install `python3.13-3.13.18+20261210.json` and `pypi-mirror-1.json` outside every session-writable workspace and never mutate either sandbox library directly. **Toolchain registration and mirror registration are separate operator decisions:**

1. Register `python3.13-3.13.18+20261210.json` with `--hull-toolchain add`.
2. *(Optional)* Register `pypi-mirror-1.json` with `--hull-mirror add` if you want `mirror` or `provider` sessions to download packages from PyPI (`https://pypi.org/` and `https://files.pythonhosted.org/packages/`).

**Keep this kit and its output directory outside every sandbox workspace, and do not run `add` from your home directory (`~`).** Both `--hull-toolchain add` and `--hull-mirror add` refuse files inside the directory they run from (or inside its parent when setup saved the worktree scope). Always run the commands as printed by `build.sh` or `build.ps1`.

### Linux and WSL2

Use this workflow on a native Linux host or inside a standalone WSL2 Linux distribution (for example Ubuntu in WSL2) that runs its own rootless Podman engine and Linux sandbox wrapper. If you run the sandbox from Windows PowerShell with Podman Desktop's WSL-backed Podman Machine instead, follow [Windows (Podman Machine)](#windows-podman-machine).

Prerequisites:
- rootless Podman running as your own non-root user:
  ```bash
  podman info --format '{{.Host.Security.Rootless}}'   # must print: true
  ```
- a configured sandbox wrapper (`--hull-setup`; `hull-ref-1+`, `hull-ref-1+` recommended for dependency mirrors);
- Python 3 (also required by the sandbox wrappers);
- on standalone WSL2, keep this checkout and the recipe directory on the native WSL2 Linux filesystem (`~/...`, `~/.config/...`) rather than under `/mnt/c` (`drvfs`);
- HTTPS access to GitHub Releases (`github.com`) during toolchain registration only so `--hull-toolchain add` can fetch and SHA-256-verify the `python-build-standalone` archive (behind a TLS-intercepting proxy, enable host CA trust in `--hull-setup`);
- for `--hull-mirror add`, every ancestor directory of `--recipe-dir` must belong to your user or `root` and must not be writable by group or others (`chmod 700 ~/.config` if your distribution created `~/.config` with `0775`).

Install the Python 3.13 recipe and PyPI mirror profile:

```bash
git clone https://github.com/yarilc/python-toolchain.git ~/kits/python-toolchain
cd ~/kits/python-toolchain
./build.sh
```

Useful options for `build.sh`:
- `--arch x86_64|aarch64`: override architecture auto-detection.
- `--recipe-dir DIR`: write files to another private directory outside the kit (default: `${XDG_CONFIG_HOME:-$HOME/.config}/python-toolchain`, created with mode `0700`).
- `--mirror-name NAME`: override the installed mirror profile name (default: `pypi`, matching `"registries": ["pypi"]` in `python3.13`).
- `--mirror-default`: set `"default": true` on the installed mirror profile (default: `false`; recommended if you want PyPI active in every `mirror`/`provider` session without a per-workspace `.hull-mirrors.json`).
- `--no-register-hint`: omit installed paths and registration commands from stdout.

With the clone in `~/kits/python-toolchain`, `build.sh` prints separate toolchain and optional mirror commands:

```bash
cd /home/me/kits/python-toolchain && hull-core --hull-toolchain add /home/me/.config/python-toolchain/python3.13-3.13.18+20261210.json

# Optional (only if you want PyPI downloads in mirror or provider mode):
cd /home/me/kits/python-toolchain && hull-core --hull-mirror add /home/me/.config/python-toolchain/pypi-mirror-1.json
hull-core --hull-mirror verify pypi
```

Any wrapper works in place of `hull-core`. If the kit is cloned directly inside `~` (`~/python-toolchain`), `build.sh` automatically prints `cd ~/python-toolchain/tests && ...` so `add` passes the writable-mount check even with worktree scope enabled.

Managing the installed toolchain and mirror profile:

```bash
hull-core --hull-toolchain list
hull-core --hull-toolchain verify python3.13
hull-core --hull-toolchain remove python3.13

hull-core --hull-mirror list
hull-core --hull-mirror verify pypi
hull-core --hull-mirror remove pypi
```

### Windows (Podman Machine)

Use this workflow from Windows PowerShell when the sandbox runs in Podman Desktop's WSL-backed Podman Machine. If you run rootless Podman and a Linux wrapper natively inside a standalone WSL2 distribution instead, follow [Linux and WSL2](#linux-and-wsl2).

Prerequisites:
- a running rootless Podman Machine with the WSL provider and a configured sandbox wrapper (`--hull-install` / `--hull-setup`; `hull-ref-1+` recommended);
- Windows PowerShell 5.1 or PowerShell 7 allowing local scripts (for example `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`);
- this checkout and the recipe directory on a local Windows drive letter (`C:\...`; UNC shares are rejected);
- HTTPS access to GitHub Releases from the machine during registration (behind a TLS-intercepting proxy, enable host CA trust in `--hull-setup` and run `podman machine stop`, `podman machine set --import-native-ca`, `podman machine start` once).

From PowerShell in this checkout on a local drive:

```powershell
git clone https://github.com/yarilc/python-toolchain.git C:\Kits\python-toolchain
cd C:\Kits\python-toolchain
.\build.ps1
```

`build.ps1` does not call `podman.exe` or the Podman Machine. It writes `python3.13-3.13.18+20261210.json` and `pypi-mirror-1.json` (LF, UTF-8 without BOM) under `%LOCALAPPDATA%\python-toolchain` (override with `-RecipeDir`, on a local drive outside the kit; pass `-MirrorName`, `-MirrorDefault`, or `-NoRegisterHint` as needed) and prints separate PowerShell registration commands:

```powershell
Set-Location -LiteralPath 'C:\Kits\python-toolchain'
hull-core --hull-toolchain add 'C:\Users\me\AppData\Local\python-toolchain\python3.13-3.13.18+20261210.json'

# Optional (only if you want PyPI downloads in mirror or provider mode):
Set-Location -LiteralPath 'C:\Kits\python-toolchain'
hull-core --hull-mirror add 'C:\Users\me\AppData\Local\python-toolchain\pypi-mirror-1.json'
hull-core --hull-mirror verify 'pypi'
```

On Windows the build sets the read-only attribute on each toolchain recipe it publishes, because the sandbox sees DrvFS files without it as group- and world-writable and refuses them; run the printed `--hull-toolchain add` command as is, without changing attributes or permissions. A rebuild replaces a read-only recipe and leaves the new one read-only; if the build fails, an existing recipe keeps its attribute.

Run the commands as printed with any sandbox wrapper (`hull-core`, `hull-amber`, `hull-jade`, etc.), never from your home folder (`C:\Users\me`).

If you recreate the Podman Machine, its toolchain and mirror libraries are removed: rerun `--hull-install` / `--hull-setup`, then register `python3.13` and (optionally) `pypi` again.

### macOS (Apple Silicon Podman Machine)

Both `x86_64` and `aarch64` are supported natively. On Apple Silicon Macs (`arm64`), `./build.sh` normalizes `arm64` to `aarch64` and installs `recipes/python3.13.aarch64.json` alongside `mirrors/pypi.json` without needing Podman on macOS.

Prerequisites:
- a running rootless `libkrun` Podman Machine configured with a sandbox wrapper (`--hull-setup`; `hull-ref-1+` for the managed `~/.local/bin/<wrapper>` command on macOS, `hull-ref-1+` for SELinux `Enforcing` toolchain library support);
- keep this checkout and `--recipe-dir` under your shared Mac home directory (`~/kits/python-toolchain`, `~/.config/python-toolchain`) outside every sandbox workspace (and outside its parent if worktree scope is enabled);
- for `--hull-mirror add`, every ancestor directory of `--recipe-dir` must belong to your user or `root` and must not be writable by group or others (`chmod 700 ~/.config` if needed);
- HTTPS access to GitHub Releases (`github.com`) from the Podman Machine during registration (behind a TLS-intercepting proxy, enable host CA trust in `--hull-setup`).

From your Mac terminal:

```bash
git clone https://github.com/yarilc/python-toolchain.git ~/kits/python-toolchain
cd ~/kits/python-toolchain
./build.sh
```

Then run the printed `cd ... && hull-core --hull-toolchain add ...` (and optional `--hull-mirror add` / `verify`) commands directly from the Mac terminal (never from `~`). The macOS launcher enters the Podman Machine at the shared `/Users/<user>/...` path, downloads and SHA-256-verifies the `aarch64` archive into the guest's toolchain library, and verifies `python3.13 --version` offline.

If you recreate the Podman Machine, its toolchain and mirror libraries are removed: rerun `--hull-setup`, then register `python3.13` and (optionally) `pypi` again.

## Using Python 3.13 inside a sandbox session

Once registered, `python3.13` appears in `/toolchains/toolchains.md` as **non-default** (`"default": false`). The runtime image's own `/usr/bin/python3` remains first on `PATH` so system tooling is never shadowed.

Activate Python 3.13 on demand via `/toolchains/python3.13/env.sh`, and create project virtual environments inside the writable workspace (`/toolchains/python3.13` is read-only):

```bash
. /toolchains/python3.13/env.sh
python3.13 --version
python3.13 -m venv .venv
. .venv/bin/activate
```

Environment variable configured by `env.sh`:
- `PIP_CACHE_DIR=/tmp/pip-cache`

**Dependency downloads in `mirror` or `provider` mode:**
- Because `python3.13` has `"default": false`, registering `pypi-mirror-1.json` with its default `"default": false` does **not** automatically enable the PyPI mirror in new sessions. Activate it in one of two ways:
  1. Per workspace: add `.hull-mirrors.json` to the project root:
     ```json
     {"profiles": ["pypi"]}
     ```
  2. Globally across `mirror`/`provider` sessions: reinstall the mirror profile with `./build.sh --mirror-default` (or `.\build.ps1 -MirrorDefault`) and re-register it with `--hull-mirror add`.
- When active, the sandbox launcher sets `PIP_INDEX_URL=http://127.0.0.1:18081/mirror/<name>/pypi/simple/` and clears `PIP_EXTRA_INDEX_URL=""`. The local mirror rewrites Simple API links for `https://files.pythonhosted.org/packages/` while preserving package SHA-256 hashes and metadata.
- For private or LAN PyPI indices (Artifactory, Nexus, devpi), adapt [mirrors/pypi.json](mirrors/pypi.json) with your index root HTTPS `base_url`, any separate wheel/sdist `artifact_bases`, and optional LAN `addresses`.

## Verification and smoke tests

### Session smoke tests

Run inside a sandbox session started from this checkout (or any writable project directory):

```bash
# Offline session (fresh shell, without sourcing env.sh beforehand):
# verifies unshadowed runtime python3, python3.13 3.13.18, PIP_CACHE_DIR,
# ssl/sqlite3/venv imports, and offline workspace venv execution
bash tests/smoke-python.sh

# Mirror or provider session (with pypi mirror profile active via
# --mirror-default or .hull-mirrors.json):
bash tests/smoke-pypi-mirror.sh
# Or with another PyPI package specification:
bash tests/smoke-pypi-mirror.sh six==1.17.0
```

### Host unit tests

On native Linux or standalone WSL2:

```bash
python3 -m unittest discover -s tests -v
```

If `/tmp` is world-writable and `$HOME/.cache` is unavailable or group-writable, set `PYTHON_TOOLCHAIN_TEST_TMPDIR` to a private `0700` directory before running `unittest`.

On Windows PowerShell 5.1 or PowerShell 7:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests\build_ps1_tests.ps1
# Or with PowerShell 7:
pwsh -NoProfile -File tests/build_ps1_tests.ps1
```

## Upgrading and rolling back

- **Upgrading:** update this repository (`git pull`), rerun `./build.sh` or `.\build.ps1`, and run the printed `--hull-toolchain add` command and optionally `--hull-mirror add`.
- **Rolling back:** register the previous `python3.13-<old-version>.json` file again with `--hull-toolchain add`.

## Releases

Each kit version is published as a GitHub Release of
[`yarilc/python-toolchain`](https://github.com/yarilc/python-toolchain/releases) with a source
archive in two formats (`python-toolchain-vX.Y.Z.tar.gz` and `.zip`), `SHA256SUMS` and
a build provenance attestation for each file. Download the archive and
`SHA256SUMS`, then verify them before use:

```bash
sha256sum -c --ignore-missing SHA256SUMS
gh attestation verify python-toolchain-vX.Y.Z.tar.gz --repo yarilc/python-toolchain
```

The archive holds the files an operator needs to build and register the
toolchain; tests, planning files and CI configuration stay in the repository.

Before a version is tagged, an operator runs the offline smoke tests
(`tests/smoke-python.sh`) in Hull sessions on x86_64 and on aarch64 and records both runs in
`release-smoke.json`, committing only that file on the tested commit. The
release workflow publishes nothing unless that record confirms the tagged
version on both architectures with no other change since the tested commit.
Mirror smoke tests are manual checks outside this gate. The shared release
files come from hull-core; see its `docs/propagation.md`, section "Toolchain
kits".
