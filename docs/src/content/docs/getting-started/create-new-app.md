---
title: Create a new app
description: Initialize a new React Native app from rn-template (Expo SDK 58) using setup.py.
---

## Requirements

- **Node.js** `>= 22.13.0`
- **pnpm** `>= 10`
- **Python 3**

## 1. Use the template

Click **Use this template** on GitHub (or clone your repository) and move into the project directory:

```bash
git clone https://github.com/<your-username>/<your-app>.git
cd <your-app>
```

## 2. Run the interactive setup wizard

```bash
python3 setup.py
```

The wizard updates your app name, slug, Android package name, iOS bundle ID, deep-link URL scheme, Expo account owner, EAS Project ID, `.env` API URL, brand background color, translations, and E2E workflow `APP_ID` values.

Preview changes without writing files:

```bash
python3 setup.py --dry-run
```

## 3. Install dependencies & verify

```bash
pnpm install
pnpm run doctor
```

## 4. Link EAS & run

```bash
npx eas-cli init
pnpm run prebuild:development
pnpm start
```

## Runtime Modes: Development Build vs Expo Go

`rn-template` uses **MMKV** (`react-native-mmkv` + `react-native-nitro-modules`) by default for fast synchronous storage, which requires an Expo **Development Build**.

If you want to preview and develop directly in **Expo Go** without native rebuilds, run:

```bash
python3 setup.py --mode expo-go
pnpm install
pnpm start
```

This swaps `src/lib/storage.tsx` to an in-memory-cached **AsyncStorage** adapter, updates the three storage hooks (`useIsFirstTime`, `useSelectedTheme`, `useSelectedLanguage`), and updates `package.json` and `jest-setup.ts`. Switch back to native MMKV anytime with:

```bash
python3 setup.py --mode dev-build
pnpm install
```
