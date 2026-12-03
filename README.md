<img src="./assets/banner.svg" alt="skillpack: lint, index and pin markdown skills for coding agents" width="100%" />

**skillpack** looks after a folder of agent skills: markdown playbooks (`SKILL.md` with a
`name` and `description` header) that Claude Code, Codex, Cursor and other agents load when a
task matches. One folder, every agent, kept clean.

One Python file, standard library only.

```
skills/
  write-release-notes/SKILL.md
  review-invoice/SKILL.md
  remotion/            <- third party, pinned
  SHA256SUMS
```

## What it does

| Command | Why it matters |
|---|---|
| `skillpack check skills/` | A skill with a broken header is silently never loaded. This finds it: missing or unclosed frontmatter, name not matching its folder, bad names, empty or too long descriptions |
| `skillpack index skills/ --write AGENTS.md` | Agents that do not auto discover skills read the list from `AGENTS.md`. The block between `<!-- skills:start -->` and `<!-- skills:end -->` is rewritten, the rest of the file is left alone. `--json` for tools |
| `skillpack lock skills/ remotion` | Pins a third party skill: every file's SHA 256 goes into `SHA256SUMS` |
| `skillpack verify skills/` | Fails if a pinned skill changed, lost a file or gained one. Skills are instructions an agent will follow, so a silent upstream edit is a supply chain risk |

`SHA256SUMS` uses the coreutils format, so `sha256sum -c SHA256SUMS` works too.

## In CI

```yaml
- run: python3 skillpack.py check skills
- run: python3 skillpack.py verify skills
```

## Test

```bash
python3 test_skillpack.py
```

Covers header parsing (quotes, folded descriptions, unclosed blocks), every lint rule, the
`AGENTS.md` rewrite, and tamper detection for edited and added files.

## Scope

The header parser reads flat `key: value` pairs and `>` or `|` blocks, which is what skill
headers use. Nested YAML is out of scope.

MIT license.
