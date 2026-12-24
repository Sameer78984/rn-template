---
owner: agent
sync: 1:1 with codebase
---

# Agent Changelog (1:1 With Meaningful Changes)

| Date | Scope | Summary | Key Files |
| :--- | :--- | :--- | :--- |
| 2026-12-24 | `feat(ai-docs)` | Added two-tier `.ai/` docs (`human/` highest authority, `agent/` dynamic 1:1) and `--ai-docs` option in `setup.py`. | `.ai/**`, `setup.py`, `AGENTS.md`, `claude.md`, `.github/copilot-instructions.md`, `.cursor/rules/rn-template.mdc` |
| 2026-12-24 | `feat(setup)` | Upgraded `setup.py` into agent-ready orchestrator (`--status`, `--schema`, `--config`, `--preset`, `--install`, `--verify`, `--json`). | `setup.py`, `docs/src/content/docs/getting-started/setup-wizard.md` |
| 2026-12-24 | `fix(expo-go)` | Guarded `SplashScreen.setOptions()` with `!isRunningInExpoGo()` and suppressed upstream `SafeAreaView`/Reanimated native log noise. | `src/app/_layout.tsx` |
| 2026-12-24 | `fix(theme)` | Switched `ThemeProvider`, `DarkTheme`, `DefaultTheme`, and `useIsFocused` to `expo-router`; replaced `Obytes Starter` onboarding text. | `src/app/_layout.tsx`, `src/components/ui/use-theme-config.tsx`, `src/components/ui/focus-aware-status-bar.tsx`, `src/features/onboarding/onboarding-screen.tsx` |
