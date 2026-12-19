# Tasks

## 1. Upstream admission

- [ ] 1.1 Recheck the Python kit standalone CPython build under the family admission policy and record the result in `docs/validation.md`. Verify the vendor's exact Linux GNU install-only archives and advertised SHA-256 for both architectures. Review both published builds since 20261210. Verify that the entry contains the sources, timestamps, version or digest, and the decision. When the input is held, defer the pin change until a candidate is admitted.

## 2. Pin update and session verification

- [ ] 2.1 Update version, URL and SHA-256 in both `recipes/python3.13.*.json` files and the current recipe spec and docs. Inspect the input diff and confirm that each changed source, version and digest matches the evidence from task 1.1. Compare the resulting code and records with the delta spec scenarios.
- [ ] 2.2 Run kit host build and recipe checks, `tests/smoke-python.sh`, and the selected PyPI mirror smoke. Verify the full recipe build suffix, interpreter version and resolved prefix behavior wherever runnable. Verify the kit's current docs and changelog reflect the selected input. Apply the existing kit release and smoke procedure at release time. Verify `git diff --check` and that the dated validation entry records the decision, previous and selected pin, supported checks, and reasons for any unavailable checks.

## Follow-up after closure

- Repeat the release-candidate archive smoke on both supported architectures.
