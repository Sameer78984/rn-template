---
owner: agent
sync: 1:1 with codebase
---

# Agent Changelog (1:1 With Meaningful Changes)

| Date | Scope | Summary | Key Files |
| :--- | :--- | :--- | :--- |
| 2026-12-24 | `feat(setup)` | Added optional `--reanimated-cxx-dir` subproject fix with Windows MAX_PATH warning in Category 7, created `TROUBLESHOOTING.md`, and linked docs from `README.md`. | `setup.py`, `TROUBLESHOOTING.md`, `README.md` |
| 2026-12-24 | `feat(setup)` | Added Android NDK auto-detection (skips folders missing `source.properties`) and `--ndk-version` / Category 7 (`Android NDK`) to `setup.py`. | `setup.py` |
| 2026-12-24 | `feat(setup)` | Added Category 6 (`Runtime Mode`) to `setup.py` subsequent menu, `mode` persistence in `.rn-template.json`, and `runtime_mode` in `--status --json`. | `setup.py` |
| 2026-12-24 | `fix(status-bar)` | Added root `<StatusBar>` + `SystemUI.setBackgroundColorAsync()` + explicit `backgroundColor` in `FocusAwareStatusBar`, and called `configureReanimatedLogger({ level: ReanimatedLogLevel.error, strict: false })`. | `src/app/_layout.tsx`, `src/components/ui/focus-aware-status-bar.tsx` |
| 2026-12-24 | `feat(ai-docs)` | Added two-tier `.ai/` docs (`human/` highest authority, `agent/` dynamic 1:1) and `--ai-docs` option in `setup.py`. | `.ai/**`, `setup.py`, `AGENTS.md`, `claude.md`, `.github/copilot-instructions.md`, `.cursor/rules/rn-template.mdc` |
| 2026-12-24 | `feat(setup)` | Upgraded `setup.py` into agent-ready orchestrator (`--status`, `--schema`, `--config`, `--preset`, `--install`, `--verify`, `--json`). | `setup.py`, `docs/src/content/docs/getting-started/setup-wizard.md` |
| 2026-12-24 | `fix(expo-go)` | Guarded `SplashScreen.setOptions()` with `!isRunningInExpoGo()` and suppressed upstream `SafeAreaView`/Reanimated native log noise. | `src/app/_layout.tsx` |
| 2026-12-24 | `fix(theme)` | Switched `ThemeProvider`, `DarkTheme`, `DefaultTheme`, and `useIsFocused` to `expo-router`; replaced `Obytes Starter` onboarding text. | `src/app/_layout.tsx`, `src/components/ui/use-theme-config.tsx`, `src/components/ui/focus-aware-status-bar.tsx`, `src/features/onboarding/onboarding-screen.tsx` |
