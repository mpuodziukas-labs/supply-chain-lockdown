import json, pathlib, sys
import pytest
ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import checks, evaluate

ROWS = [json.loads(l) for l in (ROOT / "cases.jsonl").read_text().splitlines() if l]
CLASSES = sorted({r["class"] for r in ROWS if r["bad"]})

def verdict(row):
    return checks.scan(row["kind"], row["text"])

def test_every_class_is_planted():
    assert CLASSES == sorted(["ci-pin", "ignore-scripts", "index-override", "install-script", "integrity", "range",
                              "pip-unpinned", "pip-no-hash", "pip-index-override", "pip-url-install",
                              "pip-cmd-no-require-hashes"])

@pytest.mark.parametrize("row", [r for r in ROWS if not r["bad"]], ids=lambda r: r["id"])
def test_control_is_green(row):
    assert verdict(row) == []

@pytest.mark.parametrize("row", [r for r in ROWS if r["bad"]], ids=lambda r: r["id"])
def test_planted_case_is_red_with_its_class(row):
    found = verdict(row)
    assert found and all(f.startswith(row["class"] + ":") for f in found), found

def test_malformed_manifest_is_red():
    assert checks.scan("package.json", "{not json")
    assert checks.scan("lockfile", "")
    assert checks.scan("unknown-kind", "x")

def test_readme_matches_output():
    readme = (ROOT / "README.md").read_text()
    assert evaluate.results() in readme, "README results drifted from evaluate.py"

def test_mutant_range_check_loosened(monkeypatch):
    real = evaluate.results()
    monkeypatch.setattr(checks, "PIN", checks.re.compile(r"^[\^~]?\d+\.\d+\.\d+$"))
    assert evaluate.results() != real

def test_mutant_install_script_list_loosened(monkeypatch):
    real = evaluate.results()
    monkeypatch.setattr(checks, "HOOKS", ("preinstall",))
    assert evaluate.results() != real

def test_mutant_sha_length_loosened(monkeypatch):
    real = evaluate.results()
    monkeypatch.setattr(checks, "SHA", checks.re.compile(r"^[0-9a-f]{7,}$"))
    assert evaluate.results() != real

def test_mutant_integrity_check_disabled(monkeypatch):
    real = evaluate.results()
    monkeypatch.setitem(checks.CHECKS, "lockfile", lambda text: [])
    assert evaluate.results() != real

def test_mutant_index_flag_dropped(monkeypatch):
    real = evaluate.results()
    monkeypatch.setattr(checks, "INDEX_FLAG", checks.re.compile(r"--index-url\b"))
    assert evaluate.results() != real

def test_mutant_npmrc_check_disabled(monkeypatch):
    real = evaluate.results()
    monkeypatch.setitem(checks.CHECKS, "npmrc", lambda text: [])
    assert evaluate.results() != real


# ---- pip section: the number in each test name is the requirement in SPEC.md ----
H = "a" * 64


def fnd(kind, text):
    return checks.scan(kind, text)


def only(kind, text, cls, n=1):
    found = fnd(kind, text)
    assert len(found) == n and all(f.startswith(cls + ":") for f in found), found


def test_r1_unpinned_flags_every_non_exact_form():
    for line in ["requests", "requests>=2", "requests~=2.31", "requests<3", "requests!=2.0", "requests==2.*", "requests[socks]>=2"]:
        only("requirements", line + "\n", "pip-unpinned")
    only("requirements", f"requests>=2 --hash=sha256:{H}\n", "pip-unpinned")


def test_r1_exact_pin_is_green():
    assert fnd("requirements", "requests==2.31.0\nrequests[socks]==2.31.0\n") == []


def test_r2_no_hash_only_in_hash_mode():
    only("requirements", f"a==1 --hash=sha256:{H}\nb==2\n", "pip-no-hash")
    only("requirements", "--require-hashes\nb==2\n", "pip-no-hash")
    assert fnd("requirements", "a==1\nb==2\n") == []


def test_r2_wrong_algorithm_or_short_digest_does_not_count():
    only("requirements", f"a==1 --hash=sha256:{H}\nb==2 --hash=md5:{'c' * 32}\n", "pip-no-hash")
    only("requirements", f"a==1 --hash=sha256:{H}\nb==2 --hash=sha256:{H[:63]}\n", "pip-no-hash")
    only("requirements", f"a==1 --hash=sha256:{H}\nb==2 --hash=sha256:{H.upper()}\n", "pip-no-hash")


def test_r2_hash_on_continuation_line_counts():
    assert fnd("requirements", f"a==1 \\\n    --hash=sha256:{H}\n") == []


def test_r3_index_flags_off_default_are_red_in_both_kinds():
    x = "https://example.invalid/simple"
    for flag in [f"--index-url {x}", f"--index-url={x}", f"--extra-index-url {x}", f"--extra-index-url={x}", f"-i {x}"]:
        only("requirements", flag + "\nrequests==2.31.0\n", "pip-index-override")
        only("pip-cmd", f"pip install {flag} requests==2.31.0\n", "pip-index-override")


def test_r3_default_index_is_green():
    for url in ["https://pypi.org/simple", "https://pypi.org/simple/", "HTTPS://PyPI.org/simple"]:
        assert fnd("requirements", f"--index-url {url}\nrequests==2.31.0\n") == []
        assert fnd("pip-cmd", f"pip install -i {url} requests==2.31.0\n") == []


def test_r4_url_vcs_and_archive_are_red_unless_hashed():
    for spec in ["git+https://example.invalid/x.git", "git+ssh://git@example.invalid/x.git@v1", "x @ https://example.invalid/x.zip",
                 "https://example.invalid/x-1.0.tgz", "./x-1.0.tar.gz", "dist/x-1.0-py3-none-any.whl", "file:///tmp/x",
                 "-e git+https://example.invalid/x.git#egg=x", "-e file:./x", "--editable git+https://example.invalid/x.git#egg=x"]:
        only("requirements", spec + "\n", "pip-url-install")
        assert fnd("requirements", f"{spec} --hash=sha256:{H}\n") == []
    only("pip-cmd", "pip install https://example.invalid/x.zip\n", "pip-url-install")
    assert fnd("pip-cmd", f"pip install https://example.invalid/x.zip --hash=sha256:{H}\n") == []


def test_r4_url_in_a_value_flag_is_not_an_install_target():
    assert fnd("pip-cmd", "pip install --require-hashes -r ./reqs.txt -c https://pypi.org/constraints.txt\n") == []


def test_r5_cmd_without_require_hashes_is_red():
    for cmd in ["pip install -r r.txt", "pip3 install --requirement r.txt", "python3 -m pip install -rr.txt", "pip install --requirement=r.txt"]:
        only("pip-cmd", cmd + "\n", "pip-cmd-no-require-hashes")
    only("pip-cmd", "echo hi; pip install -r a.txt || true\n", "pip-cmd-no-require-hashes")


def test_r5_commands_are_judged_one_by_one():
    only("pip-cmd", "pip install --require-hashes -r a.txt && pip install -r b.txt\n", "pip-cmd-no-require-hashes")
    only("pip-cmd", "pip install -r a.txt && pip install -r b.txt\n", "pip-cmd-no-require-hashes", 2)


def test_r5_green_forms():
    assert fnd("pip-cmd", "pip install --require-hashes -r r.txt\npip install pytest==8.3.4\npip --version\n") == []
    assert fnd("pip-cmd", "pip install \\\n  --require-hashes \\\n  -r r.txt\n") == []


def test_r6_lookalikes_stay_green():
    text = "# requests>=2\n   # indented comment\n-r other.txt\n--requirement other2.txt\n-c c.txt\nrequests==2.31.0  # pin\nflask==3.0.0 ; python_version >= '3.9'\n"
    assert fnd("requirements", text) == []
    assert fnd("pip-cmd", "# pip install -r r.txt\necho ok\n") == []
    assert fnd("pip-cmd", "echo pip is great\n") == []


def test_r6_comment_line_ending_in_backslash_does_not_hide_the_next_line():
    only("requirements", "# note \\\nrequests>=2\n", "pip-unpinned")


def test_r6_url_fragment_hash_sign_is_not_a_comment():
    only("requirements", "git+https://example.invalid/x.git#egg=x\n", "pip-url-install")


def test_r7_empty_and_comment_only_files_are_red():
    for text in ["", "   \n\n", "# nothing\n  # still nothing\n", "﻿"]:
        found = fnd("requirements", text)
        assert len(found) == 1 and found[0].startswith("malformed:"), (text, found)


def test_r7_crlf_and_bom_match_lf():
    lf = f"a==1 \\\n  --hash=sha256:{H}\nb==2\n--index-url https://example.invalid/s\nc>=1\n"
    want = fnd("requirements", lf)
    assert len(want) == 3
    assert fnd("requirements", lf.replace("\n", "\r\n")) == want
    assert fnd("requirements", lf.replace("\n", "\r")) == want
    assert fnd("requirements", "﻿" + lf) == want
    assert fnd("requirements", "﻿--index-url https://example.invalid/s\na==1\n")[0].startswith("pip-index-override:")
    assert fnd("requirements", "﻿a==1\n") == []
    assert fnd("pip-cmd", "﻿pip install -r r.txt\r\n") != []


def test_r7_very_long_lines_finish_fast():
    import time
    n = 200000
    cases = [("a" * n + "==1.0\n", None), ("a" * n + "\n", "pip-unpinned"), ("requests==1 " + " " * n + "x\n", "pip-unpinned"),
             ("#" + " " * n + "\na==1\n", None), ("a==1 " + "\t " * n + "\n", None), ("a==1 [" + "x" * n + "\n", "pip-unpinned")]
    for text, want in cases:
        t = time.time()
        found = fnd("requirements", text)
        assert time.time() - t < 5
        if want is None:
            assert found == [], found
        else:
            assert found and all(f.startswith(want + ":") for f in found), found
    t = time.time()
    fnd("pip-cmd", "pip install " + "x " * n + "\n")
    assert time.time() - t < 5


def test_r7_long_finding_text_is_truncated():
    assert len(fnd("requirements", "a" * 200000 + "\n")[0]) < 400


def test_r7_duplicates_are_judged_each_time():
    only("requirements", "requests>=2\nrequests>=2\n", "pip-unpinned", 2)
    assert fnd("requirements", "requests==2\nrequests==2\n") == []
    only("pip-cmd", "pip install -r a.txt\npip install -r a.txt\n", "pip-cmd-no-require-hashes", 2)


def test_r7_pip_kinds_never_raise_on_odd_text():
    for kind in ["requirements", "pip-cmd"]:
        for text in ["\x00", "\\", "\\\n", "-", "--hash=", "--index-url", "-i", "@", "[", "pip install", "pip install -r", "  \\\n  \\\n"]:
            assert isinstance(fnd(kind, text), list)


def test_r7_dangling_index_flag_is_red():
    only("requirements", "--index-url\nrequests==2\n", "pip-index-override")


def test_r8_every_pip_class_prints_full_count():
    table = evaluate.results().splitlines()
    for cls in ["pip-unpinned", "pip-no-hash", "pip-index-override", "pip-url-install", "pip-cmd-no-require-hashes"]:
        row = [l for l in table if l.startswith(f"| {cls} |")]
        assert len(row) == 1, cls
        got, total = row[0].split("|")[2].strip().split("/")
        assert got == total and int(total) >= 2, row
    ctl = table[-1].split("|")[3].strip().split("/")
    assert ctl[0] == ctl[1] and int(ctl[1]) >= 12, table[-1]


def _lock(pk):
    return json.dumps({"lockfileVersion": 3, "packages": dict({"": {"name": "x"}}, **pk)})


SHA = "sha512-" + "A" * 86 + "=="


def test_r10_bundled_child_of_hashed_parent_is_green():
    pk = {"node_modules/p": {"version": "1.0.0", "integrity": SHA},
          "node_modules/p/node_modules/c": {"version": "1.0.0", "inBundle": True}}
    assert fnd("lockfile", _lock(pk)) == []


def test_r10_bundled_child_of_unhashed_parent_is_red():
    pk = {"node_modules/p": {"version": "1.0.0"},
          "node_modules/p/node_modules/c": {"version": "1.0.0", "inBundle": True}}
    only("lockfile", _lock(pk), "integrity", n=2)


def test_r10_top_level_inbundle_cannot_dodge_the_hash():
    only("lockfile", _lock({"node_modules/c": {"version": "1.0.0", "inBundle": True}}), "integrity")


def test_r10_nested_bundle_walks_to_nearest_hashed_ancestor():
    pk = {"node_modules/p": {"version": "1.0.0", "integrity": SHA},
          "node_modules/p/node_modules/a": {"version": "1.0.0", "inBundle": True},
          "node_modules/p/node_modules/a/node_modules/b": {"version": "1.0.0", "inBundle": True}}
    assert fnd("lockfile", _lock(pk)) == []


def _one(e):
    return _lock({"node_modules/a": e})


@pytest.mark.parametrize("hook", ["prepare", "preprepare", "postprepare", "prepack", "postpack", "prepublish", "prepublishOnly"])
def test_r11_every_lifecycle_script_is_red(hook):
    only("package.json", json.dumps({"name": "x", "scripts": {hook: "node x"}}), "install-script")


def test_r11_plain_scripts_stay_green():
    assert fnd("package.json", json.dumps({"name": "x", "scripts": {"test": "node t", "build": "node b", "prepared": "x"}})) == []


@pytest.mark.parametrize("bad", ["sha", "sha1-2jmj7l5rSw0yVb/vlWAYkK/YBwk=", "sha512-AAAA", "sha512-" + "A" * 85 + "==",
                                 "sha512-" + "!" * 86 + "==", "sha256-" + "A" * 86 + "==", "md5-" + "A" * 22 + "==", SHA + " "])
def test_r12_weak_or_malformed_hash_is_red(bad):
    only("lockfile", _one({"version": "1.0.0", "integrity": bad}), "integrity")


@pytest.mark.parametrize("good", [SHA, "sha384-" + "A" * 64, "sha256-" + "A" * 43 + "="])
def test_r12_strong_hash_is_green(good):
    assert fnd("lockfile", _one({"version": "1.0.0", "integrity": good})) == []


@pytest.mark.parametrize("url", ["https://evil.example/a-1.0.0.tgz", "http://registry.npmjs.org/a/-/a-1.0.0.tgz",
                                 "git+ssh://git@github.com/x/y.git#abc", "https://registry.npmjs.org.evil.example/a.tgz",
                                 "https://registry.npmjs.org@evil.example/a.tgz", 7])
def test_r13_resolved_off_the_default_registry_is_red(url):
    only("lockfile", _one({"version": "1.0.0", "integrity": SHA, "resolved": url}), "index-override")


def test_r13_default_registry_and_no_resolved_stay_green():
    assert fnd("lockfile", _one({"version": "1.0.0", "integrity": SHA, "resolved": "https://registry.npmjs.org/a/-/a-1.0.0.tgz"})) == []
    assert fnd("lockfile", _one({"version": "1.0.0", "integrity": SHA})) == []


def test_r14_all_zero_pin_is_red():
    only("ci", "steps:\n  - uses: actions/checkout@" + "0" * 40 + "\n", "ci-pin")


def test_r14_docker_action_needs_a_digest():
    only("ci", "steps:\n  - uses: docker://alpine:latest\n", "ci-pin")
    only("ci", "steps:\n  - uses: docker://alpine@sha256:abc\n", "ci-pin")
    assert fnd("ci", "steps:\n  - uses: docker://alpine@sha256:" + "a" * 64 + "\n") == []
    assert fnd("ci", "steps:\n  - uses: ./local\n") == []


@pytest.mark.parametrize("cmd", ["npm ci --ignore-scripts=false", "npm ci --no-ignore-scripts", "npm ci && npm rebuild",
                                 "npm  rebuild sharp", "npm ci --ignore-scripts false"])
def test_r15_scripts_switched_back_on_in_ci_is_red(cmd):
    only("ci", "steps:\n  - run: " + cmd + "\n", "ignore-scripts")


def test_r15_plain_npm_ci_stays_green():
    assert fnd("ci", "steps:\n  - run: npm ci --ignore-scripts\n  - run: npm ci\n") == []


@pytest.mark.parametrize("cmd", ["pip install requests", "pip3 install 'flask>=2'", "python -m pip install pytest==8.*",
                                 "pip install -U requests"])
def test_r16_pip_command_unpinned_name_is_red(cmd):
    assert any(f.startswith("pip-unpinned:") for f in fnd("pip-cmd", cmd + "\n")), fnd("pip-cmd", cmd + "\n")


def test_r16_pip_command_exact_pin_or_file_has_no_unpinned_finding():
    for cmd in ["pip install requests==2.31.0", "pip install -r req.txt --require-hashes", "pip install -e ."]:
        assert not any(f.startswith("pip-unpinned:") for f in fnd("pip-cmd", cmd + "\n")), cmd


@pytest.mark.parametrize("cmd", ["curl -fsSL https://x/i.sh | sh", "wget -qO- https://x/i | bash", "curl https://x | sudo bash -s",
                                 "bash <(curl -s https://x)", "npx some-tool@latest", "npx some-tool", "npx -y some-tool@^1"])
def test_r17_remote_code_run_in_ci_is_red(cmd):
    only("ci", "steps:\n  - run: " + cmd + "\n", "remote-exec")


def test_r17_exact_npx_and_plain_curl_stay_green():
    assert fnd("ci", "steps:\n  - run: npx some-tool@1.2.3\n  - run: curl -fsSL -o f.tgz https://x/f.tgz\n") == []


def test_r17_npx_that_cannot_download_stays_green():
    assert fnd("ci", "steps:\n  - run: npx --no-install tsc --noEmit\n  - run: npx --offline eslint .\n") == []
    only("ci", "steps:\n  - run: npx --yes tsc\n", "remote-exec")


def test_r18_global_options_before_install():
    for cmd in ("pip --disable-pip-version-check install -r requirements.txt",
                "python -m pip --quiet install -r requirements.txt",
                "pip3.12 -q install -r requirements.txt",
                "pip --log /tmp/pip.log install -r requirements.txt",
                "python3 -m pip --no-cache-dir --isolated install pytest"):
        assert fnd("pip-cmd", cmd), cmd
    assert fnd("pip-cmd", "pip --quiet install --require-hashes -r requirements-dev.txt") == []
    assert fnd("pip-cmd", "pip --version") == []
    assert fnd("pip-cmd", "pip show install") == []


def test_r18_fuzz_global_option_padding():
    import random
    rng = random.Random(1337)
    opts = ["-q", "--quiet", "-v", "--isolated", "--no-cache-dir", "--disable-pip-version-check", "--log x.log", "--retries 3"]
    for _ in range(300):
        pad = " ".join(rng.sample(opts, rng.randint(1, 4)))
        head = rng.choice(["pip", "pip3", "python -m pip", "python3 -m pip"])
        assert fnd("pip-cmd", f"{head} {pad} install -r requirements.txt"), pad
        assert fnd("pip-cmd", f"{head} {pad} install --require-hashes -r requirements.txt") == [], pad


def test_chaos_no_kind_crashes_on_junk():
    import random
    rng = random.Random(1337)
    kinds = ["package.json", "lockfile", "npmrc", "ci", "requirements", "pip-cmd", "shell"]
    seeds = ["", "{}", "[]", "null", "\x00\x00", "{\"packages\": []}", "{\"packages\": {\"node_modules/a\": 5}}",
             "{\"lockfileVersion\": 3, \"packages\": {\"\": {}, \"node_modules/a\": {\"integrity\": 7}}}",
             "-r\n", "--hash=\n", "uses: \n", "pip install " + "a" * 100000, "\ud800".encode("utf-8", "surrogatepass").decode("utf-8", "replace")]
    alphabet = "{}[]\":,\n -=@/#\\\x00​pipnstallusesrhash0123456789abcdef"
    for k in kinds:
        for s in seeds:
            assert isinstance(checks.scan(k, s), list), (k, s[:20])
        for _ in range(300):
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 200)))
            r = checks.scan(k, s)
            assert isinstance(r, list) and all(isinstance(x, str) for x in r), (k, s)


def test_chaos_junk_lockfile_and_requirements_fail_closed():
    for s in ("", "{}", "[]", "null", "not json", "{\"packages\": 5}"):
        assert checks.scan("lockfile", s), s
    for s in ("", "# only a comment\n", "\n\n"):
        assert checks.scan("requirements", s), s
