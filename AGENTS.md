# AGENTS.md — rn-template (Expo SDK 58)

Guide for AI coding agents working in this repository.

## Project Stack

- **Expo SDK 58** (`expo ~58.1.5`) · **React Native 0.88.2** · **React 19.3.0**
- **TypeScript ~6.0.3** (strict, `paths` aliases `@/*` → `./src/*`, `@env` → `./env.ts`)
- **Expo Router** file-based routing (`src/app/`)
- **Uniwind + Tailwind CSS v4** (`src/global.css`)
- **Zustand** (global state) · **TanStack Query** (server state) · **TanStack Form + Zod** (forms)
- **Storage**: Auto-detecting adapter (`src/lib/storage.tsx`) — uses `@react-native-async-storage/async-storage` in Expo Go and native `react-native-mmkv` + `react-native-nitro-modules` in dev/preview/production builds
- **Jest 30 + React Testing Library v14** (async `render()` / `setup()`)
- **Node.js `>=22.13.0`**

## Setup Orchestrator (`setup.py`)

`setup.py` is a zero-dependency Python 3 orchestrator that stays permanently in the repo. Always inspect state before modifying project identity, package manager, or config.

```bash
# Inspect current state as structured JSON (read-only)
python3 setup.py --status --json

# Print JSON schema for --config files
python3 setup.py --schema

# Apply configuration non-interactively from a JSON file
python3 setup.py --config setup.json --yes --json

# Preview changes without modifying files
python3 setup.py --config setup.json --dry-run --json

# Full orchestrated setup (configure + install + verify)
python3 setup.py --name "MyApp" --package "com.acme.myapp" --pm pnpm --preset full --yes --json

# Individual flags
python3 setup.py --name "MyApp" --slug "my-app" --package "com.acme.myapp" \
  --bundle-id "com.acme.myapp" --scheme "myapp" --owner "myorg" \
  --api-url "https://api.example.com" --bg-color "#0E1629" \
  --pm pnpm --delete-other-pm-files --install --verify --yes --json
```

**Important**: Do **not** commit `.rn-template.json` when packaging this repository as a reusable template; it tracks per-project initialization so first-time users see the full wizard while subsequent interactive runs open the categorized Configuration Menu.

## Repository Layout

```text
src/
├── app/              # Expo Router file-based routes (_layout.tsx, (app)/, onboarding, login)
├── features/         # Feature modules (auth, feed, onboarding, settings, style-demo)
├── components/ui/    # Shared UI primitives (button, input, select, checkbox, modal, etc.)
├── lib/              # Utilities: api/, auth/, hooks/, i18n/, storage.tsx, test-utils.tsx
├── translations/     # i18n JSON resources (en.json, ar.json)
└── global.css        # Tailwind CSS v4 / Uniwind theme config
env.ts                # Environment constants (NAME, BUNDLE_IDS, PACKAGES, SCHEMES, API_URL)
app.config.ts         # Dynamic Expo config
setup.py              # Interactive & agent-ready project orchestrator
```

## Mandatory Conventions

- **Imports**: Use `@/` path aliases (`@/components/ui`, `@/lib/storage`) rather than deep relative paths.
- **Navigation & Theming**: Import `Stack`, `ThemeProvider`, `DarkTheme`, `DefaultTheme`, and `useIsFocused` from **`expo-router`** (not `@react-navigation/native`) to avoid missing `NavigationContainer` errors and dark-mode theme mismatches in Expo Go.
- **SafeAreaView**: Always import `SafeAreaView` from `react-native-safe-area-context` (or `@/components/ui`).
- **SplashScreen**: Guard `SplashScreen.setOptions(...)` with `!isRunningInExpoGo()` from `'expo'`.
- **Storage**: Always import `storage`, `getItem`, `setItem`, `removeItem`, `useStorageString`, and `useStorageBoolean` from `@/lib/storage`. Never call `createMMKV()` directly inside UI/feature code.
- **Forms**: Use **TanStack Form + Zod**.
- **Testing**: With `@testing-library/react-native` v14, always `await render(...)` / `await setup(...)`.
- **Native folders**: Do not edit `android/` or `ios/` directly; use Expo config plugins and `app.config.ts`.
- **Commits**: Use **Conventional Commits** (`feat:`, `fix:`, `chore:`, `docs:`, `test:`, `refactor:`).

## Verification Commands

Run the matching runner for the active package manager (`pnpm`, `npm`, `yarn`, or `bun`):

```bash
pnpm run type-check
pnpm run lint
pnpm run lint:translations
pnpm run test
pnpm run check-all
```
