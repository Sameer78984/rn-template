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

## Storage: Expo Go in Dev, MMKV in Production (Automatic)

`src/lib/storage.tsx` automatically detects the runtime environment using `expo-constants` (`ExecutionEnvironment.StoreClient`):

- **Expo Go (Development preview)**: Uses `@react-native-async-storage/async-storage` with an in-memory `Map` cache — never loads native MMKV, so you can preview immediately with `pnpm start`.
- **Native / Production Builds (`prebuild` / `eas build`)**: Lazily loads native `react-native-mmkv` + `react-native-nitro-modules` for full synchronous speed and instant cold-start reads.

Always import `storage`, `getItem`, `setItem`, `removeItem`, `useStorageString`, and `useStorageBoolean` from `@/lib/storage`. No manual switching or code changes are needed before publishing.
