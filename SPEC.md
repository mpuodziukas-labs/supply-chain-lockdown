# SPEC: supply-chain-lockdown, pip section

Problem: show, with synthetic requirements files and shell or CI pip commands, that a static text gate flags an unpinned, unhashed, redirected or URL-sourced Python dependency and a `pip install -r` run without hash enforcement.

Audience: reviewers who want a runnable check of the idea, not a package manager.

Only the pip classes are specified here. The npm and CI classes are described in README.md.

## Fixed parameters

- Two new manifest kinds go through `checks.scan`: `requirements` (a requirements file) and `pip-cmd` (shell or CI text that may contain pip commands). The existing kinds and their classes are unchanged.
- A finding is a string `class: detail`. Empty list means GREEN.
- Reading rules, both kinds: a leading byte order mark is dropped; CRLF, CR and LF all end a line; a line ending in a backslash joins the next line (a comment line never joins); a `#` at the start of a line or after whitespace starts a comment.
- Exact pin: the version part of a requirement is exactly `==` followed by one version with no `*`.
- Hash mode: a requirements file is in hash mode when any line carries `--hash=sha256:` followed by 64 lowercase hex characters, or any line is `--require-hashes`.
- Default index: `https://pypi.org/simple`, with or without a trailing slash, any letter case.
- A URL, VCS or archive spec is one that contains `://`, starts with `git+`, `hg+`, `svn+`, `bzr+` or `file:`, or ends in `.whl`, `.tar.gz`, `.tgz` or `.zip`.
- Include lines (`-r`, `-c`, `--requirement`, `--constraint`) are not followed and not judged.

## Requirements (each is pass or fail)

- R1 pip-unpinned: in a `requirements` file, each requirement line whose version part is not an exact pin (a bare name, `>=`, `~=`, `<`, `!=`, `==2.*`) yields exactly one finding starting `pip-unpinned:`, whether or not the line carries a hash. A line pinned with `==` yields none.
- R2 pip-no-hash: in a `requirements` file in hash mode, each exactly pinned requirement line with no `--hash=sha256:` of 64 hex characters yields exactly one finding starting `pip-no-hash:`. A hash with another algorithm or a short digest does not count. The same line in a file that is not in hash mode yields none. A hash on a backslash continuation line counts for its requirement.
- R3 pip-index-override: in a `requirements` file or in a pip install command of a `pip-cmd` text, `--index-url`, `--extra-index-url` (space or `=` form) and `-i` with a value other than the default index each yield one finding starting `pip-index-override:`. The same flags with the default index yield none.
- R4 pip-url-install: a requirement line (also after `-e` or `--editable`, or in the form `name @ spec`) or a pip install command argument that is a URL, VCS or archive spec yields one finding starting `pip-url-install:` unless the line carries a `--hash=sha256:` of 64 hex characters. Such a line yields no pip-unpinned or pip-no-hash finding.
- R5 pip-cmd-no-require-hashes: in a `pip-cmd` text, each pip install command that has `-r`, `-rFILE` or `--requirement` and has no `--require-hashes` yields one finding starting `pip-cmd-no-require-hashes:`. Commands joined by `&&`, `||`, `;` or a pipe are judged one by one. `pip`, `pip3` and `python -m pip` all count. A pip install command with no `-r` yields no finding of this class.
- R6 Benign look-alikes stay GREEN: a comment line, a trailing comment, a `-r other.txt` or `-c` include, `--index-url https://pypi.org/simple`, an environment marker after a pinned requirement, a hash on a continuation line, a URL requirement that carries a hash, and a comment that mentions `pip install -r`.
- R7 Hostile input: an empty file, a file of only whitespace and comments (finding starting `malformed:`), a CRLF file with a backslash continuation, a file with a leading byte order mark, a 200000 character line, and duplicate entries each give a result and never a traceback. The CRLF and byte order mark files give the same findings as their LF form. A 200000 character line is scanned in under 5 seconds. A duplicate entry is judged each time it appears.
- R8 `python3 evaluate.py` prints one row per class including the five new classes, each `N/N` with N at least 2, and the control row `M/M`. README Results equals that output and a test fails when they drift.
- R10 npm bundled entries: a lockfile entry with `inBundle: true` yields no integrity finding when its nearest ancestor entry that is not bundled has a hash starting `sha`. A bundled entry with no such ancestor (top level, or an unhashed parent) yields one finding starting `integrity:`. Found by running this gate on the author's own site lockfile: 6 bundled wasm packages were false RED.
- R11 Every npm lifecycle script that runs on install, pack or publish (preinstall, install, postinstall, preprepare, prepare, postprepare, prepack, postpack, prepublish, prepublishOnly) yields `install-script:`; other script names yield none.
- R12 A lockfile integrity value must be one well-formed sha512, sha384 or sha256 SRI string; sha1, short, padded wrong, foreign-alphabet or trailing-space values yield `integrity:`.
- R13 A lockfile `resolved` value that is not a string starting `https://registry.npmjs.org/` yields `index-override:`; an entry with no `resolved` yields none of this class.
- R14 An all-zero 40-hex action ref yields `ci-pin:`; a `docker://` action needs `@sha256:` and 64 hex characters.
- R15 CI text that switches install scripts back on (`--ignore-scripts=false`, `--ignore-scripts false`, `--no-ignore-scripts`, `npm rebuild`) yields `ignore-scripts:`.
- R16 A requirement named directly in a pip install command (not after `-r`, `-c`, `-e` or another value flag, not a URL) must be an exact `==` pin, else `pip-unpinned:`. Reversal of the earlier rule that `pip install pytest` was GREEN: an unpinned install in CI runs the newest release with the job's secrets.
- R17 CI text that pipes a curl or wget download into a shell, or runs `npx` on a package without an exact version, yields `remote-exec:`. `npx --no-install` and `npx --offline` cannot download, so they yield none; plain `npx tsc` is RED because a missing local TypeScript makes npx fetch the unrelated npm package named `tsc`.
- R11-R17 came from a hostile outside-model review: 17 bypass inputs, 4/17 caught before, each rerun by the author against the code.
- R9 Mutation check: the unmodified copy passes; each mutant that switches off one pip protection makes the tests fail; and each mutant fails the test named for it, not an unrelated one.

## Threats

| Threat | Class that answers it | Requirement |
|---|---|---|
| A range lets a hostile new release in | pip-unpinned | `R1` |
| A pinned name with no hash lets a swapped artifact in | pip-no-hash | `R2` |
| A private name resolved from a public index (dependency confusion) | pip-index-override | `R3` |
| An install from a URL or repository head skips the index and its hashes | pip-url-install | `R4` |
| A hash file exists but CI never enforces it | pip-cmd-no-require-hashes | `R5` |
| A harmless-looking line trips the gate and the gate gets switched off | benign look-alikes | `R6` |
| A byte order mark, CRLF or a continuation hides a line from the gate | hostile input | `R7` |

## Out of scope

Resolving anything against PyPI or any index, checking that a hash matches a real artifact, pip.conf, environment variables such as PIP_INDEX_URL or PIP_REQUIRE_HASHES, following `-r` includes, pyproject.toml, setup.py, Pipfile, poetry or conda files, local directory installs, `--find-links`, and any claim of conformance to a standard.

## Steelman and pre-mortem

Steelman: the strongest case that this proves nothing.
- Every case is synthetic and written by the same author as the rules, so the rules pass their own tests by construction.
- A text rule cannot tell a real digest from 64 hex characters, so a fake hash passes.
- A real project with an include chain or a pip.conf is not seen at all.

Pre-mortem: how it fails in front of a screener.
- A screener feeds a pinned file that uses a form not listed here (for example `===`), and the gate flags it as unpinned or misses a variant.
- A screener asks what happens to `-r` includes, and the answer is that they are skipped, so a hash-less included file passes.
- A screener points out that the mutant list is finite, so a weakening that is not listed is not shown to be caught.

## Commands

| step | command | what it proves |
|---|---|---|
| oracle | `python3 evaluate.py` | the evaluator output matches the README results |
| tests | `make test` | the steps in the Makefile test target pass; it prints `need: pip install pytest` and exits 1 when pytest is missing |
| mutants | `make mutants` | exit 1 if any mutant survives or if fewer than 3 are defined |
| regen | `make regen` | nothing is generated, a cold clone stays clean |
| check | `make check` | every tracked python file compiles and SPEC.md exists |

- R18. A pip command with global options between `pip` and `install` (`pip --quiet install`, `python -m pip --log x install`, `pip3.12 -q install`) is checked exactly like `pip install`. Found by our own red-team lane (RT-S3, RT-S4). A seeded fuzz test pads 300 commands with random global options; a chaos test feeds junk to all 7 manifest kinds and requires a list back, never an exception.
