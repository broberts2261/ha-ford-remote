#!/usr/bin/env python3
"""Bring marq24/ha-fordpass releases into Ford Remote. Needs git and PyYAML.

  upstream.py status       show the merged release and the newest upstream release
  upstream.py merge TAG    three-way merge TAG into the working tree (nothing is committed)
  upstream.py risk TAG     list security-relevant lines TAG adds since the merged release

Exit codes: 0 fine, 1 error, 2 merge conflicts, 3 lines to review.
"""
import json, re, subprocess, sys, tempfile
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
OURS = ROOT / "custom_components" / "ford_remote"
VERSION = ROOT / "tools" / "UPSTREAM_VERSION"
URL = "https://github.com/marq24/ha-fordpass"
SRC = "custom_components/fordpass"
TAG = re.compile(r"^\d{4}\.\d{1,2}\.\d+$")
RISK = re.compile(
    r"https?://|wss?://|\b(eval|exec|compile|__import__|importlib|pickle|marshal|subprocess|popen|ctypes|socket)\b"
    r"|os\.(system|remove|unlink|chmod|exec\w*|spawn\w*)|shutil|b64decode|verify_ssl|ssl\s*=|open\(|requirements"
    r"|auth-token|authorization|refresh_token|access_token|write_command|unlock|remote_?start", re.I)

def run(*cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw).stdout

def key(tag): return tuple(int(x) for x in tag.split("."))

def newest():
    tags = [l.rsplit("/", 1)[-1] for l in run("git", "ls-remote", "--tags", "--refs", URL, cwd="/").splitlines()]
    return max((t for t in tags if TAG.match(t)), key=key)

def fetch(tag, into):
    if not TAG.match(tag): sys.exit(f"not a release tag: {tag}")
    run("git", "-c", "advice.detachedHead=false", "clone", "-q", "--depth", "1", "--branch", tag, URL, str(into), cwd="/")
    return into / SRC

def transform(name, text):
    """Apply the Ford Remote rename, so only real upstream changes show up in the merge."""
    text = text.replace("\r\n", "\n")
    if name.endswith(".py"):
        text = re.sub(r'(?<=[."])fordpass_(?=\{|uid_|did_)', "ford_remote_", text)
        text = (text.replace('"fordpass-data"', '"ford-remote-data"').replace('_name}_fordpass"', '_name}_ford_remote"')
                .replace('"integration_name": "fordpass"', '"integration_name": "ford_remote"'))
    if name == "const.py":
        text = text.replace('DOMAIN: Final = "fordpass"', 'DOMAIN: Final = "ford_remote"')
        text = text.replace(URL + "/issues", "https://github.com/broberts2261/ha-ford-remote/issues")
        text = re.sub(r'(NAME: Final = )"[^"]*"', r'\1"Ford Remote"', text)
    if name == "fordpass_bridge.py":
        text = re.sub(r' +if os\.path\.isfile\("/tmp/\w+\.txt"\):\n +os\.remove\("/tmp/\w+\.txt"\)\n', "", text)
    if name == "services.yaml":
        data = yaml.safe_load(text)
        for service, body in data.items():
            if service != "reload":
                body.setdefault("fields", {})["vin"] = {"name": "VIN", "description": "Only needed if you have more than one vehicle", "required": False, "selector": {"text": {}}}
        text = yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=200)
        text = text.replace("Fordpass Integration", "Ford Remote integration").replace("FordPass Integration", "Ford Remote integration")
    if name == "manifest.json":
        ours = json.loads((OURS / name).read_text(encoding="utf-8"))
        theirs = json.loads(text)
        for field in ("requirements", "dependencies", "after_dependencies", "iot_class", "config_flow", "integration_type"):
            if field in theirs: ours[field] = theirs[field]
        text = json.dumps(ours, indent=2)
    return text

def files(base):
    return {str(p.relative_to(base)): p for p in base.rglob("*")
            if p.is_file() and p.suffix in (".py", ".json", ".yaml") and "brand" not in p.parts}

def merge(tag):
    base_tag = VERSION.read_text().strip()
    conflicts, changed = [], []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        old, new = files(fetch(base_tag, tmp / "old")), files(fetch(tag, tmp / "new"))
        for name in sorted(old.keys() | new.keys()):
            mine = OURS / name
            before = transform(name, old[name].read_text(encoding="utf-8")) if name in old else None
            after = transform(name, new[name].read_text(encoding="utf-8")) if name in new else None
            if before == after: continue
            changed.append(name)
            if after is None:
                if mine.exists() and mine.read_text(encoding="utf-8").replace("\r\n", "\n") == before: mine.unlink()
                elif mine.exists(): conflicts.append(f"{name} (removed upstream, changed here)")
                continue
            if before is None or not mine.exists():
                if mine.exists() or before is not None: conflicts.append(f"{name} (added or removed on both sides)")
                else: mine.parent.mkdir(parents=True, exist_ok=True); mine.write_text(after, encoding="utf-8")
                continue
            if name == "manifest.json": mine.write_text(after, encoding="utf-8"); continue
            parts = []
            for label, text in (("ours", mine.read_text(encoding="utf-8").replace("\r\n", "\n")), ("base", before), ("theirs", after)):
                part = tmp / label; part.write_text(text, encoding="utf-8"); parts.append(str(part))
            res = subprocess.run(["git", "merge-file", "-p", "-L", "ford_remote", "-L", base_tag, "-L", tag, *parts], capture_output=True, text=True)
            if res.returncode < 0 or res.returncode > 127: sys.exit(res.stderr)
            mine.write_text(res.stdout, encoding="utf-8")
            if res.returncode: conflicts.append(f"{name} ({res.returncode})")
        for p in (tmp / "new" / SRC).rglob("*"):
            if p.is_file() and "brand" not in p.parts and p.suffix not in (".py", ".json", ".yaml"): print("not copied:", p.name)
    if not conflicts: VERSION.write_text(tag + "\n")
    print("changed upstream:", ", ".join(changed) or "nothing")
    print("conflicts:", ", ".join(conflicts) or "none")
    return 2 if conflicts else 0

def risk(tag):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp); fetch(VERSION.read_text().strip(), tmp / "old"); fetch(tag, tmp / "new")
        diff = subprocess.run(["git", "diff", "--no-index", "--unified=0", "old/" + SRC, "new/" + SRC], cwd=tmp, capture_output=True, text=True).stdout
    current, hits = "", 0
    for line in diff.splitlines():
        if line.startswith("+++ "): current = line[4:].rsplit("/", 1)[-1]
        elif line[:1] in "+-" and not line.startswith("--- ") and RISK.search(line): hits += 1; print(f"{current}: {line[:240]}")
    print(f"{hits} lines to review")
    return 3 if hits else 0

if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["status"]:
        have, latest = VERSION.read_text().strip(), newest()
        print(f"merged {have}, newest {latest}:", "update available" if key(latest) > key(have) else "up to date")
    elif len(args) == 2 and args[0] in ("merge", "risk"): sys.exit({"merge": merge, "risk": risk}[args[0]](args[1]))
    else: sys.exit(__doc__)
