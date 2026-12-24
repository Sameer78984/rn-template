---
owner: agent
sync: 1:1 with codebase
last_updated: 2026-12-24
---

# Active Plan

- [x] Upgrade template to Expo SDK 58 / React Native 0.88.2 / TypeScript ~6.0.3
- [x] Add auto-detecting storage adapter (Expo Go AsyncStorage ↔ Native/Prod MMKV)
- [x] Fix dark mode theming, onboarding branding, and Expo Go warnings
- [x] Build `setup.py` orchestrator (first-time wizard, categorized menu, `--status`, `--schema`, `--config`, `--preset`, `--install`, `--verify`, `--json`)
- [x] Add cross-agent instructions (`AGENTS.md`, `claude.md`, `.github/copilot-instructions.md`, `.cursor/rules/rn-template.mdc`)
- [x] Add two-tier dynamic `.ai/` docs system (`human/` + `agent/`) and `--ai-docs` orchestrator option in `setup.py`
- [ ] Human review/fill of `.ai/human/rules.md` and `.ai/human/goals.md` (or agent bootstrap on first task)
- [ ] Run `npx eas-cli init` when connecting to an EAS project
