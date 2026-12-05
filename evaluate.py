import json, pathlib
import checks
import sys

ORDER = ["range", "integrity", "install-script", "ignore-scripts", "ci-pin", "index-override",
         "pip-unpinned", "pip-no-hash", "pip-index-override", "pip-url-install", "pip-cmd-no-require-hashes"]


def rows():
    p = pathlib.Path(__file__).with_name("cases.jsonl")
    return [json.loads(l) for l in p.read_text().splitlines() if l]


def results():
    data = rows()
    lines = ["| class | planted caught | control passed |", "|---|---|---|"]
    for cls in ORDER:
        bad = [r for r in data if r["bad"] and r["class"] == cls]
        caught = sum(1 for r in bad if any(f.startswith(cls + ":") for f in checks.scan(r["kind"], r["text"])))
        lines.append(f"| {cls} | {caught}/{len(bad)} | - |")
    good = [r for r in data if not r["bad"]]
    passed = sum(1 for r in good if checks.scan(r["kind"], r["text"]) == [])
    lines.append(f"| control | - | {passed}/{len(good)} |")
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print("evaluate: unexpected argument: " + sys.argv[1], file=sys.stderr)
        sys.exit(2)
    print(results())
