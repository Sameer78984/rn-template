---
owner: agent
sync: 1:1 with codebase
last_updated: 2026-12-24
---

# Live Architecture Map

## Top-Level Structure

- `src/app/` — Expo Router routes (`_layout.tsx`, `(app)/`, `onboarding.tsx`, `login.tsx`)
- `src/features/` — Vertical slices: `auth/`, `feed/`, `onboarding/`, `settings/`, `style-demo/`
- `src/components/ui/` — Shared primitives (exported from `index.tsx`) + `use-theme-config.tsx`, `focus-aware-status-bar.tsx`
- `src/lib/` — Cross-cutting utilities: `api/`, `auth/`, `hooks/`, `i18n/`, `storage.tsx`, `test-utils.tsx`, `utils.ts`
- `src/translations/` — `en.json`, `ar.json`
- `env.ts` — Typed environment constants (`NAME`, `PACKAGES`, `BUNDLE_IDS`, `SCHEMES`, `API_URL`)
- `app.config.ts` — Dynamic Expo config consuming `env.ts`
- `setup.py` — Zero-dependency interactive & agent-ready orchestrator (permanent)
- `.ai/` — Two-tier dynamic docs (`human/` highest authority, `agent/` live 1:1 state)

## Key Data & Runtime Flows

- **Storage**: `src/lib/storage.tsx` checks `ExecutionEnvironment.StoreClient` → `AsyncStorage` + in-memory `Map` cache in Expo Go, or lazy `createMMKV()` in dev/preview/production builds.
- **Theming**: `useThemeConfig()` returns `DarkTheme` / `DefaultTheme` from `expo-router` with explicit light/dark palette tokens; applied to `GestureHandlerRootView` (`dark` class for Uniwind/Tailwind v4), `ThemeProvider`, and `<Stack contentStyle>`.
- **Forms & Validation**: TanStack Form + Zod.
- **Server State**: TanStack Query (`src/lib/api/`).
- **Client State**: Zustand (`src/features/auth/use-auth-store.tsx`).
