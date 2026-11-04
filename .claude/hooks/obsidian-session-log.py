#!/usr/bin/env python3
"""SessionEnd hook: upsert one Obsidian note per Claude Code session.

Notes live at <vault>/<notes folder>/<project>/<yyyymmdd>-<session_id>.md.
The date prefix is the creation date; later runs find the note by session id
and update only the managed frontmatter keys, keeping user-added keys and body.

Edit OBSIDIAN_VAULT_PATH and NOTES_FOLDER below to match your setup.
"""
import glob
import json
import os
import shlex
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime

OBSIDIAN_VAULT_PATH = "~/Documents/Obsidian Vault"
NOTES_FOLDER = "claude-maintained"
BASE_FILENAME = "sessions.base"
NOTES_ROOT = os.path.join(os.path.expanduser(OBSIDIAN_VAULT_PATH), NOTES_FOLDER)

TEXT_MAX = 80
# Prompts shorter than this ("ok", "thanks") say little about where work left off.
LAST_PROMPT_MIN = 6
TIME_FORMAT = "%Y-%m-%dT%H:%M"
UNQUOTED_KEYS = ("session", "created", "updated")

# Columns and sort order of the generated Bases table.
BASE_COLUMNS = (
    "project", "created", "updated", "summary", "last_prompt", "model", "effort", "resume",
    "session",
)
BASE_SORT = (("project", "ASC"), ("updated", "DESC"))


@dataclass
class Transcript:
    first_cwd: str = ""
    custom_title: str = ""
    ai_title: str = ""
    # From last-prompt entries when the log has them, otherwise human user messages.
    prompts: list = field(default_factory=list)
    # From the last main-thread assistant reply.
    model: str = ""
    effort: str = ""


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(
            p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text"
        )
    return ""


def scan_transcript(path):
    info = Transcript()
    last_prompts, human_prompts = [], []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            kind = entry.get("type")
            if not info.first_cwd and entry.get("cwd"):
                info.first_cwd = entry["cwd"]
            if kind == "custom-title":
                info.custom_title = entry.get("customTitle") or entry.get("title") or info.custom_title
            elif kind == "ai-title":
                info.ai_title = entry.get("aiTitle") or info.ai_title
            elif kind == "assistant" and not entry.get("isSidechain"):
                # Subagent replies are sidechains and may use another model.
                model = (entry.get("message") or {}).get("model") or ""
                # Skip placeholders such as "<synthetic>" on locally generated messages.
                if model and not model.startswith("<"):
                    info.model = model
                    info.effort = entry.get("effort") or ""
            elif kind == "last-prompt":
                text = (entry.get("lastPrompt") or "").strip()
                if text and (not last_prompts or last_prompts[-1] != text):
                    last_prompts.append(text)
            elif kind == "user":
                if (entry.get("origin") or {}).get("kind") not in (None, "human"):
                    continue
                text = text_of((entry.get("message") or {}).get("content")).strip()
                # Skip tool results and injected command/system wrappers.
                if text and not text.startswith("<"):
                    human_prompts.append(text)
    info.prompts = last_prompts or human_prompts
    return info


def one_line(text):
    text = " ".join(text.split())
    return text if len(text) <= TEXT_MAX else text[: TEXT_MAX - 1] + "…"


def pick_last_prompt(prompts):
    """Most recent prompt long enough to be informative, else the most recent one."""
    for text in reversed(prompts):
        if len(one_line(text)) >= LAST_PROMPT_MIN:
            return text
    return prompts[-1] if prompts else ""


def yaml_str(value):
    # JSON strings are valid YAML double-quoted scalars.
    return json.dumps(value, ensure_ascii=False)


def split_note(raw):
    """Split a note into (frontmatter lines, body)."""
    if raw.startswith("---\n"):
        end = raw.find("\n---\n", 4)
        if end != -1:
            return raw[4:end].split("\n"), raw[end + 5 :]
    return [], raw


def frontmatter_value(lines, key):
    for line in lines:
        if line.startswith(f"{key}:"):
            return line.split(":", 1)[1].strip()
    return None


def without_keys(lines, keys):
    """Drop top-level keys (and their indented continuation lines) from frontmatter."""
    kept, skipping = [], False
    for line in lines:
        if line and not line[0].isspace() and ":" in line:
            skipping = line.split(":", 1)[0].strip() in keys
        if not skipping and line.strip():
            kept.append(line)
    return kept


def atomic_write(path, content):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(content)
    os.replace(tmp, path)


def find_note(session_id):
    matches = glob.glob(os.path.join(NOTES_ROOT, "*", f"*-{session_id}.md"))
    return matches[0] if matches else None


def project_name(cwd):
    return os.path.basename(cwd.rstrip("/")) or "root"


def managed_fields(session_id, info, cwd, created, now):
    """Frontmatter owned by this hook, in display order."""
    summary = info.custom_title or info.ai_title or (info.prompts[0] if info.prompts else "")
    return {
        "project": project_name(cwd),
        "cwd": cwd,
        "session": session_id,
        "created": created or now.strftime(TIME_FORMAT),
        "updated": now.strftime(TIME_FORMAT),
        "summary": one_line(summary),
        "last_prompt": one_line(pick_last_prompt(info.prompts)),
        "model": info.model,
        "effort": info.effort,
        "resume": f"cd {shlex.quote(cwd)} && claude --resume {session_id}",
    }


def render_field(key, value):
    # Unquoted so Obsidian keeps treating these as plain text and datetimes.
    return f"{key}: {value if key in UNQUOTED_KEYS else yaml_str(value)}"


def base_file():
    columns = "\n".join(f"      - {c}" for c in BASE_COLUMNS)
    sort = "\n".join(
        f"      - property: {prop}\n        direction: {direction}" for prop, direction in BASE_SORT
    )
    return f"""filters:
  and:
    - file.inFolder({yaml_str(NOTES_FOLDER)})
    - file.ext == "md"
views:
  - type: table
    name: Sessions
    order:
{columns}
    sort:
{sort}
"""


def main():
    payload = json.load(sys.stdin)
    session_id = payload["session_id"]
    transcript = payload.get("transcript_path")
    if not transcript or not os.path.exists(transcript):
        return

    info = scan_transcript(transcript)
    if not info.prompts and not info.custom_title:
        return  # Opened and closed without a conversation; nothing worth logging.

    # Resume must run from the directory the session was started in.
    cwd = info.first_cwd or payload.get("cwd") or os.getcwd()
    now = datetime.now()

    path = find_note(session_id)
    if path:
        with open(path, encoding="utf-8") as f:
            front, body = split_note(f.read())
    else:
        path = os.path.join(NOTES_ROOT, project_name(cwd), f"{now:%Y%m%d}-{session_id}.md")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        front, body = [], ""

    fields = managed_fields(session_id, info, cwd, frontmatter_value(front, "created"), now)
    lines = [render_field(k, v) for k, v in fields.items()] + without_keys(front, fields)
    if not body.strip():
        body = f"\n```sh\n{fields['resume']}\n```\n"
    atomic_write(path, "---\n" + "\n".join(lines) + "\n---\n" + body)

    base_path = os.path.join(NOTES_ROOT, BASE_FILENAME)
    if not os.path.exists(base_path):
        atomic_write(base_path, base_file())


if __name__ == "__main__":
    main()
