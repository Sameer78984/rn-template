<p align="center">
  <img src="./assets/icon.png" alt="rn-template icon" width="120" />
</p>

# rn-template (Expo SDK 58)

A modern, production-ready React Native starter template maintained by **Sameer** for building cross-platform mobile apps with **Expo SDK 58**, **React Native 0.88**, **React 19.3**, **Expo Router**, **Uniwind (Tailwind CSS v4)**, **TypeScript**, and **pnpm**.

## Features

- **Latest Core Stack**: Expo SDK 58 (`~58.1.5`), React Native `0.88.2`, React `19.3.0`, Expo Router `~58.1.2`
- **Styling & UI**: Uniwind (`^1.14.1`) + Tailwind CSS `4.3.5`, `@gorhom/bottom-sheet`, `@shopify/flash-list`, `react-native-reanimated 4.7.1`, `react-native-worklets 0.13.3`
- **State & Data**: Zustand `^5.1.1`, TanStack React Query `^5.108.9`, TanStack React Form `^1.33.6`, Axios, Zod `^4.6.7`, MMKV `~4.3.2`
- **Internationalization**: `i18next` + `react-i18next` with English & Arabic (RTL) support
- **Interactive Setup**: Built-in zero-dependency `setup.py` wizard to rename and reconfigure the entire template from your terminal
- **CI/CD & Testing**: GitHub Actions workflows updated for **Node 22**, **actions v4**, EAS Build, Expo Doctor, ESLint, TypeScript, Jest, and Maestro E2E

## Requirements

- **Node.js** `>= 22.13.0`
- **pnpm** `>= 10`
- **Python 3** (for running `setup.py`)

## Quick Start

1. **Use this template** on GitHub (or clone it) and run the interactive setup wizard:

   ```bash
   python3 setup.py
   ```

   This interactively updates your:
   - App display name, Expo slug, and `package.json` name
   - Android package name & iOS bundle ID (`development`, `preview`, `production`)
   - Deep-link URL scheme
   - Expo account owner & EAS Project ID
   - API base URL (`.env`), version, GitHub repo URL, and brand background color
   - E2E workflow `APP_ID` values and translation welcome strings
   - Runtime mode: **Development Build** (MMKV + Nitro, default) or **Expo Go** (AsyncStorage adapter, no native rebuild)
   - Optional template cleanup (`.git` reset, removing `cli/` & `docs/`, swapping `README.md`, deleting `setup.py`)

   You can also preview changes without modifying files:

   ```bash
   python3 setup.py --dry-run
   python3 setup.py --mode expo-go     # Switch to Expo Go (AsyncStorage)
   python3 setup.py --mode dev-build   # Switch back to Dev Build (MMKV)
   ```

2. **Install dependencies** and verify your environment:

   ```bash
   pnpm install
   pnpm run doctor
   ```

3. **Link EAS** (if you left `EAS_PROJECT_ID` blank during setup):

   ```bash
   npx eas-cli init
   ```

4. **Prebuild & run**:

   ```bash
   pnpm run prebuild:development
   pnpm start
   ```

## Useful Scripts

| Command | Description |
| :--- | :--- |
| `pnpm run setup` | Run the interactive `setup.py` wizard |
| `pnpm start` | Start the Expo dev server |
| `pnpm run android` / `pnpm run ios` | Run native development builds |
| `pnpm run web` | Start Expo for Web (static output configured) |
| `pnpm run doctor` | Run `expo-doctor` dependency health check |
| `pnpm run check-all` | Run lint, type-check, translation lint, and Jest tests |
| `pnpm run build:preview:android` | Trigger EAS preview APK build |
| `pnpm run build:production:ios` | Trigger EAS production iOS build |

## What Was Modernized for Expo SDK 58

- Removed deprecated `react-native-edge-to-edge` and switched `FocusAwareStatusBar` to `StatusBar` from `expo-status-bar`.
- Removed deprecated `newArchEnabled: true` from `app.config.ts` and explicitly configured `web.output: 'static'`.
- Removed unused `react-native-url-polyfill` (Expo SDK 58 ships native `URL`/`URLSearchParams`), unused `@tanstack/zod-form-adapter`, deprecated `@types/i18n-js`, and superseded `eslint-plugin-react-compiler`.
- Updated `babel.config.js` to use `react-native-worklets/plugin` and fixed the `@env` alias to `./env.ts`.
- Updated `.github/` workflows & composite actions to **Node 22**, **actions v4**, and ESLint 9 flat-config flags.

## License

MIT © 2026 **Sameer**

Originally inspired by `obytes/react-native-template-obytes`, modernized and maintained by Sameer.
