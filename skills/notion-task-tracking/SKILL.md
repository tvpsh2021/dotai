---
name: notion-task-tracking
description: Track work in a project's Notion Tasks database. Use when the current project's AGENTS.md lists Notion IDs and you are about to start implementation work, finish it, record commits, change a task's status, or create or edit Notion tasks for the project. Not for questions, reviews, or read-only investigation.
---

# Notion Task Tracking

Projects that are tracked in Notion list their Notion IDs (project page, Tasks database, Tasks data source) in the project's AGENTS.md. The rules below apply to every such project; the project file only adds project-specific rules, which take precedence. Projects without Notion IDs in their AGENTS.md are not tracked in Notion; do not use this skill there.

Every project is created from the shared template page `429b19b7-d7ba-80a4-bf89-c27bf66b9c03` (Project contents), so all task databases share the same schema and page template. When a project's data source differs from what is described here, follow the data source and tell me about the drift.

## IDs

- Always reference Notion entities by the IDs listed in the project's AGENTS.md, never by title. Titles may be renamed at any time.
- If an ID stops resolving, stop and ask me instead of searching by title and guessing.
- The project page is a row in a shared Project Board with other projects. Only change its `Status` when I ask, and do not touch other rows of that board.

## Task schema

Fetch the data source for the current schema before writing. At the time of writing it has:

- `Project name` (title): the task title
- `Status`: `Not started` | `In progress` | `Verifying` | `Done`
- `Type`: `New Feature` | `Optimize` | `Bug`
- `Priority`: `🔺` | `🔻`, optional
- `Start date`, `End date` (date)

Status meanings:

- `Not started`: backlog. Follow-ups and deferred work live here as separate tasks.
- `In progress`: implementation is ongoing.
- `Verifying`: implementation is done and waiting for my verification.
- `Done`: every acceptance criterion holds and every `Verification` step is checked off.

## Task page sections

Create tasks from the data source's `default_page_template`. Keep its sections in this order:

- `Description`: goal, scope, and what the task deliberately does not do. Record significant decisions in the repo under `docs/` and link to them here instead of writing them only in Notion.
- `Acceptance criteria`: 2 to 5 criteria; the task is done when all of them hold. Propose them when creating the task and confirm them with me.
- `Action items`: implementation steps as a to-do list. No backlog items and no verification steps.
- `Verification`: verification steps with expected results as a to-do list. You write them and check off the ones you verified yourself; steps that need manual verification are checked off by me, or by you once I report them as verified.
- `Commits`: one line per commit, formatted as ``- `<short hash>` <one-line summary>``. Skip pure docs or design-sync commits.

Tasks created with an older layout keep it until they are reorganized.

## When to create a task

- Every piece of implementation work needs a matching task. Questions, reviews, and read-only investigation do not.
- Keep a task small enough that its acceptance criteria fit in 2 to 5 items.
- When you find work that does not belong to the current task, create a separate `Not started` task and tell me. Do not fold it into the current task.
- Work belongs to the current task only if it is needed to meet the task's acceptance criteria. Anything else is separate, even when it touches the same files or is small. For example, while adding function B you notice, or I ask you to "also fix", a bug in function A: if B does not depend on that fix, it is a separate `Bug` task. Other typical cases are refactors of untouched code, unrelated cleanups, and follow-up improvements.

## Workflow

1. Before starting work, find the related task in the project's data source. If none exists, create one with `Description`, `Acceptance criteria`, planned `Action items`, and `Verification`. Set `Status` to `In progress`, set `Type`, and fill in `Start date`.
2. While working, check off action items as they are completed. Add new action items only if they serve the existing acceptance criteria.
3. Record each commit under `Commits` as soon as I say it is made, even while the task is still in progress. Look up hashes yourself with read-only git commands (for example `git log --format='%h %s'`).
4. When implementation is finished, make sure `Verification` is complete, check off the steps you verified yourself, set `Status` to `Verifying`, and tell me which steps need my manual verification. If no manual verification is needed, say so in `Verification`.
5. When every acceptance criterion holds and every `Verification` step is checked off (including the ones I report as verified), set `Status` to `Done` and fill in `End date`. Leave it `Verifying` while any step is pending.
6. Edit task pages with targeted updates (search and replace, or insert). Never replace a whole page's content, so edits made by me or other agents are not overwritten.
7. Write Notion content in Traditional Chinese (Taiwan), consistent with existing tasks. Never put credentials or secrets in Notion.
