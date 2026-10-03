# supply-chain-lockdown

Proves: a planted unpinned dependency or install script fails the gate. Verify in 60s: python3 evaluate.py

An AI coding agent can add a dependency or edit a CI file and a hostile release reaches the build before any human reads the diff. The team that owns the build pays for it, through a compromised pipeline, a rotated set of credentials and a rebuilt release.

## Run it (60s)

```
python3 -m pip install pytest
python3 evaluate.py
python3 -m pytest -q
```

`python3 evaluate.py` printed:

```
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

## CI

The workflow in .github/workflows/ci.yml runs `python evaluate.py` and `python -m pytest -q` on push and pull request, with each action pinned to a commit.

## License

MIT, see LICENSE.
