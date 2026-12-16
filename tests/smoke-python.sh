#!/usr/bin/env bash
# Offline smoke test for the Python 3.13 sandbox toolchain inside a sandbox
# session.
#
# Run inside an offline sandbox session from a writable workspace directory, in a
# Hull release whose sessions provide /hull-cache and /hull-scratch (without
# sourcing /toolchains/python3.13/env.sh beforehand):
#   bash tests/smoke-python.sh
set -Eeuo pipefail

fail() {
    printf 'python-toolchain smoke test: %s\n' "$*" >&2
    exit 1
}

work=''
cleanup() {
    local status=$?
    if [[ -n "$work" && -e "$work" ]]; then
        chmod -R u+w -- "$work" 2>/dev/null || true
        rm -rf -- "$work"
    fi
    if (( status == 0 )); then
        printf 'Python offline smoke test passed (python3.13 %s).\n' \
            "${expected_version:-unknown}"
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

project_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
# The recipe keeps the pip cache in /hull-cache, which Hull sessions provide, with
# /hull-scratch, from the release that added them.
if [[ "${HULL_CACHE_DIR:-}" != /hull-cache || "${HULL_SCRATCH_DIR:-}" != /hull-scratch ]]; then
    fail 'requires a Hull release whose sessions set HULL_CACHE_DIR=/hull-cache and HULL_SCRATCH_DIR=/hull-scratch; see the README prerequisites'
fi

toolchains_root=${HULL_TOOLCHAINS_MOUNT:-/toolchains}
python_env=$toolchains_root/python3.13/env.sh

# Confirm the runtime image's python3 is not shadowed before sourcing env.sh.
if runtime_python=$(command -v python3 2>/dev/null); then
    case "$runtime_python" in
        "$toolchains_root/python3.13/"*)
            fail "Runtime python3 is shadowed by python3.13 ($runtime_python); python3.13 must remain non-default (run tests/smoke-python.sh in a fresh shell without sourcing env.sh first)."
            ;;
    esac
fi

if [[ ! -r "$python_env" ]]; then
    fail "python3.13 toolchain is unavailable ($python_env not found). Register python3.13-<version>.json with --hull-toolchain add on the host (see README.md)."
fi

arch_raw=$(uname -m)
case "$arch_raw" in
    x86_64|amd64) arch='x86_64' ;;
    aarch64|arm64) arch='aarch64' ;;
    *) arch='x86_64' ;;
esac

recipe=$project_root/recipes/python3.13.$arch.json
[[ -f "$recipe" ]] || recipe=$project_root/recipes/python3.13.x86_64.json
[[ -f "$recipe" ]] || fail "Could not find kit recipe file under $project_root/recipes."

expected_version=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["version"])' "$recipe") \
    || fail "Could not read expected Python version from $recipe."
expected_cpython=${expected_version%%+*}

# shellcheck source=/dev/null
. "$python_env"

py_bin=$(command -v python3.13 2>/dev/null || true)
[[ -n "$py_bin" ]] || fail "python3.13 is not on PATH after sourcing $python_env."
[[ "$py_bin" == "$toolchains_root/python3.13/bin/python3.13" ]] \
    || fail "Expected python3.13 at $toolchains_root/python3.13/bin/python3.13, got: $py_bin"

[[ "${PIP_CACHE_DIR:-}" == '/hull-cache/pip' ]] \
    || fail "Expected PIP_CACHE_DIR=/hull-cache/pip, got: ${PIP_CACHE_DIR:-<unset>}"

py_out=$(python3.13 --version 2>&1) || fail "python3.13 --version failed."
case "$py_out" in
    *"Python $expected_cpython"*) ;;
    *) fail "Expected Python $expected_cpython from $recipe, got: $py_out" ;;
esac

stdlib_out=$(python3.13 -c 'import ssl, sqlite3, venv; print("stdlib-ok")') \
    || fail "python3.13 failed importing ssl, sqlite3, or venv."
[[ "$stdlib_out" == 'stdlib-ok' ]] || fail "Unexpected stdlib check output: $stdlib_out"

work=$(mktemp -d "$PWD/.python-smoke.XXXXXX") || fail "Could not create a temporary directory in $PWD."
python3.13 -m venv "$work/.venv" || fail "python3.13 -m venv failed offline."
[[ -x "$work/.venv/bin/python" ]] || fail "Virtual environment interpreter missing at $work/.venv/bin/python."

venv_out=$("$work/.venv/bin/python" -c 'import sys; assert sys.prefix != sys.base_prefix; print("venv-ok")') \
    || fail "Virtual environment python execution failed offline."
[[ "$venv_out" == 'venv-ok' ]] || fail "Unexpected venv output: $venv_out"

"$work/.venv/bin/python" -m pip --version >/dev/null 2>&1 \
    || fail "Bundled pip inside the offline virtual environment failed."
