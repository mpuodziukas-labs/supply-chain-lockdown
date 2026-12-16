# Changelog

## 2026-12-16

- docs: first-screen if/then block, control map with OSCAL file, plainer README prose

## Unreleased
- docs: quickstart and selftest entry point
- docs: plain wording in README (2026-12-14)

## 2026-12-13
- build: Makefile install hint points at the hash-locked requirements file

- ci: hash-locked test dependencies (--require-hashes) and SHA-pinned actions
- fix: bundled npm entries are covered by a hashed parent, R10 tests
- fix: pip global options before install no longer hide a command (R18), seeded fuzz and chaos tests, 67 mutants
- fix: 17 bypasses from an outside hostile review closed (R11-R17): all npm lifecycle hooks, integrity format, off-registry tarballs, zero-SHA and docker refs, curl-to-shell, unpinned npx, npm rebuild, unpinned pip names in commands; 66 mutants
- feat: add make targets and spec
