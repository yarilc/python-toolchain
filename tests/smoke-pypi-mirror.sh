#!/usr/bin/env bash
# Mirror-mode smoke test for PyPI dependency installation inside a sandbox
# session configured with mirror or provider networking.
#
# Usage (inside a sandbox session):
#   bash tests/smoke-pypi-mirror.sh [package-spec]
#
# Default package:
#   packaging
set -Eeuo pipefail

fail() {
    printf 'python-toolchain mirror smoke test: %s\n' "$*" >&2
    exit 1
}

pkg_spec=${1:-packaging}
if [[ -z "$pkg_spec" || "$pkg_spec" == -* || "$pkg_spec" =~ [[:space:]] ]]; then
    fail "Invalid package specification: $pkg_spec"
fi

work=''
cleanup() {
    local status=$?
    if [[ -n "$work" && -e "$work" ]]; then
        chmod -R u+w -- "$work" 2>/dev/null || true
        rm -rf -- "$work"
    fi
    if (( status == 0 )); then
        printf 'PyPI mirror smoke test passed (%s).\n' "$pkg_spec"
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# The recipe keeps the pip cache in /hull-cache, which Hull sessions provide, with
# /hull-scratch, from the release that added them.
if [[ "${HULL_CACHE_DIR:-}" != /hull-cache || "${HULL_SCRATCH_DIR:-}" != /hull-scratch ]]; then
    fail 'requires a Hull release whose sessions set HULL_CACHE_DIR=/hull-cache and HULL_SCRATCH_DIR=/hull-scratch; see the README prerequisites'
fi

toolchains_root=${HULL_TOOLCHAINS_MOUNT:-/toolchains}
python_env=$toolchains_root/python3.13/env.sh

if [[ ! -r "$python_env" ]]; then
    fail "python3.13 toolchain is unavailable ($python_env not found). Register python3.13-<version>.json on the host (see README.md)."
fi

# shellcheck source=/dev/null
. "$python_env"

command -v python3.13 >/dev/null 2>&1 || fail "python3.13 is not on PATH after sourcing $python_env."

case "${PIP_INDEX_URL:-}" in
    http://127.0.0.1:18081/mirror/*/simple/) ;;
    *)
        fail "PIP_INDEX_URL does not target the local sandbox PyPI mirror (got: ${PIP_INDEX_URL:-<unset>}). Start a mirror or provider session with an active PyPI mirror profile via --mirror-default or .hull-mirrors.json (see README.md)."
        ;;
esac

if [[ -n "${PIP_EXTRA_INDEX_URL:-}" ]]; then
    fail "PIP_EXTRA_INDEX_URL must be empty in mirror mode (got: $PIP_EXTRA_INDEX_URL)."
fi

# pip runs with --no-cache-dir below, so that packages already in the persistent
# /hull-cache cache cannot satisfy the install without the mirror.
work=$(mktemp -d "$PWD/.pypi-mirror-smoke.XXXXXX") || fail "Could not create a temporary directory in $PWD."
python3.13 -m venv "$work/.venv" || fail "python3.13 -m venv failed."

if ! "$work/.venv/bin/python" -m pip install --no-cache-dir --disable-pip-version-check -- "$pkg_spec"; then
    fail "pip install failed for $pkg_spec through $PIP_INDEX_URL."
fi

"$work/.venv/bin/python" - "$pkg_spec" <<'PY' || fail "Installed distribution metadata check failed for $pkg_spec."
import importlib.metadata as metadata
import re
import sys

spec = sys.argv[1]
dist_name = re.split(r'[<>=!~;\[\s@]', spec, maxsplit=1)[0]
if not dist_name:
    raise SystemExit(f'cannot determine distribution name from {spec!r}')
dist = metadata.distribution(dist_name)
print(f'installed {dist.metadata["Name"]} {dist.version}')
PY
