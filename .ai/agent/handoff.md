---
owner: agent
sync: 1:1 with codebase
last_updated: 2026-12-24
---

# Session Handoff

## Current State

- **Template**: `rn-template` (Expo SDK 58 `~58.1.5`, React Native `0.88.2`, React `19.3.0`, TypeScript `~6.0.3`, Node `>=22.13.0`).
- **Setup orchestrator**: `setup.py` supports first-time full wizard, subsequent categorized menu (`.rn-template.json`), JSON config mode (`--config`), status/schema inspection (`--status --json`, `--schema`), presets (`--preset`), `--install`, `--verify`, and AI docs management (`--ai-docs {keep,init,bootstrap,reset}`).
- **Storage**: Auto-detecting adapter in `src/lib/storage.tsx` (Expo Go → `AsyncStorage`, Native/Prod → `react-native-mmkv`).
- **Theming & Expo Go warnings**: Fixed dark mode (`expo-router` `ThemeProvider`/`DarkTheme`/`DefaultTheme`), `FocusAwareStatusBar` (`expo-router` `useIsFocused`), `SplashScreen.setOptions` (`!isRunningInExpoGo()`), and suppressed upstream `SafeAreaView` / Reanimated web-deps native log noise.

## Verification Status

- `type-check`: pass (0 errors)
- `lint`: pass (0 errors, 4 warnings)
- `lint:translations`: pass (0 errors)
- `test`: pass (5/5 suites, 40/40 tests)

## Next Step for Incoming Agent

1. Check `.ai/human/rules.md` and `.ai/human/goals.md` — if `status: unset`, bootstrap best-practice defaults (`status: agent-draft`) and ask the human to review.
2. Run `python3 setup.py --status --json` to confirm active config and package manager before starting feature work.
