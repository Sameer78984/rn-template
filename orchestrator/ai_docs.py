"""Two-tier `.ai/` documentation manager (`.ai/human/` protected authority + live `.ai/agent/`)."""

from __future__ import annotations

import re
from pathlib import Path

from . import ui


def _read_frontmatter_status(path: Path) -> str:
    if not path.exists():
        return "missing"
    head = path.read_text(encoding="utf-8")[:300]
    m = re.search(r"^status:\s*(.+)$", head, re.MULTILINE)
    return m.group(1).strip() if m else "unknown"


def get_ai_docs_status() -> dict[str, object]:
    human_dir = ui.ROOT / ".ai" / "human"
    agent_dir = ui.ROOT / ".ai" / "agent"
    return {
        "index_exists": (agent_dir / "INDEX.md").exists(),
        "handoff_exists": (agent_dir / "handoff.md").exists(),
        "human_rules_status": _read_frontmatter_status(human_dir / "rules.md"),
        "human_goals_status": _read_frontmatter_status(human_dir / "goals.md"),
        "human_decisions_status": _read_frontmatter_status(human_dir / "decisions.md"),
    }


def apply_ai_docs(mode: str, cfg: dict[str, object], dry_run: bool) -> list[str]:
    if mode == "keep":
        return []

    human_dir = ui.ROOT / ".ai" / "human"
    agent_dir = ui.ROOT / ".ai" / "agent"
    changed: list[str] = []

    name = str(cfg.get("name", "rn-template"))
    slug = str(cfg.get("slug", "rn-template"))
    package = str(cfg.get("package", "com.sameer.rntemplate"))
    pm = str(cfg.get("pm", "pnpm"))

    features_dir = ui.ROOT / "src" / "features"
    features = (
        sorted(d.name for d in features_dir.iterdir() if d.is_dir())
        if features_dir.exists()
        else []
    )
    features_str = ", ".join(f"`{f}/`" for f in features) if features else "`(none)`"

    def write_if_needed(path: Path, content: str, force: bool = False) -> None:
        if path.exists() and not force:
            return
        if not dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        changed.append(str(path.relative_to(ui.ROOT)))

    # Human docs — NEVER overwrite status: human-authored
    rules_path = human_dir / "rules.md"
    goals_path = human_dir / "goals.md"
    rules_status = _read_frontmatter_status(rules_path)
    goals_status = _read_frontmatter_status(goals_path)

    if mode == "bootstrap":
        if rules_status in ("missing", "unset"):
            draft_rules = f"""---
status: agent-draft
owner: human
priority: highest
---

# Project Rules & Constraints (Agent Draft — Review Recommended)

> Bootstrapped by `setup.py --ai-docs bootstrap`. Edit as needed and change `status: human-authored` to lock this file.

## Non-Negotiable Rules

- Keep changes minimal, typed (strict TypeScript), and scoped to the task.
- Always run `{pm} run type-check`, `{pm} run lint`, `{pm} run lint:translations`, and `{pm} run test` before handing off.
- Use Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`).
- Keep `.ai/agent/` synchronized 1:1 with meaningful codebase changes.

## Protected Areas

- `app.config.ts` / `env.ts` (`{name}` / `{package}`)
- `.github/workflows/`
- `src/lib/storage.tsx` (auto-switching Expo Go ↔ MMKV adapter)
"""
            write_if_needed(rules_path, draft_rules, force=True)

        if goals_status in ("missing", "unset"):
            draft_goals = f"""---
status: agent-draft
owner: human
priority: highest
---

# Product Goals & Non-Goals (Agent Draft — Review Recommended)

> Bootstrapped by `setup.py --ai-docs bootstrap`. Edit with your real product goals and change `status: human-authored`.

## Vision

- `{name}` (`{slug}`) — cross-platform React Native app built on Expo SDK 58.

## Current Priorities

1. Complete core feature modules and connect live API endpoints (`env.ts`).
2. Review and customize `.ai/human/rules.md` and `.ai/human/goals.md`.

## Non-Goals

- Do not eject or manually edit `android/` or `ios/` unless required.
"""
            write_if_needed(goals_path, draft_goals, force=True)

    # Agent docs — live 1:1 snapshot
    if mode in ("bootstrap", "reset"):
        handoff_content = f"""---
owner: agent
sync: 1:1 with codebase
---

# Session Handoff

## Current State

- **App**: `{name}` (`{slug}` · `{package}`)
- **Package manager**: `{pm}`
- **Features**: {features_str}
- **Storage**: Auto-detecting adapter (`src/lib/storage.tsx`: Expo Go `AsyncStorage` ↔ Native/Prod `react-native-mmkv`).

## Next Step for Incoming Agent

1. Check `.ai/human/rules.md` and `.ai/human/goals.md` (highest authority).
2. Read `.ai/agent/INDEX.md` and open only the files needed for your task.
"""
        write_if_needed(agent_dir / "handoff.md", handoff_content, force=True)

    elif mode == "init":
        if not (agent_dir / "INDEX.md").exists():
            write_if_needed(agent_dir / "INDEX.md", "# Agent Docs Index\n\nAdd task-to-file routing entries here.\n")
        if not (agent_dir / "handoff.md").exists():
            write_if_needed(agent_dir / "handoff.md", f"# Session Handoff\n\nApp: `{name}` (`{pm}`)\n")

    return changed


