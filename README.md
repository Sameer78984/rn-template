<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&height=200&color=0:0E1629,50:312E81,100:0891B2&text=rn-template&fontColor=ffffff&fontSize=58&fontAlignY=38&desc=Modern%20Expo%20SDK%2058%20%E2%80%A2%20React%20Native%200.88%20Starter&descAlignY=60&descSize=18&animation=fadeIn" alt="rn-template animated banner" width="100%" />

<img src="./assets/icon.png" alt="rn-template app icon" width="110" />

<br />

<img src="https://readme-typing-svg.demolab.com?font=Inter&weight=600&size=20&duration=2600&pause=900&color=22D3EE&center=true&vCenter=true&width=640&lines=Expo+SDK+58+%E2%80%A2+React+Native+0.88+%E2%80%A2+React+19.3;Pure+MMKV+(Dev%2FProd)+%E2%86%94+Pure+AsyncStorage+(Expo+Go);Permanent+setup.py+%E2%80%A2+pnpm+%7C+npm+%7C+yarn+%7C+bun;AI-Agent+Ready+(.ai%2F+Docs+%2B+JSON+Orchestrator)" alt="Typing animation" />

<br />

![Expo SDK 58](https://img.shields.io/badge/Expo-SDK%2058-0E1629?style=for-the-badge&logo=expo&logoColor=22D3EE)
![React Native 0.88](https://img.shields.io/badge/React%20Native-0.88.2-0E1629?style=for-the-badge&logo=react&logoColor=61DAFB)
![React 19.3](https://img.shields.io/badge/React-19.3.0-0E1629?style=for-the-badge&logo=react&logoColor=818CF8)
![TypeScript](https://img.shields.io/badge/TypeScript-6.0-0E1629?style=for-the-badge&logo=typescript&logoColor=38BDF8)
![Tailwind v4](https://img.shields.io/badge/Uniwind%20%2B%20Tailwind-v4-0E1629?style=for-the-badge&logo=tailwindcss&logoColor=38BDF8)
![Node 22+](https://img.shields.io/badge/Node-%E2%89%A522.13.0-0E1629?style=for-the-badge&logo=nodedotjs&logoColor=34D399)
![License MIT](https://img.shields.io/badge/License-MIT-0E1629?style=for-the-badge)

<br />

A production-ready React Native starter template maintained by **Sameer**, built for **Expo SDK 58** with clean mode-isolated storage (**pure MMKV** for dev/prod builds or **pure AsyncStorage** for Expo Go), a permanent interactive + agent-drivable **`setup.py`** orchestrator, built-in Windows Android NDK/CMake fixes, and two-tier **`.ai/`** documentation.

</div>

## Highlights

| Category | What's Included |
| :--- | :--- |
| **Core Runtime** | Expo SDK 58 (`~58.1.5`), React Native `0.88.2`, React `19.3.0`, Expo Router `~58.1.2` |
| **Styling & UI** | Uniwind (`^1.14.1`) + Tailwind CSS `4.3.5`, `@gorhom/bottom-sheet`, `@shopify/flash-list` v2, Reanimated `4.7.1`, Worklets `0.13.3` |
| **Mode-Isolated Storage** | `src/lib/storage.tsx` uses the same public API in both modes while keeping **zero unused `require()` calls**: **Dev Build / Prod** = pure `react-native-mmkv` + Nitro; **Expo Go** = pure `@react-native-async-storage/async-storage` + in-memory `Map` cache |
| **State & Data** | Zustand `^5.1.1`, TanStack React Query `^5.108.9`, TanStack React Form `^1.33.6`, Axios, Zod `^4.6.7` |
| **Theming & Status Bar** | Light / Dark / System via `expo-router` `ThemeProvider`, synced root `<StatusBar>`, and `expo-system-ui` background color |
| **i18n & RTL** | `i18next` + `react-i18next` with English & Arabic (RTL) out of the box |
| **Setup Orchestrator** | Permanent, zero-dependency `setup.py` supporting **`pnpm`**, **`npm`**, **`yarn`**, and **`bun`** — full wizard on first run, categorized menu on re-run, plus pure-JSON CLI flags for AI agents |
| **Windows Build Fixes** | Auto-detects valid Android NDKs (skips broken folders missing `source.properties`), pins newest installed CMake, splits `.cxx` staging dirs, and sets `-DCMAKE_OBJECT_PATH_MAX=200` |
| **AI Docs (`.ai/`)** | Two-tier system: `.ai/human/` (highest authority, protected when `status: human-authored`) + `.ai/agent/` (live 1:1 token-efficient docs) |
| **CI/CD & QA** | Node 22 GitHub Actions (`actions/v4`), EAS Build, Expo Doctor, ESLint 9, TypeScript, Jest (`5/5` suites, `40/40` tests), Maestro E2E |

## Requirements

- **Node.js** `>= 22.13.0`
- **Python 3** (for `setup.py`, stdlib only — no `pip install` required)
- One package manager: **pnpm** (default), **npm**, **yarn**, or **bun**
- For native Android builds: **Android SDK**, a valid **NDK** (containing `source.properties`), and **CMake** (e.g., `3.31.4`)

## Quick Start

### 1. Clone your repository

Click **Use this template** on GitHub, then clone:

```bash
git clone https://github.com/<your-username>/<your-app>.git
cd <your-app>
```

### 2. Run `setup.py` (first-time wizard)

```bash
python3 setup.py
```

Preview every file change and package-manager command first without modifying anything:

```bash
python3 setup.py --dry-run
```

During the first-launch wizard, `setup.py` asks for your app identity, store IDs, Expo/EAS settings, branding color, package manager, **runtime mode** (`dev-build` pure MMKV or `expo-go` pure AsyncStorage), and **whether to remove or keep inactive storage packages** — then runs the picked package manager's native `remove` / `add` commands automatically.

> **Tip:** `setup.py` stays in your repo permanently and saves state to `.rn-template.json` (git-ignored/excluded from template zips). **Re-run `python3 setup.py` anytime** to open the full 10-category **Configuration Menu**.

### 3. Run the app

Using your selected package manager (example with `bun` or `pnpm`):

```bash
# Development Build (pure MMKV + Nitro — default)
pnpm run prebuild:development
pnpm run android        # or: pnpm run ios
npx expo start --dev-client --clear

# Expo Go mode (switch first via `python3 setup.py` -> Category 6 -> 2)
pnpm start --clear
```

## `setup.py` Full Reference

### Subsequent-Run Configuration Menu

Once `.rn-template.json` exists, running `python3 setup.py` opens a focused menu so you can update one area without redoing the whole wizard:

| # | Category | What It Does |
| :--- | :--- | :--- |
| `1` | **App Identity** | Display name, Expo slug, `package.json` name, semver version, deep-link scheme |
| `2` | **Store & Bundle IDs** | Android `package` & iOS `bundleIdentifier` across `development`, `preview`, `production` |
| `3` | **Expo / EAS Config** | Expo `owner` and `EAS_PROJECT_ID` (leave blank to run `npx eas-cli init` later) |
| `4` | **Env & Branding** | `.env` `EXPO_PUBLIC_API_URL`, GitHub repo URL, splash & adaptive-icon hex color (`#0E1629` default) |
| `5` | **Package Manager** | Switch between `pnpm`, `npm`, `yarn`, `bun`; updates `packageManager`, `preinstall`, `prebuild`, scripts, config files (`.npmrc` / `.yarnrc.yml` / `bunfig.toml`), and optionally deletes unused PM files |
| `6` | **Runtime Mode** | Switch between **Development Build (pure MMKV + Nitro)** and **Expo Go (pure AsyncStorage)**; prompts whether to **remove or keep** inactive packages; runs your picked PM's native `remove` + `add` commands; updates `src/lib/storage.tsx` & `jest-setup.ts` cleanly |
| `7` | **Android NDK & Windows Fix** | Auto-detects valid NDKs (skips broken folders missing `source.properties`), pins newest installed CMake, optionally adds split short `.cxx` staging dirs (`<drive>:/cxx/rnr` + `<drive>:/cxx/rnr_app`) and `-DCMAKE_OBJECT_PATH_MAX=200` |
| `8` | **Template Cleanup** | Reset `.git` history (`git init -b main`, handles Windows read-only `.git/objects`), remove `cli/` & `docs/`, or swap `README.md` with `README-project.md` |
| `9` | **AI Agent Docs (`.ai/`)** | `bootstrap`, `init`, `reset` (always protects `.ai/human/` files marked `status: human-authored`), or `keep` |
| `10` | **Run Full Wizard** | Re-run the complete end-to-end setup wizard |

### CLI & Orchestrator Flags (CI / AI Agents)

```bash
# Inspect current project state, active PM, mode, NDKs, CMakes, and AI docs as pure JSON
python3 setup.py --status --json

# Print JSON schema accepted by --config
python3 setup.py --schema

# Apply configuration non-interactively from JSON
python3 setup.py --config setup.json --yes --json

# Switch runtime mode or package manager directly
python3 setup.py --mode expo-go --pm bun --yes --json
python3 setup.py --mode dev-build --pm pnpm --install --verify --yes --json

# Configure Android NDK + optional Windows MAX_PATH fix
python3 setup.py --ndk-version auto --reanimated-cxx-dir "D:/cxx/rnr" --yes --json

# Manage two-tier .ai/ documentation
python3 setup.py --ai-docs bootstrap --yes --json
```

### Package Manager Native Commands Used by `setup.py`

| Package Manager | Remove Command | Add Command | Config File |
| :--- | :--- | :--- | :--- |
| `pnpm` | `pnpm remove <pkgs>` | `pnpm add <pkgs>` | `.npmrc` (`node-linker=hoisted`) |
| `npm` | `npm uninstall <pkgs>` | `npm install <pkgs>` | `.npmrc` (`legacy-peer-deps=false`) |
| `yarn` | `yarn remove <pkgs>` | `yarn add <pkgs>` | `.yarnrc.yml` (`nodeLinker: node-modules`) |
| `bun` | `bun remove <pkgs>` | `bun add <pkgs>` | `bunfig.toml` |

## Storage Isolation (`src/lib/storage.tsx`)

Why does this template **swap** the storage file instead of conditionally calling `require(...)` at runtime? Because Metro statically resolves **every** `require('string-literal')` at bundle time — even inside an `if (isExpoGo)` branch — which crashes bundling whenever the inactive package isn't installed.

Both modes export the **exact same TypeScript API**, so your app code never changes:

```ts
import { getItem, isUsingMMKV, removeItem, setItem, storage, useStorageBoolean, useStorageString } from '@/lib/storage';
```

| Mode | `src/lib/storage.tsx` | `package.json` | `jest-setup.ts` |
| :--- | :--- | :--- | :--- |
| **`dev-build`** (default) | Pure `react-native-mmkv` | `react-native-mmkv` + `react-native-nitro-modules` | MMKV mock (with `remove` for v4) |
| **`expo-go`** | Pure `@react-native-async-storage/async-storage` + in-memory `Map` cache | `@react-native-async-storage/async-storage` | AsyncStorage mock |

- If you answer **No** to *"Remove inactive package(s)?"*, the other packages remain installed in `package.json`/`node_modules/`, while `src/lib/storage.tsx` and `jest-setup.ts` still isolate only the active backend.
- Legacy direct `useMMKVBoolean` / `useMMKVString` imports in `src/lib/hooks/` and `src/lib/i18n/utils.tsx` are automatically migrated to `useStorage*` from `'../storage'`.
- Always pass `--clear` (`expo start --clear`) after switching modes so Metro drops cached module resolutions.

## Project Structure

```text
.
├── setup.py                     # Permanent interactive + JSON orchestrator
├── app.config.ts                # Multi-env Expo config (development / preview / production)
├── src/
│   ├── app/                     # Expo Router file-based routes
│   │   ├── _layout.tsx          # Root ThemeProvider, StatusBar, SystemUI, SplashScreen guard
│   │   ├── (app)/               # Main tab/authenticated screens
│   │   └── onboarding.tsx       # First-launch onboarding screen
│   ├── components/ui/           # Shared UI primitives & theme hooks
│   ├── features/                # Feature modules (auth, feed, onboarding, settings, style)
│   ├── lib/
│   │   ├── storage.tsx          # Mode-isolated storage engine (managed by setup.py)
│   │   ├── hooks/               # useIsFirstTime, useSelectedTheme
│   │   └── i18n/                # i18next setup & RTL utilities
│   └── translations/            # en.json, ar.json
├── .ai/
│   ├── human/                   # rules.md, goals.md, decisions.md (highest authority)
│   └── agent/                   # INDEX.md, handoff.md, architecture.md, plan.md, changelog.md
├── AGENTS.md                    # AI agent entry point (paired with claude.md, Copilot, Cursor)
├── TROUBLESHOOTING.md           # Windows NDK, MAX_PATH, CMake, Metro, and Expo Go fixes
└── .github/workflows/           # Node 22 CI/CD pipelines
```

## Day-to-Day Scripts

| Script | Purpose |
| :--- | :--- |
| `start` | Start Metro bundler (add `--clear` after switching modes) |
| `android` / `ios` | Build & run native dev client locally |
| `prebuild:development` | Generate `android/` and `ios/` for the development profile |
| `type-check` | Run TypeScript compiler check (`tsc --noEmit`) |
| `lint` | Run ESLint 9 across the repo |
| `lint:translations` | Validate `en.json` / `ar.json` key parity |
| `test` | Run Jest unit/component tests |
| `check-all` | Run type-check, lint, translations, and tests together |

## Windows Android Build & Troubleshooting

Common issues encountered on Windows are solved automatically by `setup.py` Category `7` (or `--ndk-version auto --reanimated-cxx-dir "D:/cxx/rnr"`) and documented in full in **[`TROUBLESHOOTING.md`](./TROUBLESHOOTING.md)**:

- **Broken NDK folder (missing `source.properties`)** → `setup.py` skips broken folders and overrides NDK pre-plugin in `android/build.gradle` + `android/app/build.gradle` + `android/gradle.properties`.
- **Ninja `Filename longer than 260 characters` (`MAX_PATH`)** → Splits `react-native-reanimated` (`D:/cxx/rnr`) and `:app` (`D:/cxx/rnr_app`) staging dirs, auto-pins newest installed CMake, and sets **`-DCMAKE_OBJECT_PATH_MAX=200`** (must be `> 138` so CMake MD5-hashes `rngesturehandler_codegen` instead of falling back to the raw >260-char path).
- **Metro `Unable to resolve "react-native-mmkv"` or `"@react-native-async-storage/async-storage"`** → Run `python3 setup.py` → Category `6` to sync `src/lib/storage.tsx` + dependencies, then start Metro with `--clear`.

## Multi-Agent AI Documentation

This repo works out of the box with Codex, Claude Code, GitHub Copilot, and Cursor:

- `AGENTS.md` (universal guide)
- `claude.md` (Claude Code)
- `.github/copilot-instructions.md` (GitHub Copilot)
- `.cursor/rules/rn-template.mdc` (Cursor)
- `.ai/human/` (human-authored rules & goals — never overwritten when `status: human-authored`)
- `.ai/agent/` (`INDEX.md`, `handoff.md`, `architecture.md`, `plan.md`, `changelog.md`)

Full setup wizard documentation: [`docs/src/content/docs/getting-started/setup-wizard.md`](./docs/src/content/docs/getting-started/setup-wizard.md).

## Auth Mode (Custom / Supabase / Firebase / Clerk)

Switch between preconfigured, best-practice auth provider boilerplate anytime via `setup.py`:

```bash
python3 setup.py                       # Category 10 -> Auth Provider
python3 setup.py --auth supabase --install --yes --json
python3 setup.py --auth firebase --install --yes --json
python3 setup.py --auth clerk --install --yes --json
python3 setup.py --auth custom --yes --json
```

Only the active provider is written to `src/lib/auth/provider.ts` (zero uninstalled SDK imports for Metro), and missing `EXPO_PUBLIC_*` keys are appended to `.env` without overwriting existing values.

## Reset Project to 2 Tabs (Home + Settings)

Strip demo routes (`Feed`, `Style`) and start fresh with a blank themed **Home** screen + **Settings**:

```bash
bun run reset-project            # or: pnpm/npm/yarn run reset-project
node scripts/reset-project.js --dry-run
python3 setup.py --reset-project --yes
```

Replaced and removed files are automatically backed up to `.template-backup/reset-project/` (git-ignored).
