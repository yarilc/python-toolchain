# Design

## Context

The recipes install per architecture through the existing schema 2 checks. The version suffix controls installed recipe identity, while `python3.13 --version` reports the CPython patch version. See `proposal.md` for the affected input.

## Goals / Non-Goals

**Goals**

- Select and verify an admitted release of the Python kit standalone CPython build.
- Preserve the existing acceptance contracts that the updated input serves.

**Non-Goals**

- Unrelated pin changes or publication outside the existing release procedure.

## Decisions

1. **Admission and evidence.** Use the family update admission policy in `hull-core/docs/propagation.md` before editing the pin. The December 19 availability check is a baseline for review. Record the check time, source publication times, any exclusions, package and advisory findings, and the decision in the owning repository's `docs/validation.md`. Verify the vendor's exact Linux GNU install-only archives and advertised SHA-256 for both architectures. Review both published builds since 20261210.
2. **Update scope.** Use the same install-only variant and strip behavior on both architectures. Leave optional mirror linkage, cache environment and default behavior consistent with installed recipes.
3. **Integration and rollout.** Keep the kit version and release-smoke files within the existing release procedure. Verify the changed inputs with the kit's Bash/PowerShell entry points as applicable.

## Risks / Trade-offs

- A wrong archive flavor or copied digest could pass a version-only smoke → validate both architecture sources and add a credential-free check of the symlink prefix case using the extracted kit.

## Migration Plan

1. Verify the source and artifact identity before selecting the candidate.
2. Stage the scoped changes and run the applicable session checks before treating the candidate as usable.
3. If validation finds a regression, retain the previous pin and record the failure. If a candidate image or kit was already installed for a smoke run, revert to the last verified installation through its existing rollback or registration procedure.

## Upstream Sources

- [python-build-standalone 20261215](https://github.com/astral-sh/python-build-standalone/releases/tag/20261215)
