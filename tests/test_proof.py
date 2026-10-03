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
    assert CLASSES == ["ci-pin", "ignore-scripts", "index-override", "install-script", "integrity", "range"]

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
