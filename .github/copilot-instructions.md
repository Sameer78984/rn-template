# GitHub Copilot Instructions — rn-template

Follow `AGENTS.md` for full repository conventions. Quick rules:

1. **Stack**: Expo SDK 58, React Native 0.88.2, React 19.3.0, TypeScript ~6.0.3, Node `>=22.13.0`, Expo Router, Uniwind/Tailwind v4, Zustand, TanStack Query, TanStack Form + Zod.
2. **Project Orchestrator**: Use `python3 setup.py --status --json` to inspect state, `python3 setup.py --schema` for config keys, and `python3 setup.py --config <file.json> --yes --json` (or CLI flags like `--preset full --install --verify`) to reconfigure the project.
3. **Storage**: Always import from `@/lib/storage` (auto-switches between Expo Go AsyncStorage and native MMKV).
4. **Navigation/Theming**: Import `Stack`, `ThemeProvider`, `DarkTheme`, `DefaultTheme`, and `useIsFocused` from `expo-router`, `SafeAreaView` from `react-native-safe-area-context`, and guard `SplashScreen.setOptions()` with `!isRunningInExpoGo()` from `expo`.
5. **Testing**: Use async `render()` / `setup()` with `@testing-library/react-native` v14.
6. **Verify**: Run `pnpm run type-check`, `pnpm run lint`, `pnpm run lint:translations`, and `pnpm run test` before finishing changes.
7. **Commits**: Always use Conventional Commits.
