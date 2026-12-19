# Proposal

## Why

The newer python-build-standalone build fixes `sys.exec_prefix` on Linux when the interpreter is reached through a symlink or libpython is embedded. The CPython patch version stays at 3.13.18.

## What Changes

- Move the Python kit standalone CPython build from 3.13.18+20261210 to 3.13.18+20261215, subject to the update admission policy.
- Update version, URL and SHA-256 in both `recipes/python3.13.*.json` files and the current recipe spec and docs.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `python-toolchain` — Adopt the 20261215 CPython 3.13.18 archives, checksums and installed recipe names.

## Impact

- Affected repository — `python-toolchain`. The recipes install per architecture through the existing schema 2 checks. The version suffix controls installed recipe identity, while `python3.13 --version` reports the CPython patch version.
- Repeat the release-candidate archive smoke on both supported architectures.
