# supply-chain-lockdown

Proves: a planted unpinned dependency or install script fails the gate. Verify in 60s: python3 evaluate.py

Where this fits: NIST SP 800-53 Rev. 5 families Configuration Management; Supply Chain Risk Management (family names only, no control text claimed). Sources in SOURCES.md.

An AI coding agent can add a dependency or edit a CI file and a hostile release reaches the build before any human reads the diff. The team that owns the build pays for it, through a compromised pipeline, a rotated set of credentials and a rebuilt release.

## Ticket

| Field | Value |
|---|---|
| Ticket | supply-chain-lockdown 2026-10-25 |
| Status | LIVE |
| Severity of a false pass | An unpinned dependency, an install script, a missing integrity hash, an unpinned CI action or an index override is merged because the gate printed all-N/N, and a hostile release reaches the build. |
| Scope (in) | Static text and JSON rules over five manifest kinds: package.json, npm lockfile, npmrc, CI workflow text and shell commands (classes range, integrity, install-script, ignore-scripts, ci-pin, index-override). |
| Out of scope | Registry resolution, hash verification against a published artifact, mirrors set in a config file, and any manifest shape not listed in Scope (see Limitations). |
| Owner | Michael Puodziukas, michael@puodziukas.dev |
| Opened | 2026-10-02 |
| Last verified | 2026-10-25, `\| control \| - \| 5/5 \|` |
| Oracle | `python3 evaluate.py`, last line `\| control \| - \| 5/5 \|`; `python3 mutants.py`, last line `mutants killed 13/13` |
| Dependencies | Runtime: Python 3 standard library only. Test: pytest. |
| Supported platforms | macOS (both oracles measured here, rc=0); Linux through the ubuntu-latest runner in .github/workflows/ci.yml (not measured here). |

## Quick start

```bash
python3 evaluate.py
python3 mutants.py
```

## Run it (60s)

```bash
python3 -m pip install pytest
python3 evaluate.py
python3 -m pytest -q
```

`python3 evaluate.py` printed:

```text
| class | planted caught | control passed |
|---|---|---|
| range | 5/5 | - |
| integrity | 2/2 | - |
| install-script | 3/3 | - |
| ignore-scripts | 3/3 | - |
| ci-pin | 4/4 | - |
| index-override | 5/5 | - |
| control | - | 5/5 |
```

`python3 -m pytest -q` prints a passed count with no failures.

## Normal procedure

1. From the repo root run `python3 evaluate.py`. It prints one table and exits with code zero when every planted count and the control count are N/N, code one otherwise.
2. Read the rows. Each class row counts the planted cases in `cases.jsonl` that the scanner flagged with exactly that class. The control row counts the clean manifests that stayed clean. A dash in a column means that column does not apply to the row.
3. PASS means every count reads N/N, exactly as quoted here:

```text
| class | planted caught | control passed |
|---|---|---|
| range | 5/5 | - |
| integrity | 2/2 | - |
| install-script | 3/3 | - |
| ignore-scripts | 3/3 | - |
| ci-pin | 4/4 | - |
| index-override | 5/5 | - |
| control | - | 5/5 |
```

4. Run `python3 mutants.py` to prove the tests can fail. It copies the repo to a temporary directory, loosens one rule at a time in `checks.py` and requires the tests to go red. PASS ends with `mutants killed 13/13`.

## Abnormal procedure

| Symptom | Cause | Action | Oracle |
|---|---|---|---|
| `evaluate.py` exits with code one and a planted column is short | A rule in `checks.py` no longer flags a case with exactly its class, or a case in `cases.jsonl` changed class | Find the short class, then run `python3 -c "import checks; print(checks.scan('package.json', '{}'))"` style probes on the case text from `cases.jsonl` and compare with the case label | `python3 evaluate.py` |
| The control column is short | A clean manifest is now flagged, so a rule became too broad | Read which control case (pin-ok, lock-ok, npmrc-ok, ci-ok, shell-ok) is flagged and narrow the rule in `checks.py` | `python3 evaluate.py` |
| `mutants.py` prints a LIVE line | A loosened rule that the tests do not detect, which is a gap in `tests/test_proof.py` | Add or tighten a test until that line prints RED | `python3 mutants.py` |
| `mutants.py` prints `control FAIL` or `pattern matched` | The unmodified tests fail in the copy (for example pytest is missing), or the source line a mutant targets has moved | Run `python3 -m pip install pytest`, or update the pattern in `mutants.py` | `python3 mutants.py` |
| The table in the test and the printed table differ | `evaluate.py` output drifted from what `tests/test_proof.py` expects | Re-run `python3 evaluate.py`, then update the expectation only if the change is intended | `python3 -m pytest -q` |

## Emergency procedure

The gate printed PASS but a hostile or unpinned change reached a build.

1. Freeze: stop merging dependency and CI changes on the strength of this gate, and record the repo commit and the manifest that slipped through.
2. Replay: pass the offending manifest text to `checks.scan` with its kind. If it returns an empty list, add it to `cases.jsonl` as a planted case labeled with the one class it should trigger, fix or add the rule in `checks.py`, and add a mutant to `mutants.py`. Then run `python3 evaluate.py` and `python3 mutants.py` and expect every count N/N.
3. Tell: the owner (michael@puodziukas.dev) and every team that builds through this gate. Name the missing rule and the Limitations item that covers it.

## What each planted RED case proves

Every planted case in cases.jsonl must be flagged with exactly its own class. The five controls (pin-ok, lock-ok, npmrc-ok, ci-ok, shell-ok) must stay GREEN.

- range: range-caret, range-tilde, range-star, range-latest, range-gte. A dependency that is a caret, tilde, wildcard, tag or open comparison is RED; only an exact version passes.
- integrity: nohash-missing, nohash-empty. A lockfile entry with no integrity hash, or an empty one, is RED.
- install-script: script-pre, script-install, script-post. A manifest that defines preinstall, install or postinstall is RED.
- ignore-scripts: npmrc-missing, npmrc-false, npmrc-empty. A package config that does not set ignore-scripts=true is RED, including an empty file.
- ci-pin: ci-tag, ci-branch, ci-short-sha, ci-unpinned. A workflow step that is not pinned to a full 40-hex commit is RED.
- index-override: idx-url, idx-extra, idx-short, idx-npm, idx-ci. A command that redirects the package index with a flag is RED, in a shell command or inside a workflow.

Malformed JSON, an empty lockfile and an unknown manifest kind are RED, never skipped.

The tests also loosen the rules one at a time (range pattern, install-script list, sha length, integrity check, index flag list, ignore-scripts check) and require the table above to change each time. A rule that can be weakened without the table noticing would fail the suite.

## Honesty

This is a small deterministic gate, not a product. The manifests in cases.jsonl are synthetic, written for this repo, and each planted case is labeled with the one class it should trigger. Nothing here came from a real project. I did not test it against real repositories, real registries or real agent output, and I did not measure how often it flags a legitimate manifest outside the five controls.

## Limitations

- Checks are static text and JSON rules. They do not resolve a lockfile against a registry or verify that a hash matches the published artifact.
- Only the npm lockfile v3 shape, .npmrc, GitHub Actions workflow text and shell commands are modeled.
- The index-override rule is a flag match, so a mirror set in a config file rather than a flag is not seen.
- A range is any non-exact version string, including a legitimate git or file spec.
- The pytest suite was not run for this restructuring; only the two oracles below were run.

## CI

The workflow in .github/workflows/ci.yml runs `python evaluate.py` and `python -m pytest -q` on push and pull request, with each action pinned to a commit.

## Architecture

| Path | Role | Lines |
|---|---|---|
| `checks.py` | The six scanners and the `scan` dispatcher | 80 |
| `evaluate.py` | The oracle: scans every case and prints the table | 26 |
| `mutants.py` | Mutation check: loosens copies of `checks.py` and requires red tests | 65 |
| `cases.jsonl` | Planted bad cases and controls, one JSON object per line | 27 |
| `pytest.ini` | Test configuration | 2 |
| `tests/test_proof.py` | Proof tests: table matches output, per-rule loosening | 62 |

Data flow:

1. `evaluate.py` reads every case from `cases.jsonl`.
2. Each case goes through `checks.scan` with its manifest kind.
3. A planted case counts as caught only when the findings carry exactly its class; a control counts as passed only when the findings are empty.
4. It prints the table and exits with code zero only when every count is N/N.
5. `mutants.py` loosens copies of `checks.py` and requires `tests/` to go red.

## Test and mutation evidence

Measured on 2026-10-25 on macOS by running both oracles from the repo root. Each exited with code zero (rc=0). Last line of `python3 evaluate.py`:

```text
| control | - | 5/5 |
```

Last line of `python3 mutants.py`:

```text
mutants killed 13/13
```

## Change log

| Date | Change | Oracle after |
|---|---|---|
| 2026-10-25 | Additive restructuring to the README standard: sections added, no old line altered | `python3 evaluate.py` last line `\| control \| - \| 5/5 \|`; `python3 mutants.py` last line `mutants killed 13/13` |
| 2026-10-02 | First commits: scanners, planted cases, tests (date from the repo git log) | none: no oracle output was recorded for those commits |

## License

MIT, see LICENSE.
