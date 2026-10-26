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
    ("hooks: preinstall is not flagged", C, 'HOOKS = ("preinstall", "install", "postinstall")', 'HOOKS = ("install", "postinstall")', P),
    ("hooks: postinstall is not flagged", C, 'HOOKS = ("preinstall", "install", "postinstall")', 'HOOKS = ("preinstall", "install")', P),
    ("hooks: the install script check is removed", C, '        if hook in (data.get("scripts") or {}):', "        if False:", P),
    ("lockfile: the integrity check is removed", C, '        if not (isinstance(entry, dict) and str(entry.get("integrity", "")).startswith("sha")):', "        if False:", P),
    ("npmrc: a config without ignore-scripts passes", C, '    return ["ignore-scripts: package config does not set ignore-scripts=true"]', "    return []", P),
    ("ci: an action pinned to a tag is accepted", C, "        if not SHA.match(pin):", "        if False:", P),
    ("ci: a short hex ref counts as a commit pin", C, 'SHA = re.compile(r"^[0-9a-f]{40}$")', 'SHA = re.compile(r"^[0-9a-f]{7,40}$")', P),
    ("ci: index overrides in a workflow are ignored", C, "    return out + _index(text)", "    return out", P),
    ("index: --registry is not flagged", C, "|--trusted-host|--registry)", "|--trusted-host)", P),
    ("index: the short -i flag is not flagged", C, r"|(?<![\w-])-i\s", "", P),
    ("shell: index overrides in a script are ignored", C, '"shell": _index}', '"shell": lambda text: []}', P),
    ("scan: an unknown manifest kind is scanned as clean", C, "    if fn is None:", "    if False:", P),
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
