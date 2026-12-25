# CLAUDE.md — rn-template (Expo SDK 58)

Start by reading `.ai/agent/INDEX.md` (selective file router), `.ai/human/rules.md` + `.ai/human/goals.md` (highest authority), and `.ai/agent/handoff.md` (where the last session left off). See [`AGENTS.md`](./AGENTS.md) for full details.

- **Two-Tier Docs (`.ai/`)**: `.ai/human/*` overrides everything — never overwrite `status: human-authored`. If human docs are `status: unset`, draft best-practice defaults (`status: agent-draft`) and notify the human. Keep `.ai/agent/*` updated 1:1 on every meaningful code change.
- **Setup Orchestrator**: `python3 setup.py --status --json`, `--schema`, `--config <file.json> --yes --json`, `--ai-docs {keep,init,bootstrap,reset}`, `--preset full`, `--install`, `--verify`, `--dry-run`, `--full`. Keep `setup.py` in the repo; never commit `.rn-template.json` in the template itself.
- **Stack**: Expo SDK 58 (`~58.1.5`), React Native `0.88.2`, React `19.3.0`, TypeScript `~6.0.3`, Expo Router, Uniwind/Tailwind v4, Zustand, TanStack Query, TanStack Form + Zod, Jest 30 + RNTL v14, Node.js `>=22.13.0`.
- **Storage**: Always use `@/lib/storage` (Expo Go → `AsyncStorage`; Native/Prod → `react-native-mmkv`).
- **Theming & Navigation**: Import `Stack`, `ThemeProvider`, `DarkTheme`, `DefaultTheme`, and `useIsFocused` from `expo-router`. Import `SafeAreaView` from `react-native-safe-area-context`. Guard `SplashScreen.setOptions()` with `!isRunningInExpoGo()` from `'expo'`.
- **Verification**: `pnpm run type-check && pnpm run lint && pnpm run lint:translations && pnpm run test`.
- **Commits**: Conventional Commits enforced by `commitlint`.

- **Storage & `setup.py`**: Storage is strictly mode-isolated (`dev-build` = pure MMKV, `expo-go` = pure AsyncStorage) — never mix static `require()` calls for both. Drive changes via `python3 setup.py --status --json`, `--mode <dev-build|expo-go>`, `--pm <pnpm|npm|yarn|bun>`, `--ndk-version auto --reanimated-cxx-dir <dir>` (`-DCMAKE_OBJECT_PATH_MAX=200`). See `AGENTS.md` for full orchestrator flags.
