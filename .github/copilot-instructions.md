# GitHub Copilot Instructions — rn-template

Read `.ai/agent/INDEX.md` first (token-efficient router), then `.ai/human/rules.md` + `.ai/human/goals.md` (highest authority) and `.ai/agent/handoff.md`. Full rules live in `AGENTS.md`.

1. **Two-Tier Docs (`.ai/`)**: Never overwrite `.ai/human/*` files marked `status: human-authored`. If human docs are `status: unset`, draft best-practice defaults (`status: agent-draft`) first and notify the human. Update `.ai/agent/*` 1:1 on every meaningful change.
2. **Project Orchestrator**: Use `python3 setup.py --status --json`, `--schema`, `--config <file.json> --yes --json`, `--ai-docs {keep,init,bootstrap,reset}`, and `--preset full --install --verify`.
3. **Storage**: Always import from `@/lib/storage` (auto-switches between Expo Go AsyncStorage and native MMKV).
4. **Navigation/Theming**: Import `Stack`, `ThemeProvider`, `DarkTheme`, `DefaultTheme`, and `useIsFocused` from `expo-router`, `SafeAreaView` from `react-native-safe-area-context`, and guard `SplashScreen.setOptions()` with `!isRunningInExpoGo()` from `expo`.
5. **Testing**: Use async `render()` / `setup()` with `@testing-library/react-native` v14.
6. **Verify**: Run `pnpm run type-check`, `pnpm run lint`, `pnpm run lint:translations`, and `pnpm run test`.
7. **Commits**: Always use Conventional Commits.

- **Storage & `setup.py`**: Storage is strictly mode-isolated (`dev-build` = pure MMKV, `expo-go` = pure AsyncStorage) — never mix static `require()` calls for both. Drive changes via `python3 setup.py --status --json`, `--mode <dev-build|expo-go>`, `--pm <pnpm|npm|yarn|bun>`, `--ndk-version auto --reanimated-cxx-dir <dir>` (`-DCMAKE_OBJECT_PATH_MAX=200`). See `AGENTS.md` for full orchestrator flags.
