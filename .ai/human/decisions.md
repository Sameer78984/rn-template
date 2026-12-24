---
status: unset
owner: human
priority: highest
---

# Architecture Decision Records (ADRs)

> **Human-authored file (highest authority).**
> Log important decisions here so agents never undo them.

## ADR-001: Dual-Mode Storage Adapter

- **Status**: accepted
- **Decision**: Use `src/lib/storage.tsx` to auto-select `AsyncStorage` (with in-memory cache) in Expo Go and native `react-native-mmkv` in dev/preview/production builds.
- **Why**: Enables instant Expo Go previews without sacrificing native MMKV performance in builds.

## ADR-002: Router-Owned Navigation & Theme Context

- **Status**: accepted
- **Decision**: Import `Stack`, `ThemeProvider`, `DarkTheme`, `DefaultTheme`, and `useIsFocused` from `expo-router` (not `@react-navigation/native`).
- **Why**: Prevents missing `NavigationContainer` errors and dark-mode contrast mismatches on Expo SDK 58.
