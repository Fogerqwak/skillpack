#!/usr/bin/env python3
"""skillpack: lint, index and pin a folder of agent skills (SKILL.md).

One folder of markdown skills that Claude Code, Codex, Cursor and others can share.
  skillpack check  DIR                 validate every DIR/*/SKILL.md
  skillpack index  DIR [--json] [--write FILE]
                                       skill list for AGENTS.md, between
                                       <!-- skills:start --> and <!-- skills:end -->
  skillpack lock   DIR SKILL [...]     pin third party skills in DIR/SHA256SUMS
  skillpack verify DIR                 fail if a pinned file changed
Standard library only.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
START, END = "<!-- skills:start -->", "<!-- skills:end -->"


def frontmatter(text):
    """Parse the `---` block. Handles `key: value`, quotes and `>` / `|` blocks."""
    # ponytail: not a full YAML parser, swap in PyYAML if skills need nested keys
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    meta, key, block = {}, None, []
    for ln in lines[1:]:
        if ln.strip() == "---":
            break
        if key and (ln.startswith((" ", "\t")) or not ln.strip()):
            block.append(ln.strip())
            continue
        if key:
            meta[key], key = " ".join(b for b in block if b), None
        k, sep, v = ln.partition(":")
        if not sep:
            continue
        k, v = k.strip(), v.strip()
        if v in (">", "|", ">-", "|-"):
            key, block = k, []
        else:
            meta[k] = v[1:-1] if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'" else v
    else:
        return None  # no closing ---
    if key:
        meta[key] = " ".join(b for b in block if b)
    return meta


def load(root):
    """[(folder, meta or None, errors)] for every skill folder."""
    out = []
    for d in sorted(p for p in Path(root).iterdir() if p.is_dir() and not p.name.startswith(".")):
        f = d / "SKILL.md"
        if not f.exists():
            continue
        meta = frontmatter(f.read_text(encoding="utf-8"))
        errs = []
        if meta is None:
            errs.append("missing or unclosed --- frontmatter")
        else:
            name, desc = meta.get("name", ""), meta.get("description", "")
            if name != d.name:
                errs.append(f"name '{name}' must match folder '{d.name}'")
            if not NAME.match(name) or len(name) > 64:
                errs.append("name must be lowercase kebab case, at most 64 chars")
            if not desc:
                errs.append("description is empty")
            elif len(desc) > 1024:
                errs.append(f"description is {len(desc)} chars, limit 1024")
        out.append((d, meta, errs))
    return out


def check(root):
    bad = 0
    skills = load(root)
    for d, _, errs in skills:
        for e in errs:
            print(f"{d.name}/SKILL.md: {e}")
            bad += 1
    print(f"{len(skills)} skills, {bad} problems", file=sys.stderr)
    return 1 if bad else 0


def index(root, as_json=False):
    rows = [{"name": m["name"], "description": m["description"], "path": f"{d.name}/SKILL.md"}
            for d, m, errs in load(root) if not errs]
    if as_json:
        return json.dumps(rows, indent=2, ensure_ascii=False)
    return "\n".join(f"- `{r['name']}`: {r['description']}" for r in rows)


def write_between(path, block):
    text = Path(path).read_text(encoding="utf-8")
    if START not in text or END not in text:
        sys.exit(f"skillpack: add {START} and {END} to {path} first")
    head, rest = text.split(START, 1)
    tail = rest.split(END, 1)[1]
    Path(path).write_text(f"{head}{START}\n{block}\n{END}{tail}", encoding="utf-8")


def files(root, skill):
    return sorted(p for p in (Path(root) / skill).rglob("*") if p.is_file())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read_sums(root):
    p = Path(root) / "SHA256SUMS"
    if not p.exists():
        return {}
    return {ln[66:]: ln[:64] for ln in p.read_text().splitlines() if ln.strip()}


def lock(root, skills):
    sums = read_sums(root)
    for s in skills:
        sums = {k: v for k, v in sums.items() if not k.startswith(f"{s}/")}
        for p in files(root, s):
            sums[p.relative_to(root).as_posix()] = sha(p)
    # same format as coreutils, so `sha256sum -c SHA256SUMS` works too
    (Path(root) / "SHA256SUMS").write_text("".join(f"{h}  {k}\n" for k, h in sorted(sums.items())))


def verify(root):
    sums, bad = read_sums(root), 0
    pinned = {k.split("/", 1)[0] for k in sums}
    for k, h in sums.items():
        p = Path(root) / k
        if not p.exists() or sha(p) != h:
            print(f"changed or missing: {k}")
            bad += 1
    for s in pinned:  # a file added to a pinned skill is a change too
        for p in files(root, s):
            if p.relative_to(root).as_posix() not in sums:
                print(f"not pinned: {p.relative_to(root).as_posix()}")
                bad += 1
    print(f"{len(pinned)} pinned skills, {bad} problems", file=sys.stderr)
    return 1 if bad else 0


def main(argv):
    if len(argv) < 2 or argv[0] not in ("check", "index", "lock", "verify"):
        sys.exit(__doc__)
    cmd, root = argv[0], Path(argv[1])
    if cmd == "check":
        return check(root)
    if cmd == "verify":
        return verify(root)
    if cmd == "lock":
        lock(root, argv[2:])
        return 0
    block = index(root, "--json" in argv)
    if "--write" in argv:
        write_between(argv[argv.index("--write") + 1], block)
    else:
        print(block)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
