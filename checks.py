"""Six supply-chain checks. Each returns a list of findings 'class: detail'; empty means GREEN."""
import json
import re

PIN = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$")
HOOKS = ("preinstall", "install", "postinstall")
SHA = re.compile(r"^[0-9a-f]{40}$")
INDEX_FLAG = re.compile(r"(--index-url|--extra-index-url|--find-links|--trusted-host|--registry)\b|(?<![\w-])-i\s")
DEP_KEYS = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")


def _json(text):
    try:
        data = json.loads(text)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def package_json(text):
    data = _json(text)
    if data is None:
        return ["malformed: package.json is not a JSON object"]
    out = []
    for key in DEP_KEYS:
        for name, spec in (data.get(key) or {}).items():
            if not (isinstance(spec, str) and PIN.match(spec)):
                out.append(f"range: {name} is '{spec}', not an exact version")
    for hook in HOOKS:
        if hook in (data.get("scripts") or {}):
            out.append(f"install-script: manifest defines {hook}")
    return out


def lockfile(text):
    data = _json(text)
    if data is None or not isinstance(data.get("packages"), dict):
        return ["malformed: lockfile has no packages table"]
    out = []
    for path, entry in data["packages"].items():
        if path == "" or (isinstance(entry, dict) and entry.get("link")):
            continue
        if not (isinstance(entry, dict) and str(entry.get("integrity", "")).startswith("sha")):
            out.append(f"integrity: {path} has no integrity hash")
    return out


def npmrc(text):
    for line in text.splitlines():
        key, _, val = line.partition("=")
        if key.strip() == "ignore-scripts" and val.strip().lower() == "true":
            return []
    return ["ignore-scripts: package config does not set ignore-scripts=true"]


def _index(text):
    return [f"index-override: '{m.group(0).strip()}' redirects the package index"
            for m in INDEX_FLAG.finditer(text)]


def ci(text):
    out = []
    for m in re.finditer(r"uses:\s*(\S+)", text):
        ref = m.group(1)
        if ref.startswith(("./", "docker://")):
            continue
        _, _, pin = ref.partition("@")
        if not SHA.match(pin):
            out.append(f"ci-pin: {ref} is not pinned to a 40-hex commit")
    return out + _index(text)


CHECKS = {"package.json": package_json, "lockfile": lockfile, "npmrc": npmrc, "ci": ci, "shell": _index}


def scan(kind, text):
    fn = CHECKS.get(kind)
    if fn is None:
        return [f"malformed: unknown manifest kind '{kind}'"]
    return fn(text)
