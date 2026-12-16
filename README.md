# supply-chain-lockdown

Shows: each of 46 planted cases (unpinned dependency, install script, unhashed pip requirement, redirected index, unpinned CI action) fails the gate. 12 clean look-alikes pass. Run on my own 234 real manifests, it flagged 9, each a real gap. Run it in under 5s: python3 evaluate.py

<!-- if-then:begin sha=bf816f76 -->
Fails dependency and CI files with unpinned versions, install scripts or bad indexes.

| if | then | expect |
|---|---|---|
| you want to see every planted bad case fail the gate and the clean look-alikes pass; the evaluator exits 0 | run `python3 evaluate.py` | exit 0, last lines below |

```text
| pip-no-hash | 4/4 | - |
| pip-index-override | 5/5 | - |
| pip-url-install | 5/5 | - |
| pip-cmd-no-require-hashes | 5/5 | - |
| control | - | 12/12 |
```

| caught | limit |
|---|---|
| 46 planted cases caught across 11 classes, each N/N; control 12/12 clean look-alikes pass | Static text rules; a made-up sha256 digest of the right shape passes. |

Exit 0 means these checks passed on this repo's own cases. It does not grade any other result.
<!-- if-then:end -->

Where this fits: NIST SP 800-53 Rev. 5 families Configuration Management; Supply Chain Risk Management (family names only, no control text claimed). Sources in SOURCES.md.

An AI coding agent can add a dependency or edit a CI file. A hostile release then reaches the build before any human reads the diff. The team that owns the build pays for it, through a compromised pipeline, a rotated set of credentials and a rebuilt release.

## Ticket

| Field | Value |
|---|---|
| Ticket | supply-chain-lockdown 2026-10-25 |
| Status | LIVE |
| Severity of a false pass | An unpinned dependency, an install script, a missing integrity hash, an unpinned CI action, an index override, an unpinned or unhashed pip requirement, a pip install from a URL or a `pip install -r` run without `--require-hashes` is merged because the gate printed all-N/N, and a hostile release reaches the build. |
| Scope (in) | Static text and JSON rules over seven manifest kinds: package.json, npm lockfile, npmrc, CI workflow text and shell commands (classes range, integrity, install-script, ignore-scripts, ci-pin, index-override, remote-exec), plus pip requirements files and shell or CI pip commands (classes pip-unpinned, pip-no-hash, pip-index-override, pip-url-install, pip-cmd-no-require-hashes; requirements in SPEC.md). |
| Out of scope | Registry resolution (no lookup against PyPI or npm), hash verification against a published artifact (a hash is judged by its text shape only), mirrors set in a config file, pip.conf and PIP_* environment variables, `-r` includes, and any manifest shape not listed in Scope (see Limitations). |
| Owner | Michael Puodziukas, michael@puodziukas.dev |
| Opened | 2026-10-02 |
| Last verified | 2026-12-13, `\| control \| - \| 12/12 \|`, `146 passed`, `mutants killed 67/67`. Any commit to checks.py, cases.jsonl or tests/ voids this stamp until all three oracles are re-run. |
| Oracle | `python3 evaluate.py`, last line `\| control \| - \| 12/12 \|`; `python3 -m pytest -q`, `146 passed`; `python3 mutants.py`, last line `mutants killed 67/67` |
| Dependencies | Runtime: Python 3 standard library only. Test: pytest. |
| Supported platforms | macOS (both oracles measured here, rc=0); Linux through the ubuntu-latest runner in .github/workflows/ci.yml (not measured here). |

## Selftest

`make selftest` runs the planted-bug check: each planted bug must make the tests fail.

## Quick start

```bash
python3 evaluate.py
python3 mutants.py
```

## Run it (60s)

```bash
python3 -m pip install --require-hashes -r requirements-dev.txt
python3 evaluate.py
python3 -m pytest -q
```

The install line follows this repo's own pip rules: every test dependency is pinned with `==` and a sha256 hash. Measured on 2026-12-13: `evaluate.py` under 1s, the test suite 0.8s.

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
| pip-unpinned | 5/5 | - |
| pip-no-hash | 4/4 | - |
| pip-index-override | 5/5 | - |
| pip-url-install | 5/5 | - |
| pip-cmd-no-require-hashes | 5/5 | - |
| control | - | 12/12 |
```

`python3 -m pytest -q` prints `146 passed`. That includes a seeded fuzz test (`random.Random(1337)`, 300 pip commands padded with random global options, each must be caught, and each with `--require-hashes` must pass). It also includes a chaos test. Junk, empty, NUL, surrogate and 100000-character input for all 7 manifest kinds must return a list of findings, never raise. Same seed, same inputs, so a failure replays exactly.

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
| pip-unpinned | 5/5 | - |
| pip-no-hash | 4/4 | - |
| pip-index-override | 5/5 | - |
| pip-url-install | 5/5 | - |
| pip-cmd-no-require-hashes | 5/5 | - |
| control | - | 12/12 |
```

4. Run `python3 mutants.py` to prove the tests can fail. It copies the repo to a temporary directory. It loosens one rule at a time in `checks.py` (28 npm and CI rules, 39 pip rules). It requires the tests to go red. PASS ends with `mutants killed 67/67`.

## Abnormal procedure

| Symptom | Cause | Action | Oracle |
|---|---|---|---|
| `evaluate.py` exits with code one and a planted column is short | A rule in `checks.py` no longer flags a case with exactly its class, or a case in `cases.jsonl` changed class | Find the short class, then run `python3 -c "import checks; print(checks.scan('package.json', '{}'))"` style probes on the case text from `cases.jsonl` and compare with the case label | `python3 evaluate.py` |
| The control column is short | A clean manifest is now flagged, so a rule became too broad | Read which control case (pin-ok, lock-ok, npmrc-ok, ci-ok, shell-ok, or one of the seven pipok-* cases) is flagged and narrow the rule in `checks.py` | `python3 evaluate.py` |
| `mutants.py` prints a LIVE line | A loosened rule that the tests do not detect, which is a gap in `tests/test_proof.py` | Add or tighten a test until that line prints RED | `python3 mutants.py` |
| `mutants.py` prints `control FAIL` or `pattern matched` | The unmodified tests fail in the copy (for example pytest is missing), or the source line a mutant targets has moved | Run `python3 -m pip install --require-hashes -r requirements-dev.txt`. If the message is `pattern matched`, a source line a mutant edits has moved: update that mutant's search text in `mutants.py` so it matches `checks.py` exactly once | `python3 mutants.py` |
| The table in the test and the printed table differ | `evaluate.py` output drifted from what `tests/test_proof.py` expects | Re-run `python3 evaluate.py`, then update the expectation only if the change is intended | `python3 -m pytest -q` |

## Emergency procedure

The gate printed PASS but a hostile or unpinned change reached a build.

1. Freeze: stop merging dependency and CI changes on the strength of this gate, and record the repo commit and the manifest that slipped through.
2. Replay: pass the offending manifest text to `checks.scan` with its kind. If it returns an empty list, add it to `cases.jsonl` as a planted case labeled with the one class it should trigger. Fix or add the rule in `checks.py`. Add a mutant to `mutants.py`. Then run `python3 evaluate.py` and `python3 mutants.py` and expect every count N/N.
3. Tell: the owner (michael@puodziukas.dev) and every team that builds through this gate. Name the missing rule and the Limitations item that covers it.

## What each planted RED case shows

Every planted case in cases.jsonl must be flagged with exactly its own class. The twelve controls (pin-ok, lock-ok, npmrc-ok, ci-ok, shell-ok and the seven pipok-* cases) must stay GREEN.

- range: range-caret, range-tilde, range-star, range-latest, range-gte. A dependency that is a caret, tilde, wildcard, tag or open comparison is RED; only an exact version passes.
- integrity: nohash-missing, nohash-empty. A lockfile entry with no integrity hash, or an empty one, is RED. A bundled entry (`inBundle: true`) ships inside its parent's tarball. So it is GREEN only when the nearest ancestor that is not bundled carries a sha hash. A top-level entry marked bundled, or one under an unhashed parent, stays RED.
- install-script: script-pre, script-install, script-post. A manifest that defines preinstall, install or postinstall is RED.
- ignore-scripts: npmrc-missing, npmrc-false, npmrc-empty. A package config that does not set ignore-scripts=true is RED, including an empty file.
- ci-pin: ci-tag, ci-branch, ci-short-sha, ci-unpinned. A workflow step that is not pinned to a full 40-hex commit is RED.
- index-override: idx-url, idx-extra, idx-short, idx-npm, idx-ci. A command that redirects the package index with a flag is RED, in a shell command or inside a workflow.

- pip-unpinned: pipu-bare, pipu-gte, pipu-compat, pipu-star, pipu-hashed-range. A requirements line with a bare name, `>=`, `~=` or `==2.*` is RED, even when it carries a hash.
- pip-no-hash: pipn-missing, pipn-flag, pipn-md5, pipn-short. In a file that uses hashes (or says `--require-hashes`) a pinned line with no 64-hex `--hash=sha256:` is RED. An md5 or short digest does not count. The same file without any hash is not flagged, because it is not meant for hash mode.
- pip-index-override: pipi-url, pipi-extra, pipi-short, pipi-cmd, pipi-cmd-ci. `--index-url`, `--extra-index-url` or `-i` pointing anywhere but the default index is RED, in a requirements file or in a pip command.
- pip-url-install: pipl-git, pipl-direct, pipl-local, pipl-editable, pipl-cmd. A git or direct URL or a local archive with no hash is RED.
- pip-cmd-no-require-hashes: pipc-plain, pipc-long, pipc-python, pipc-ci, pipc-chain. A `pip install -r` command without `--require-hashes` is RED, each chained command judged on its own.

The pip controls are look-alikes that must stay GREEN: a comment line and a trailing comment, a `-r other.txt` and a `-c` include. Others are `--index-url https://pypi.org/simple`, an environment marker and a hash on a backslash continuation line. The rest are a URL requirement that carries a hash, and a comment or echo that only mentions `pip install -r`.

Malformed JSON, an empty lockfile, an empty requirements file (or one holding only comments and whitespace) and an unknown manifest kind are RED, never skipped.
Tests cover hostile pip input. They include CRLF and CR line ends, a byte order mark, a 200000 character line (scanned in under 5 seconds) and duplicate entries.

The tests also loosen the rules one at a time and require the table above to change each time. The rules are range pattern, install-script list, sha length, integrity check, index flag list and ignore-scripts check. A rule that can be weakened without the table noticing would fail the suite.

## Honesty

This is a small deterministic gate, not a product. The manifests in cases.jsonl are synthetic, written for this repo, and each planted case is labeled with the one class it should trigger. The planted cases came from no real project. On 2026-12-13 I ran the gate over every manifest in my own repositories and site (234 files: package.json, lockfiles, .npmrc, CI workflows, requirements files). It flagged 9. I reviewed all 9 and each was a real gap (unpinned CI actions, unpinned pip packages, an unpinned `npx` call, an install hook). I did not hand-audit the 225 that passed, and did not test real registries or real agent output. These repositories are mine, so they are not an independent sample.

## Limitations

- Checks are static text and JSON rules. They do not resolve a lockfile against a registry or verify that a hash matches the published artifact.
- Only the npm lockfile v3 shape, .npmrc, GitHub Actions workflow text and shell commands are modeled.
- The index-override rule is a flag match, so a mirror set in a config file rather than a flag is not seen.
- The pip rules are line and token text rules. They do not resolve a requirement against PyPI and do not check a hash against a real artifact. A hash is accepted when it is `--hash=sha256:` plus 64 lowercase hex characters, so a made-up digest passes.
- pip.conf, PIP_INDEX_URL and PIP_REQUIRE_HASHES are not read, so an index set or hashes enforced through them is not seen. `-r` and `-c` includes are not followed, so a file pulled in by an include is not judged.
- The pip rules cover requirements files and `pip install` commands only. pyproject.toml, setup.py, Pipfile, poetry and conda files, `--find-links` and local directory installs are not modeled. `===` and a version with a trailing wildcard count as not exact, so they are flagged.
- A URL requirement is accepted only with a hash on its line. All data for the pip classes is synthetic and written for this repo, and the pip rules were not run against real requirements files.
- A range is any non-exact version string, including a legitimate git or file spec.

## CI

The workflow in .github/workflows/ci.yml runs `python evaluate.py` and `python -m pytest -q` on push and pull request, with each action pinned to a commit.

## Architecture

| Path | Role | Lines |
|---|---|---|
| `checks.py` | The scanners (npm, CI, pip) and the `scan` dispatcher; pure text and regex, no subprocess or network call | 224 |
| `evaluate.py` | The oracle: scans every case and prints the table | 31 |
| `mutants.py` | Mutation check: loosens copies of `checks.py` and requires red tests | 120 |
| `cases.jsonl` | Planted bad cases and controls, one JSON object per line | 58 |
| `pytest.ini` | Test configuration | 2 |
| `tests/test_proof.py` | Proof tests: table matches output, per-rule loosening, requirements R1 to R18, seeded fuzz, chaos | 388 |
| `SPEC.md` | Numbered requirements R1 to R18 (each names its test), threats, steelman and pre-mortem | 79 |
| `requirements-dev.txt` | Hash-locked test dependencies (pytest and its dependencies) | 102 |

Data flow:

1. `evaluate.py` reads every case from `cases.jsonl`.
2. Each case goes through `checks.scan` with its manifest kind.
3. A planted case counts as caught only when the findings carry exactly its class; a control counts as passed only when the findings are empty.
4. It prints the table and exits with code zero only when every count is N/N.
5. `mutants.py` loosens copies of `checks.py` and requires `tests/` to go red.

## Test and mutation evidence

Measured on 2026-12-13 on macOS by running all three oracles from the repo root. Each exited with code zero (rc=0). Last line of `python3 evaluate.py`:

```text
| control | - | 12/12 |
```

Last line of `python3 mutants.py`:

```text
mutants killed 67/67
```

## Change log

| Date | Change | Oracle after |
|---|---|---|
| 2026-12-13 | R18: pip global options before `install` no longer hide a command; seeded fuzz and chaos tests; README install line hash-locked | `146 passed`; `mutants killed 67/67` |
| 2026-12-13 | R10 to R17: 17 bypasses from an outside hostile review closed (remote-exec class, npx pins, zero SHA, lifecycle hooks); CI installs with `--require-hashes` | `mutants killed 66/66`; replay of the 17 bypasses caught 17/17 |
| 2026-12-04 | pip classes added: requirements and pip-command rules, 31 cases, tests R1 to R8, 41 mutants, SPEC.md | `python3 evaluate.py` last line `\| control \| - \| 12/12 \|`; `python3 mutants.py` last line `mutants killed 54/54` |
| 2026-10-25 | Additive restructuring to the README standard: sections added, no old line altered | `python3 evaluate.py` last line `\| control \| - \| 5/5 \|`; `python3 mutants.py` last line `mutants killed 13/13` |
| 2026-10-02 | First commits: scanners, planted cases, tests (date from the repo git log) | none: no oracle output was recorded for those commits |

## License

MIT, see LICENSE.

Requirements: Python 3, pytest
