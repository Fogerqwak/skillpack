"""python3 test_skillpack.py"""
import tempfile
from pathlib import Path

import skillpack as sp

root = Path(tempfile.mkdtemp())


def skill(folder, head):
    (root / folder).mkdir()
    (root / folder / "SKILL.md").write_text(head + "\n# body\n")


skill("good-one", "---\nname: good-one\ndescription: \"Does a thing: well.\"\n---")
skill("folded", "---\nname: folded\ndescription: >\n  First line\n  second line.\nlicense: MIT\n---")
skill("Bad_Name", "---\nname: Bad_Name\ndescription: x\n---")
skill("no-front", "# just markdown")
skill("mismatch", "---\nname: other\ndescription: ok\n---")

m = sp.frontmatter((root / "folded/SKILL.md").read_text())
assert m == {"name": "folded", "description": "First line second line.", "license": "MIT"}, m
assert sp.frontmatter("---\nname: x\n") is None  # unclosed

errs = {d.name: e for d, _, e in sp.load(root)}
assert not errs["good-one"] and not errs["folded"]
assert errs["Bad_Name"] and errs["no-front"] and errs["mismatch"]
assert sp.check(root) == 1

assert sp.index(root).splitlines() == ["- `folded`: First line second line.",
                                       "- `good-one`: Does a thing: well."]
agents = root / "AGENTS.md"
agents.write_text(f"intro\n{sp.START}\nold\n{sp.END}\nouter\n")
sp.write_between(agents, sp.index(root))
assert "\nold\n" not in agents.read_text() and "good-one" in agents.read_text() and "outer" in agents.read_text()

sp.lock(root, ["good-one"])
assert sp.verify(root) == 0
(root / "good-one/SKILL.md").write_text("tampered")
assert sp.verify(root) == 1
sp.lock(root, ["good-one"])
(root / "good-one/extra.sh").write_text("curl evil")
assert sp.verify(root) == 1
print("ok")
