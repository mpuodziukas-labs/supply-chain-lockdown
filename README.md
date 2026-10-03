# supply-chain-lockdown

Proves: software supply-chain security for AI agents. Verify in 60s: `python3 evaluate.py && python3 -m pytest -q`.

![CI](https://github.com/mpuodziukas-labs/supply-chain-lockdown/actions/workflows/ci.yml/badge.svg)

## Business problem

AI coding agents install dependencies and edit CI files without a human reading
every line. One loose version range, an unhashed lockfile entry, an install-time
script, a package config that runs scripts, an action pinned to a movable tag,
or a swapped package index is enough to pull a hostile release into a build.
This runner reads a set of manifests and fails on each of those six habits.

## Run it in 60 seconds

```
python3 -m pip install pytest
python3 evaluate.py
python3 -m pytest -q
```

## What it checks

| class | RED when |
|---|---|
| range | a dependency is a range, tag or wildcard instead of an exact version |
| integrity | a lockfile entry has no integrity hash |
| install-script | a manifest defines preinstall, install or postinstall |
| ignore-scripts | the package config does not set ignore-scripts=true |
| ci-pin | a CI step uses an action not pinned to a 40-hex commit sha |
| index-override | a command overrides the package index (index-url, extra-index-url, find-links, trusted-host, registry, -i) |

Anything malformed, empty or of an unknown kind is RED, never skipped.

## Results

| class | planted caught | control passed |
|---|---|---|
| range | 5/5 | - |
| integrity | 2/2 | - |
| install-script | 3/3 | - |
| ignore-scripts | 3/3 | - |
| ci-pin | 4/4 | - |
| index-override | 5/5 | - |
| control | - | 5/5 |

## Honesty Statement

The cases in cases.jsonl are synthetic manifests written for this repo. Each
planted case is labeled with the one class it should trigger. Nothing here was
taken from a client or a production system.

## Limitations

- Checks are static text and JSON rules. They do not resolve a lockfile against a registry or verify a hash matches the published artifact.
- Only the npm lockfile v3 shape, .npmrc, GitHub Actions workflow text and shell commands are modeled.
- The index-override rule is a flag match, so a mirror configured in a config file rather than a flag is not seen.
- A range is any non-exact version string, including a legitimate git or file spec.
