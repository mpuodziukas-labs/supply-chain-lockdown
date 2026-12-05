"""Supply-chain checks for npm, CI and pip text. Each returns a list of findings 'class: detail'; empty means GREEN."""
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


PIP_HASH = re.compile(r"(?<!\S)--hash=sha256:[0-9a-f]{64}(?!\S)")
PIP_ANY_HASH = re.compile(r"(?<!\S)--hash=\S*")
PIP_COMMENT = re.compile(r"(^|\s)#.*$")
PIP_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*(\[[A-Za-z0-9,._ -]*\])?\s*(.*)$")
PIP_EXACT = re.compile(r"^==\s*[^\s,*;]+$")
PIP_ARCHIVE = re.compile(r"^(git|hg|svn|bzr)\+|^file:|\.(whl|tar\.gz|tgz|zip)$", re.I)
PIP_INSTALL = re.compile(r"\bpip3?\s+install\b")
PIP_DEFAULT_INDEX = "https://pypi.org/simple"
PIP_VALUE_FLAGS = ("-r", "--requirement", "-c", "--constraint", "-i", "--index-url", "--extra-index-url",
                   "-f", "--find-links", "-t", "--target", "--prefix", "--root", "--src")


def _pip_lines(text):
    out, buf = [], ""
    for raw in re.split(r"\r\n|\r|\n", text.lstrip("﻿")):
        buf += raw
        if raw.endswith("\\") and not raw.lstrip().startswith("#"):
            buf = buf[:-1] + " "
            continue
        line = PIP_COMMENT.sub("", buf).strip()
        buf = ""
        if line:
            out.append(line)
    line = PIP_COMMENT.sub("", buf).strip()
    return out + [line] if line else out


def _pip_url(spec):
    return "://" in spec or bool(PIP_ARCHIVE.search(spec))


def _pip_index(tokens):
    out = []
    for i, tok in enumerate(tokens):
        if tok in ("--index-url", "--extra-index-url", "-i"):
            val = tokens[i + 1] if i + 1 < len(tokens) else ""
        elif tok.startswith(("--index-url=", "--extra-index-url=")):
            val = tok.partition("=")[2]
        else:
            continue
        if val.strip("'\"").rstrip("/").lower() != PIP_DEFAULT_INDEX:
            out.append(f"pip-index-override: {tok.partition('=')[0]} points at '{val[:60]}', not the default index")
    return out


def _pip_req(line, hash_mode):
    hashed = bool(PIP_HASH.search(line))
    spec = PIP_ANY_HASH.sub("", line).split(";")[0].strip()
    spec = re.sub(r"^(-e|--editable)\s+", "", spec)
    if _pip_url(spec):
        return [] if hashed else [f"pip-url-install: '{spec[:60]}' installs from a URL, VCS or archive with no hash"]
    m = PIP_NAME.match(spec)
    if not (m and PIP_EXACT.match(m.group(2))):
        return [f"pip-unpinned: '{spec[:60]}' has no exact == version"]
    if hash_mode and not hashed:
        return [f"pip-no-hash: '{spec[:60]}' has no sha256 hash"]
    return []


def requirements(text):
    lines = _pip_lines(text)
    if not lines:
        return ["malformed: requirements file has no requirement lines"]
    hash_mode = any(PIP_HASH.search(l) or l.split()[0] == "--require-hashes" for l in lines)
    out = []
    for line in lines:
        if line.startswith("-") and not line.startswith(("-e ", "--editable ")):
            out += _pip_index(line.split())
        else:
            out += _pip_req(line, hash_mode)
    return out


def pip_cmd(text):
    out = []
    for line in _pip_lines(text):
        for seg in re.split(r"&&|\|\||;|\|", line):
            m = PIP_INSTALL.search(seg)
            if not m:
                continue
            toks = seg[m.end():].split()
            out += _pip_index(toks)
            wants_file = any(t in ("-r", "--requirement") or t.startswith("--requirement=")
                             or (t.startswith("-r") and not t.startswith("--")) for t in toks)
            if wants_file and "--require-hashes" not in toks:
                out.append("pip-cmd-no-require-hashes: pip install -r runs without --require-hashes")
            hashed = bool(PIP_HASH.search(seg))
            for i, t in enumerate(toks):
                t = t.strip("'\"")
                if t.startswith("-") or (i and toks[i - 1] in PIP_VALUE_FLAGS):
                    continue
                if _pip_url(t) and not hashed:
                    out.append(f"pip-url-install: '{t[:60]}' installs from a URL, VCS or archive with no hash")
    return out


CHECKS = {"package.json": package_json, "lockfile": lockfile, "npmrc": npmrc, "ci": ci,
          "requirements": requirements, "pip-cmd": pip_cmd, "shell": _index}


def scan(kind, text):
    fn = CHECKS.get(kind)
    if fn is None:
        return [f"malformed: unknown manifest kind '{kind}'"]
    return fn(text)
