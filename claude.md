# CLAUDE.md — rn-template (Expo SDK 58)

See [`AGENTS.md`](./AGENTS.md) for the complete cross-agent guide. Key summary below:

- **Stack**: Expo SDK 58 (`~58.1.5`), React Native `0.88.2`, React `19.3.0`, TypeScript `~6.0.3`, Expo Router, Uniwind/Tailwind v4, Zustand, TanStack Query, TanStack Form + Zod, Jest 30 + RNTL v14, Node.js `>=22.13.0`.
- **Setup Orchestrator**: Run `python3 setup.py --status --json` to inspect current config, `python3 setup.py --schema` for the JSON schema, or `python3 setup.py --config setup.json --yes --json` to configure (supports `--preset full`, `--install`, `--verify`, `--dry-run`, `--full`). Keep `setup.py` in the repo; never commit `.rn-template.json` in the template itself.
- **Storage**: Always use `@/lib/storage` (auto-detects Expo Go → `AsyncStorage` + in-memory cache; Native/Prod builds → `react-native-mmkv`).
- **Theming & Navigation**: Import `Stack`, `ThemeProvider`, `DarkTheme`, `DefaultTheme`, and `useIsFocused` from `expo-router`. Import `SafeAreaView` from `react-native-safe-area-context` or `@/components/ui`. Guard `SplashScreen.setOptions()` with `!isRunningInExpoGo()` from `'expo'`.
- **Verification**: `pnpm run type-check && pnpm run lint && pnpm run lint:translations && pnpm run test` (or `npm`/`yarn`/`bun` if switched via `setup.py`).
- **Commits**: Conventional Commits enforced by `commitlint`.
