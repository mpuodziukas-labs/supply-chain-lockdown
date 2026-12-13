"""Mutation check: remove each defense in a scratch copy, the matching tests must go RED.
A control copy must pass first. A mutant that hangs past TIMEOUT counts as killed.
Usage: python3 mutants.py [repo_dir]   (default: the directory holding this file)"""
import pathlib, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent
TIMEOUT = 30
P = "tests/test_proof.py"
C = "checks.py"
# (name, file, text to remove, text to put in, test file that must fail)
MUTANTS = [
    ("range: the exact version check is removed", C, "            if not (isinstance(spec, str) and PIN.match(spec)):", "            if False:", P),
    ("hooks: preinstall is not flagged", C, 'HOOKS = ("preinstall", "install", "postinstall",', 'HOOKS = ("install", "postinstall",', P),
    ("hooks: postinstall is not flagged", C, 'HOOKS = ("preinstall", "install", "postinstall",', 'HOOKS = ("preinstall", "install",', P),
    ("hooks: the install script check is removed", C, '        if hook in (data.get("scripts") or {}):', "        if False:", P),
    ("lockfile: the integrity check is removed", C, "        if not hashed(entry):", "        if False:", P),
    ("npmrc: a config without ignore-scripts passes", C, '    return ["ignore-scripts: package config does not set ignore-scripts=true"]', "    return []", P),
    ("ci: an action pinned to a tag is accepted", C, "        if not SHA.match(pin):", "        if False:", P),
    ("ci: a short hex ref counts as a commit pin", C, 'SHA = re.compile(r"^(?!0{40}$)[0-9a-f]{40}$")', 'SHA = re.compile(r"^(?!0{40}$)[0-9a-f]{7,40}$")', P),
    ("ci: index overrides in a workflow are ignored", C, "    return out + _index(text)", "    return out", P),
    ("index: --registry is not flagged", C, "|--trusted-host|--registry)", "|--trusted-host)", P),
    ("index: the short -i flag is not flagged", C, r"|(?<![\w-])-i\s", "", P),
    ("shell: index overrides in a script are ignored", C, '"shell": _index}', '"shell": lambda text: []}', P),
    ("scan: an unknown manifest kind is scanned as clean", C, "    if fn is None:", "    if False:", P),
    # pip classes
    ("pip-unpinned: the exact version check is removed", C, "    if not (m and PIP_EXACT.match(m.group(2))):", "    if False:", P),
    ("pip-unpinned: a wildcard version counts as exact", C, r'PIP_EXACT = re.compile(r"^==\s*[^\s,*;]+$")', r'PIP_EXACT = re.compile(r"^==\s*[^\s,;]+$")', P),
    ("pip-no-hash: the missing hash check is removed", C, "    if hash_mode and not hashed:", "    if False:", P),
    ("pip-no-hash: hash mode is never entered", C, '    hash_mode = any(PIP_HASH.search(l) or l.split()[0] == "--require-hashes" for l in lines)', "    hash_mode = False", P),
    ("pip-no-hash: --require-hashes does not start hash mode", C, ' or l.split()[0] == "--require-hashes"', "", P),
    ("pip-no-hash: any hash text counts as a sha256 hash", C, r'PIP_HASH = re.compile(r"(?<!\S)--hash=sha256:[0-9a-f]{64}(?!\S)")', r'PIP_HASH = re.compile(r"(?<!\S)--hash=\S+")', P),
    ("pip-no-hash: an upper-case digest counts", C, "--hash=sha256:[0-9a-f]{64}", "--hash=sha256:[0-9a-fA-F]{64}", P),
    ("pip-index-override: requirements files are not checked", C, "            out += _pip_index(line.split())", "            pass", P),
    ("pip-index-override: commands are not checked", C, "            out += _pip_index(toks)", "            pass", P),
    ("pip-index-override: the default index is flagged too", C, '.lower() != PIP_DEFAULT_INDEX:', '.lower() != "":', P),
    ("pip-index-override: every index value passes", C, '.lower() != PIP_DEFAULT_INDEX:', '.lower() == None:', P),
    ("pip-index-override: the default index is matched with its case", C, '.rstrip("/").lower()', '.rstrip("/")', P),
    ("pip-index-override: the default index is matched without a trailing slash", C, '.rstrip("/").lower()', ".lower()", P),
    ("pip-index-override: the short -i flag is not flagged", C, '        if tok in ("--index-url", "--extra-index-url", "-i"):','        if tok in ("--index-url", "--extra-index-url"):', P),
    ("pip-index-override: the = form is not flagged", C, '        elif tok.startswith(("--index-url=", "--extra-index-url=")):', "        elif False:", P),
    ("pip-url-install: the URL check is removed", C, "    if _pip_url(spec):", "    if False:", P),
    ("pip-url-install: a hash no longer excuses a URL line", C, 'return [] if hashed else [f"pip-url-install:', 'return [f"pip-url-install:', P),
    ("pip-url-install: archive suffixes are not recognised", C, r"|\.(whl|tar\.gz|tgz|zip)$", "", P),
    ("pip-url-install: the editable prefix is not stripped", C, '    spec = re.sub(r"^(-e|--editable)\\s+", "", spec)', "    spec = spec", P),
    ("pip-url-install: an editable line is skipped as an option", C, ' and not line.startswith(("-e ", "--editable "))', "", P),
    ("pip-url-install: commands are not checked for URL installs", C, "                if _pip_url(t):\n                    if not hashed:", "                if _pip_url(t):\n                    if False:", P),
    ("pip-url-install: a hash no longer excuses a command URL", C, "                    if not hashed:\n                        out.append(f\"pip-url-install", "                    if True:\n                        out.append(f\"pip-url-install", P),
    ("pip-url-install: a value flag argument is taken as an install target", C, '                if t.startswith("-") or (i and toks[i - 1] in PIP_VALUE_FLAGS):', '                if t.startswith("-"):', P),
    ("pip-cmd-no-require-hashes: the check is removed", C, '            if wants_file and "--require-hashes" not in toks:', "            if False:", P),
    ("pip-cmd-no-require-hashes: --require-hashes does not excuse", C, '            if wants_file and "--require-hashes" not in toks:', "            if wants_file:", P),
    ("pip-cmd-no-require-hashes: --requirement is not recognised", C, 't in ("-r", "--requirement") or', 't in ("-r",) or', P),
    ("pip-cmd-no-require-hashes: --requirement= is not recognised", C, ' or t.startswith("--requirement=")', "", P),
    ("pip-cmd-no-require-hashes: -rFILE is not recognised", C, ' or (t.startswith("-r") and not t.startswith("--"))', "", P),
    ("pip-cmd-no-require-hashes: pip3 is not recognised", C, r'PIP_INSTALL = re.compile(r"\bpip(?:3(?:\.\d+)?)?(?:', r'PIP_INSTALL = re.compile(r"\bpip(?:', P),
    ("pip-cmd-no-require-hashes: chained commands are judged as one", C, r'for seg in re.split(r"&&|\|\||;|\|", line):', "for seg in [line]:", P),
    ("pip reading: a backslash continuation is not joined", C, r'        if raw.endswith("\\") and not raw.lstrip().startswith("#"):', "        if False:", P),
    ("pip reading: a comment line joins the next line", C, ' and not raw.lstrip().startswith("#")', "", P),
    ("pip reading: comments are not stripped", C, r'PIP_COMMENT = re.compile(r"(^|\s)#.*$")', r'PIP_COMMENT = re.compile(r"(?!x)x")', P),
    ("pip reading: a leading byte order mark is kept", C, r'text.lstrip("﻿")', "text", P),
    ("pip reading: CR line ends are not split", C, r're.split(r"\r\n|\r|\n", text', r're.split(r"\n", text', P),
    ("pip reading: hash options stay in the version part", C, 'PIP_ANY_HASH.sub("", line)', "line", P),
    ("pip reading: environment markers stay in the version part", C, '.split(";")[0]', "", P),
    ("requirements: option lines are judged as requirements", C, '        if line.startswith("-") and not line.startswith(("-e ", "--editable ")):', "        if False:", P),
    ("requirements: an empty file is scanned as clean", C, "    if not lines:", "    if False:", P),
    ("scan: the requirements kind is scanned as clean", C, '"requirements": requirements,', '"requirements": lambda text: [],', P),
    ("scan: the pip-cmd kind is scanned as clean", C, '"pip-cmd": pip_cmd,', '"pip-cmd": lambda text: [],', P),
    ("integrity: any inBundle entry skips the hash", C, "        return False\n\n    for path", "        return True\n\n    for path", P),
    ("integrity: a bundled entry is covered by an unhashed parent", C, "                return hashed(e)", "                return True", P),
    ("hooks: prepare is not flagged", C, '"preprepare", "prepare", "postprepare"', '"preprepare", "postprepare"', P),
    ("hooks: prepack is not flagged", C, '"prepack", "postpack"', '"postpack"', P),
    ("integrity: any sha prefix is accepted", C, "bool(INTEGRITY.match(e[\"integrity\"]))", "e[\"integrity\"].startswith(\"sha\")", P),
    ("resolved: an off-registry tarball is accepted", C, 'entry["resolved"].startswith(NPM_REGISTRY)', "True", P),
    ("ci-pin: an all-zero ref is accepted", C, 'r"^(?!0{40}$)[0-9a-f]{40}$"', 'r"^[0-9a-f]{40}$"', P),
    ("ci-pin: docker actions are skipped", C, "            if not DOCKER_DIGEST.match(ref):", "            if False:", P),
    ("ignore-scripts: npm rebuild is accepted", C, '|\\bnpm\\s+rebuild\\b")', '")', P),
    ("remote-exec: curl piped to a shell is accepted", C, "    for m in PIPE_SHELL.finditer(text):", "    for m in []:", P),
    ("remote-exec: npx with no version is accepted", C, "        if at <= 0 or not PIN.match(pkg[at + 1:]):", "        if False:", P),
    ("pip-cmd: global options before install hide the command", C, '(?:\\s+-[^\\s=]+(?:=\\S+|\\s+(?!install\\b)[^\\s-]\\S*)?)*\\s+install', '\\s+install', P),
    ("pip-cmd: an unpinned name in a command is accepted", C, "                if n and not PIP_EXACT.match(n.group(2).strip()):", "                if False:", P),
]


def pytest_rc(tree, test):
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", test],
                           cwd=tree, capture_output=True, timeout=TIMEOUT,
                           env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
    except subprocess.TimeoutExpired:
        return 124                                      # a mutant that hangs the tests is caught
    return r.returncode


def fresh(tmp, name):
    dst = pathlib.Path(tmp) / name
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
    return dst


def main():
    killed = 0
    tests = sorted({m[4] for m in MUTANTS})
    with tempfile.TemporaryDirectory() as tmp:
        for t in tests:
            if pytest_rc(fresh(tmp, "control-" + pathlib.Path(t).stem), t) != 0:
                print(f"control FAIL {t}"); return 1
        print(f"control {len(tests)}/{len(tests)} test files pass unmodified")
        for i, (name, f, old, new, test) in enumerate(MUTANTS):
            tree = fresh(tmp, f"m{i}")
            src = (tree / f).read_text()
            if src.count(old) != 1:
                print(f"mutant {name}: pattern matched {src.count(old)} times, want 1"); return 1
            (tree / f).write_text(src.replace(old, new))
            red = pytest_rc(tree, test) != 0
            killed += red
            print(f"{'RED ' if red else 'LIVE'} {name}")
    print(f"mutants killed {killed}/{len(MUTANTS)}")
    return 0 if killed == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
