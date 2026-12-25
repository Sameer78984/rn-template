---
owner: agent
sync: 1:1 with codebase
---

# Agent Changelog (1:1 With Meaningful Changes)

| Date | Scope | Summary | Key Files |
| :--- | :--- | :--- | :--- |
| 2026-12-25 | `feat(auth)` | Added `useSocialAuth` hook generator with selectable OAuth providers (`google`, `microsoft`, `apple`, `github`), unified single-page Sign In / Sign Up `LoginScreen` (inline SVG icons, zero extra deps), and automatic `<ClerkProvider>` / tab-guard wiring in `_layout.tsx` & `(app)/_layout.tsx`. | `setup.py`, `src/lib/auth/use-social-auth.ts`, `src/features/auth/login-screen.tsx`, `src/app/_layout.tsx`, `src/app/(app)/_layout.tsx` |
| 2026-12-25 | `feat(auth,reset)` | Added preconfigured Auth Provider mode (`custom`, `supabase`, `firebase`, `clerk`) in `setup.py` (Category 10 + `--auth`) with `.env` upsert and typed `src/lib/auth/provider.ts`, plus `scripts/reset-project.js` (`bun run reset-project` + Category 8 + `--reset-project`) to minimize app to Home + Settings with backup. | `setup.py`, `src/lib/auth/types.ts`, `src/lib/auth/provider.ts`, `scripts/reset-project.js`, `package.json`, `README.md`, `AGENTS.md` |
| 2026-12-25 | `docs(readme,agents)` | Added keep/remove inactive package prompt & native PM sync to first-launch wizard with end-of-wizard menu tip; expanded `README.md`, `AGENTS.md`, `claude.md`, Copilot, and Cursor docs with full `setup.py` guide. | `setup.py`, `README.md`, `AGENTS.md`, `claude.md`, `.github/copilot-instructions.md`, `.cursor/rules/rn-template.mdc` |
| 2026-12-25 | `feat(setup)` | Added prompt in Category 6 (Runtime Mode) letting users choose whether to keep or remove inactive storage packages (`remove_inactive` flag on `apply_runtime_mode` and `sync_mode_dependencies`). | `setup.py` |
| 2026-12-25 | `feat(setup)` | Updated runtime mode switching to remove inactive storage packages and add active ones using the picked package manager's native commands (`pnpm`/`npm`/`yarn`/`bun`). | `setup.py` |
| 2026-12-25 | `feat(setup)` | Made `setup.py` isolate storage completely per mode: `dev-build` keeps pure MMKV (`src/lib/storage.tsx`, `jest-setup.ts`, `package.json`), `expo-go` keeps pure AsyncStorage, with zero unused `require()` calls, legacy hook/mock migration, and idempotent round-trip switching. | `setup.py`, `src/lib/storage.tsx`, `jest-setup.ts`, `package.json` |
| 2026-12-25 | `fix(setup)` | Bumped `CMAKE_OBJECT_PATH_MAX` from `128` to `200` in `android/app/build.gradle` so CMake hashes `rngesturehandler_codegen` (138-char object dir) instead of falling back to the unhashed >260-char path on Windows. | `setup.py`, `TROUBLESHOOTING.md` |
| 2026-12-25 | `feat(setup)` | Auto-run active package manager install when switching runtime modes (`expo-go` ↔ `dev-build`), handle missing PM/install errors/missing `node_modules` packages gracefully, and add Metro `--clear` / native rebuild reminders. | `setup.py` |
| 2026-12-25 | `fix(setup)` | Added `-DCMAKE_OBJECT_PATH_MAX=128` to `android.defaultConfig.externalNativeBuild.cmake` inside `android/app/build.gradle` so CMake hashes long `.o` paths on Windows. | `setup.py`, `TROUBLESHOOTING.md` |
| 2026-12-24 | `feat(setup)` | Split CXX staging dir (`android/build.gradle` for Reanimated, `android/app/build.gradle` for `:app`), fixed `subprojects { proj -> }` closure, and added `detect_installed_cmakes()` auto-pinning newest CMake over `3.22.1`. | `setup.py`, `TROUBLESHOOTING.md` |
| 2026-12-24 | `feat(setup)` | Added optional `--reanimated-cxx-dir` subproject fix with Windows MAX_PATH warning in Category 7, created `TROUBLESHOOTING.md`, and linked docs from `README.md`. | `setup.py`, `TROUBLESHOOTING.md`, `README.md` |
| 2026-12-24 | `feat(setup)` | Added Android NDK auto-detection (skips folders missing `source.properties`) and `--ndk-version` / Category 7 (`Android NDK`) to `setup.py`. | `setup.py` |
| 2026-12-24 | `feat(setup)` | Added Category 6 (`Runtime Mode`) to `setup.py` subsequent menu, `mode` persistence in `.rn-template.json`, and `runtime_mode` in `--status --json`. | `setup.py` |
| 2026-12-24 | `fix(status-bar)` | Added root `<StatusBar>` + `SystemUI.setBackgroundColorAsync()` + explicit `backgroundColor` in `FocusAwareStatusBar`, and called `configureReanimatedLogger({ level: ReanimatedLogLevel.error, strict: false })`. | `src/app/_layout.tsx`, `src/components/ui/focus-aware-status-bar.tsx` |
| 2026-12-24 | `feat(ai-docs)` | Added two-tier `.ai/` docs (`human/` highest authority, `agent/` dynamic 1:1) and `--ai-docs` option in `setup.py`. | `.ai/**`, `setup.py`, `AGENTS.md`, `claude.md`, `.github/copilot-instructions.md`, `.cursor/rules/rn-template.mdc` |
| 2026-12-24 | `feat(setup)` | Upgraded `setup.py` into agent-ready orchestrator (`--status`, `--schema`, `--config`, `--preset`, `--install`, `--verify`, `--json`). | `setup.py`, `docs/src/content/docs/getting-started/setup-wizard.md` |
| 2026-12-24 | `fix(expo-go)` | Guarded `SplashScreen.setOptions()` with `!isRunningInExpoGo()` and suppressed upstream `SafeAreaView`/Reanimated native log noise. | `src/app/_layout.tsx` |
| 2026-12-24 | `fix(theme)` | Switched `ThemeProvider`, `DarkTheme`, `DefaultTheme`, and `useIsFocused` to `expo-router`; replaced `Obytes Starter` onboarding text. | `src/app/_layout.tsx`, `src/components/ui/use-theme-config.tsx`, `src/components/ui/focus-aware-status-bar.tsx`, `src/features/onboarding/onboarding-screen.tsx` |
