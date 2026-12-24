<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&height=200&color=0:0E1629,50:312E81,100:0891B2&text=rn-template&fontColor=ffffff&fontSize=58&fontAlignY=38&desc=Modern%20Expo%20SDK%2058%20%E2%80%A2%20React%20Native%200.88%20Starter&descAlignY=60&descSize=18&animation=fadeIn" alt="rn-template animated banner" width="100%" />

<img src="./assets/icon.png" alt="rn-template app icon" width="110" />

<br />

<img src="https://readme-typing-svg.demolab.com?font=Inter&weight=600&size=20&duration=2600&pause=900&color=22D3EE&center=true&vCenter=true&width=640&lines=Expo+SDK+58+%E2%80%A2+React+Native+0.88+%E2%80%A2+React+19.3;Auto-detects+Expo+Go+(AsyncStorage)+%E2%86%94+Prod+(MMKV);Interactive+setup.py+%E2%80%A2+pnpm+%7C+npm+%7C+yarn+%7C+bun;GitHub+Actions+CI+%E2%80%A2+ESLint+%E2%80%A2+TypeScript+%E2%80%A2+Jest" alt="Typing animation" />

<br />

![Expo SDK 58](https://img.shields.io/badge/Expo-SDK%2058-0E1629?style=for-the-badge&logo=expo&logoColor=22D3EE)
![React Native 0.88](https://img.shields.io/badge/React%20Native-0.88.2-0E1629?style=for-the-badge&logo=react&logoColor=61DAFB)
![React 19.3](https://img.shields.io/badge/React-19.3.0-0E1629?style=for-the-badge&logo=react&logoColor=818CF8)
![TypeScript](https://img.shields.io/badge/TypeScript-5.9-0E1629?style=for-the-badge&logo=typescript&logoColor=38BDF8)
![Tailwind v4](https://img.shields.io/badge/Uniwind%20%2B%20Tailwind-v4-0E1629?style=for-the-badge&logo=tailwindcss&logoColor=38BDF8)
![Node 22+](https://img.shields.io/badge/Node-%E2%89%A522.13.0-0E1629?style=for-the-badge&logo=nodedotjs&logoColor=34D399)
![License MIT](https://img.shields.io/badge/License-MIT-0E1629?style=for-the-badge)

<br />

A production-ready React Native starter template maintained by **Sameer**, engineered for the latest **Expo SDK 58** ecosystem with zero-config **Expo Go** development, full native **MMKV** performance in production, and an interactive **`setup.py`** wizard that reconfigures your entire project in seconds.

</div>

## Highlights

| Category | What's Included |
| :--- | :--- |
| **Core Runtime** | Expo SDK 58 (`~58.1.5`), React Native `0.88.2`, React `19.3.0`, Expo Router `~58.1.2` |
| **Styling & UI** | Uniwind (`^1.14.1`) + Tailwind CSS `4.3.5`, `@gorhom/bottom-sheet`, `@shopify/flash-list` v2, Reanimated `4.7.1`, Worklets `0.13.3` |
| **Smart Storage** | Auto-detecting `src/lib/storage.tsx` — **Expo Go** uses AsyncStorage + in-memory cache; **Dev/Prod builds** automatically use native **MMKV + Nitro** |
| **State & Data** | Zustand `^5.1.1`, TanStack React Query `^5.108.9`, TanStack React Form `^1.33.6`, Axios, Zod `^4.6.7` |
| **i18n & RTL** | `i18next` + `react-i18next` with English & Arabic (RTL) out of the box |
| **Setup Wizard** | Zero-dependency `setup.py` (stays in repo) supporting **`pnpm`**, **`npm`**, **`yarn`**, and **`bun`** |
| **CI/CD & QA** | Node 22 GitHub Actions (`actions/v4`), EAS Build, Expo Doctor, ESLint 9, TypeScript, Jest (`5/5` suites, `40/40` tests passing), Maestro E2E |

## Requirements

- **Node.js** `>= 22.13.0`
- **Python 3** (for `setup.py`)
- Any one package manager: **pnpm** (default, `>= 10`), **npm**, **yarn**, or **bun**

## Quick Start

### 1. Create your repository & clone

Click **Use this template** on GitHub, then clone your new repo:

```bash
git clone https://github.com/<your-username>/<your-app>.git
cd <your-app>
```

### 2. Run the interactive setup wizard

```bash
python3 setup.py
```

On Windows, `setup.py` automatically clears read-only attributes inside `.git/objects/` when resetting Git history.

Preview changes first without touching any files:

```bash
python3 setup.py --dry-run
```

### 3. Install & run

Using your selected package manager (example with `pnpm`):

```bash
pnpm install
pnpm start
```

- **Instant preview**: Scan the QR code with **Expo Go** — storage automatically runs on AsyncStorage with an in-memory cache.
- **Native / Production builds**: Run `pnpm run prebuild:development` or `eas build --profile production` — storage automatically switches to **native MMKV + Nitro** with zero code changes.

## What `setup.py` Configures

`setup.py` remains in your repository permanently (no self-delete option) and interactively configures:

- **App identity**: Display name, Expo slug, `package.json` name, initial semver version, deep-link URL scheme
- **Store identifiers**: Android package name & iOS bundle ID for `development`, `preview`, and `production` environments
- **Expo / EAS**: Expo account owner and `EAS_PROJECT_ID` (leave blank to run `npx eas-cli init` later)
- **Environment & branding**: `.env` `EXPO_PUBLIC_API_URL`, GitHub repository URL, splash & adaptive-icon hex color (default `#0E1629`)
- **Package manager**: Choose **`pnpm`**, **`npm`**, **`yarn`**, or **`bun`**:
  - Updates `package.json` (`packageManager`, `preinstall` `only-allow`, `prebuild`, and scripts)
  - Ensures the right config file exists (`.npmrc`, `.yarnrc.yml` with `nodeLinker: node-modules`, or `bunfig.toml`)
  - Optionally deletes config/lock files belonging to the other package managers
- **Optional cleanup**: Reset `.git` history (`git init -b main`), remove template `cli/` & `docs/`, or swap `README.md` with `README-project.md`
- **CI & translations**: Updates `APP_ID` in `.github/workflows/e2e-android*.yml` and welcome strings in `src/translations/en.json` & `ar.json`

<details>
<summary><b>Non-interactive CLI flags for <code>setup.py</code></b></summary>

```bash
python3 setup.py \
  --name "MyApp" \
  --slug "my-app" \
  --package "com.acme.myapp" \
  --owner "acme" \
  --pm yarn \
  --delete-other-pm-files \
  --yes
```

Full documentation: [`docs/src/content/docs/getting-started/setup-wizard.md`](./docs/src/content/docs/getting-started/setup-wizard.md).

</details>

## Smart Storage: Expo Go vs Production

| Environment | Detection | Storage Engine | Performance |
| :--- | :--- | :--- | :--- |
| **Expo Go (Dev)** | `ExecutionEnvironment.StoreClient` | `@react-native-async-storage/async-storage` + in-memory `Map` cache | Instant dev preview, no native rebuild |
| **Dev Build / Preview / Prod** | All native builds | `react-native-mmkv` + `react-native-nitro-modules` | Full native C++ synchronous speed |

Always import from `@/lib/storage`:

```ts
import { getItem, removeItem, setItem, storage, useStorageBoolean, useStorageString } from '@/lib/storage';
```

Never import `react-native-mmkv` directly in app screens or hooks — that keeps Expo Go working forever and guarantees native MMKV is automatically active in every production build.

## Scripts Reference

| Command | Description |
| :--- | :--- |
| `pnpm run setup` | Launch the interactive `setup.py` wizard |
| `pnpm start` | Start Metro bundler (Expo Go & Dev Client) |
| `pnpm run android` / `ios` | Build and run native development app |
| `pnpm run web` | Start Expo for Web (`output: 'static'`) |
| `pnpm run doctor` | Run `expo-doctor` dependency check |
| `pnpm run lint` | Run ESLint 9 across the project |
| `pnpm run type-check` | Run strict TypeScript check (`tsc --noemit`) |
| `pnpm run lint:translations` | Validate & sort i18n JSON files |
| `pnpm run test` | Run Jest unit tests (`@testing-library/react-native` v14) |
| `pnpm run check-all` | Run lint, type-check, translation lint, and tests |
| `pnpm run build:preview:android` | Trigger EAS preview APK build |
| `pnpm run build:production:ios` | Trigger EAS production iOS build |

<details>
<summary><b>Project Structure</b></summary>

```text
rn-template/
├── .github/                  # Node 22 GitHub Actions (lint, test, tsc, doctor, EAS, E2E)
├── .maestro/                 # Maestro E2E flows
├── assets/                   # Generated app icon, adaptive icon, splash & favicon
├── docs/                     # Starlight documentation site
├── src/
│   ├── app/                  # Expo Router routes & layouts
│   ├── components/ui/        # Reusable Uniwind/Tailwind v4 UI kit
│   ├── features/             # Auth, Feed, Onboarding, Settings, Style Demo
│   ├── lib/                  # Auto-detecting storage, API client, i18n, hooks, test utils
│   └── translations/         # English & Arabic JSON translations
├── app.config.ts             # Dynamic Expo SDK 58 config
├── eas.json                  # EAS build/submit profiles
├── env.ts                    # Zod-validated environment schema
└── setup.py                  # Interactive project & package manager wizard
```

</details>

<details>
<summary><b>SDK 58 Modernization Notes</b></summary>

- Removed deprecated `react-native-edge-to-edge` and switched `FocusAwareStatusBar` to `StatusBar` from `expo-status-bar`.
- Removed deprecated `newArchEnabled: true` from `app.config.ts` and explicitly set `web.output: 'static'`.
- Removed unused `react-native-url-polyfill`, `@tanstack/zod-form-adapter`, `@types/i18n-js`, and `eslint-plugin-react-compiler`.
- Updated `babel.config.js` to `react-native-worklets/plugin` and fixed the `@env` alias to `./env.ts`.
- Added `@react-navigation/native` explicitly and migrated tests to async `@testing-library/react-native` v14 `render()` / `setup()`.
- Fixed strict RN 0.88 refs, FlashList v2 `estimatedItemSize`, and i18next v27 `compatibilityJSON`.
- Updated `.github/` workflows to **Node 22**, **actions v4**, and ESLint 9 flat config.

</details>

<div align="center">

<br />

MIT © 2026 **Sameer**

<img src="https://capsule-render.vercel.app/api?type=waving&height=110&color=0:0891B2,50:312E81,100:0E1629&section=footer" alt="Footer wave" width="100%" />

</div>

## Documentation & Edge-Case Guides

| Guide | What It Covers |
| :--- | :--- |
| **[`TROUBLESHOOTING.md`](./TROUBLESHOOTING.md)** | Every Windows, Android, NDK, `MAX_PATH`, slow Gradle build, `adb`, Expo Go, dark-mode status bar, CI, and Jest edge case with step-by-step fixes. |
| **[`AGENTS.md`](./AGENTS.md)** | Universal instructions for AI coding agents (Claude, Codex, Cursor, Copilot, Gemini, Windsurf, Aider) plus `setup.py` orchestrator usage. |
| **`.ai/human/`** | Human-authored rules, goals, and ADRs (**highest authority** — never overwritten if `status: human-authored`). |
| **`.ai/agent/`** | Agent-maintained token-efficient docs (`INDEX.md`, `handoff.md`, `architecture.md`, `plan.md`, `changelog.md`) kept 1:1 with the codebase. |
| **[`docs/src/content/docs/getting-started/setup-wizard.md`](./docs/src/content/docs/getting-started/setup-wizard.md)** | Complete reference for `setup.py` prompts, categorized menu, package managers, and CLI flags. |

### Quick `setup.py` Orchestrator Commands

```bash
python3 setup.py                                        # First time: full wizard; later: categorized menu (1-10)
python3 setup.py --status --json                        # Inspect config, PM, runtime mode, NDK, and .ai/ docs
python3 setup.py --ndk-version auto --yes               # Auto-detect valid NDK (skips broken folders) & patch Gradle
python3 setup.py --reanimated-cxx-dir D:/cxx/rnr --yes  # Fix Windows 260-char MAX_PATH Ninja error in Reanimated
python3 setup.py --ai-docs bootstrap --yes --json       # Update live .ai/agent/ docs & draft unset .ai/human/ docs
python3 setup.py --config setup.json --preset full --yes --json
```
