# dotai

Personal AI tool configuration and rules, managed from a single source of truth.

## Overview

All AI rule definitions live in `~/.codex/AGENTS.md`. Each AI tool is configured
to load this file using its native mechanism, keeping rules consistent across tools.

## File Structure

```
~/.codex/
  AGENTS.md                         # source of truth for all AI rules

~/.gemini/
  AGENTS.md -> ~/.codex/AGENTS.md   # symlink

~/.cursor/
  hooks.json
  hooks/
    load-agents-rules.sh

~/.codex/skills/
  notion-task-tracking/SKILL.md     # Notion task tracking rules

~/.claude/
  CLAUDE.md                         # references AGENTS.md via @import
  skills/
    notion-task-tracking -> ~/.codex/skills/notion-task-tracking  # symlink
  settings.json                     # registers the SessionEnd hook
  hooks/
    obsidian-session-log.py         # optional: logs sessions to Obsidian
```

## Supported Tools

### Codex

Reads `~/.codex/AGENTS.md` natively. No additional setup required.

### Antigravity CLI

A symlink points `~/.gemini/AGENTS.md` to the source file:

```bash
ln -s ~/.codex/AGENTS.md ~/.gemini/AGENTS.md
```

### Cursor

Uses a session hook to inject the file as additional context on session start.

Copy `.cursor/hooks.json` to `~/.cursor/hooks.json` and `.cursor/hooks/` to `~/.cursor/hooks/`:

```bash
cp .cursor/hooks.json ~/.cursor/hooks.json
mkdir -p ~/.cursor/hooks
cp -r .cursor/hooks/. ~/.cursor/hooks/
chmod +x ~/.cursor/hooks/load-agents-rules.sh
```

### Claude Code

Add the following line to `~/.claude/CLAUDE.md`:

```
@~/.codex/AGENTS.md
```

#### Obsidian session log (optional)

A `SessionEnd` hook writes one note per Claude Code session to an Obsidian vault,
at `<vault>/<folder>/<project>/<yyyymmdd>-<session_id>.md`. The note includes a
`claude --resume` command for picking the session back up. On later runs the hook
updates only the frontmatter keys it manages and keeps any keys or body text you
added. It also creates a `sessions.base` file in the notes folder if one does not
already exist. Sessions that ended without a prompt are skipped. Requires `python3`.

Copy the script:

```bash
mkdir -p ~/.claude/hooks
cp .claude/hooks/obsidian-session-log.py ~/.claude/hooks/
```

Edit the constants at the top of `~/.claude/hooks/obsidian-session-log.py` to
match your vault:

- `OBSIDIAN_VAULT_PATH`: path to the Obsidian vault (default
  `~/Documents/Obsidian Vault`)
- `NOTES_FOLDER`: folder inside the vault that holds session notes (default
  `claude-maintained`)

Register the hook in `~/.claude/settings.json`, merging into any existing `hooks`
block:

```json
{
  "hooks": {
    "SessionEnd": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 ~/.claude/hooks/obsidian-session-log.py",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

## Skills

Shared skills live in `skills/`. Codex reads them from `~/.codex/skills/`, and
Claude Code reads them through a symlink in `~/.claude/skills/`.

- `notion-task-tracking`: how to keep a project's Notion Tasks database in sync
  with the code. A project opts in by listing its Notion IDs in its own
  AGENTS.md.

```bash
mkdir -p ~/.codex/skills ~/.claude/skills
cp -R skills/notion-task-tracking ~/.codex/skills/
ln -s ~/.codex/skills/notion-task-tracking ~/.claude/skills/notion-task-tracking
```

## Setup (all at once)

```bash
# Clone
git clone https://github.com/tvpsh2021/dotai.git ~/repos/dotai

# AGENTS.md
cp ~/repos/dotai/AGENTS.md ~/.codex/AGENTS.md

# Skills
mkdir -p ~/.codex/skills ~/.claude/skills
cp -R ~/repos/dotai/skills/notion-task-tracking ~/.codex/skills/
ln -s ~/.codex/skills/notion-task-tracking ~/.claude/skills/notion-task-tracking

# Antigravity CLI symlink
ln -s ~/.codex/AGENTS.md ~/.gemini/AGENTS.md

# Cursor
cp ~/repos/dotai/.cursor/hooks.json ~/.cursor/hooks.json
mkdir -p ~/.cursor/hooks
cp -r ~/repos/dotai/.cursor/hooks/. ~/.cursor/hooks/
chmod +x ~/.cursor/hooks/load-agents-rules.sh

# Claude Code — add this line to ~/.claude/CLAUDE.md
echo '@~/.codex/AGENTS.md' >> ~/.claude/CLAUDE.md

# Claude Code Obsidian session log (optional; then edit the vault constants in
# the script and register the hook in ~/.claude/settings.json as shown above)
mkdir -p ~/.claude/hooks
cp ~/repos/dotai/.claude/hooks/obsidian-session-log.py ~/.claude/hooks/
```
