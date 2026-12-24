---
title: Interactive Setup Wizard (setup.py)
description: Complete reference for every prompt, categorized menu option, CLI flag, package manager option, and file modified by setup.py.
---

`setup.py` is a **zero-dependency Python 3 script** that configures `rn-template` interactively from your terminal. It stays permanently in the repository so you can re-run it safely whenever needed.

## Running the Wizard

Interactive mode:

```bash
python3 setup.py
```

Preview changes without modifying any files:

```bash
python3 setup.py --dry-run
```

Force the full sequential wizard even after initialization:

```bash
python3 setup.py --full
```

## First-Time vs Subsequent Launches

`setup.py` tracks whether your project has already been initialized in `.rn-template.json`:

- **First-time launch** (no `.rn-template.json`, or `--full`): Runs the full sequential wizard showing every prompt in order, then saves `.rn-template.json` when you apply changes.
- **Subsequent launches** (`.rn-template.json` exists, no CLI overrides): Opens a **categorized Configuration Menu** displaying your current values so you can update only what you want:
  1. **App Identity** — Display name, slug, version, and URL scheme
  2. **Store & Bundle IDs** — Android package name and iOS bundle identifier
  3. **Expo / EAS Config** — Expo account owner and EAS Project ID
  4. **Env & Branding** — API base URL, GitHub repo URL, and splash/adaptive icon background color
  5. **Package Manager** — Switch between `pnpm`, `npm`, `yarn`, and `bun`, and optionally delete other PM files
  6. **Template Cleanup** — Reset `.git`, remove `cli/` & `docs/`, or swap `README.md`
  7. **Run Full Wizard** — Walk through all options in sequence again
  0. **Exit**

Passing CLI override flags (for example, `--name`, `--package`, `--pm`, `--yes`, or `--full`) bypasses the category menu and runs the full wizard directly.

## What `setup.py` Prompts For

| Prompt | Default / Validation | Files Updated |
| :--- | :--- | :--- |
| **App display name** | Current `NAME` | `env.ts`, `src/translations/en.json`, `src/translations/ar.json` |
| **Expo slug / package name** | Kebab-case from name | `package.json`, `app.config.ts` |
| **Android package name** | Reverse-DNS (`com.org.app`) | `env.ts` (`development`, `preview`, `production`), `package.json`, `.github/workflows/e2e-*.yml` |
| **iOS bundle identifier** | Defaults to Android package | `env.ts` (`development`, `preview`, `production`) |
| **Deep-link URL scheme** | Lowercase alphanumeric | `env.ts` (`development`, `preview`, `production`) |
| **Expo account owner** | Optional | `app.config.ts` |
| **EAS Project ID** | UUID or blank (`eas init` later) | `app.config.ts` |
| **Initial app version** | Semver (`1.0.0`) | `package.json` |
| **API base URL** | `http://` or `https://` | `.env` (`EXPO_PUBLIC_API_URL`) |
| **GitHub repository URL** | Optional | `package.json` (`repository.url`) |
| **Brand background color** | 6-digit hex (`#0E1629`) | `app.config.ts` (splash & Android adaptive icon) |
| **Preferred package manager** | `pnpm` / `npm` / `yarn` / `bun` | `package.json` scripts & `packageManager`, creates config file |
| **Delete other PM files?** | `y/N` | Removes unused lockfiles & configs |
| **Runtime mode** | Auto (Expo Go ↔ MMKV) | See Storage section below |
| **Reset `.git` history** | `y/N` (Windows read-only safe) | Deletes `.git` & runs `git init -b main` |
| **Remove `cli/` and `docs/`** | `y/N` | Deletes template documentation folders |
| **Replace `README.md`** | `y/N` | Moves `README-project.md` → `README.md` |

## Package Manager Handling

Choosing a package manager updates `package.json` (`packageManager`, `preinstall` `only-allow`, `prebuild`, and all script runners) and ensures its config file exists:

- **pnpm**: Ensures `.npmrc` (`node-linker=hoisted`) exists and uses `pnpm-lock.yaml`.
- **npm**: Ensures `.npmrc` exists and uses `package-lock.json`.
- **yarn**: Creates `.yarnrc.yml` with `nodeLinker: node-modules` (required for Expo / React Native with Yarn Berry).
- **bun**: Creates `bunfig.toml` with peer dependency auto-resolution.

When asked **"Delete config/lock files for package managers other than `<pm>`?"**, answering `y` removes unused files from: `.npmrc`, `.yarnrc.yml`, `bunfig.toml`, `pnpm-lock.yaml`, `package-lock.json`, `yarn.lock`, `bun.lock`, and `bun.lockb`.

## Storage Auto-Detection (Expo Go vs Production)

`src/lib/storage.tsx` automatically chooses the storage backend at runtime using `expo-constants`:

- **Expo Go** (`ExecutionEnvironment.StoreClient`): Uses `@react-native-async-storage/async-storage` with an in-memory `Map` cache so you can preview immediately with `start`.
- **Native / Production Builds** (`prebuild` / `eas build`): Lazily loads native `react-native-mmkv` + `react-native-nitro-modules` for full synchronous speed.

Always import `storage`, `getItem`, `setItem`, `removeItem`, `useStorageString`, and `useStorageBoolean` from `@/lib/storage`.

## Windows Compatibility

`setup.py` uses `rmtree_force()` to clear read-only file attributes (such as `.git/objects/*` on Windows) before deleting directories, supporting both Python 3.12+ (`onexc`) and older Python 3 (`onerror`).

## CLI Flags (Non-Interactive / CI)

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

Available flags: `--name`, `--slug`, `--package`, `--bundle-id`, `--scheme`, `--owner`, `--eas-project-id`, `--version`, `--api-url`, `--repo-url`, `--bg-color`, `--pm`, `--delete-other-pm-files`, `--mode`, `--reset-git`, `--remove-cli-docs`, `--replace-readme`, `--full`, `--status`, `--schema`, `--config`, `--preset`, `--install`, `--verify`, `--json`, `--dry-run`, and `-y`/`--yes`.

## Agentic & Orchestrator Mode

`setup.py` can be driven end-to-end by any AI coding agent or CI pipeline:

```bash
# Inspect current project config & state as JSON
python3 setup.py --status --json

# Print JSON schema for --config files
python3 setup.py --schema

# Apply configuration from a JSON file and run install + verify
python3 setup.py --config setup.json --preset full --yes --json

# Preview a JSON config without modifying files
python3 setup.py --config setup.json --dry-run --json
```

Orchestrator flags:

- `--status` — Show current project configuration, active package manager, Node version, and initialization state.
- `--schema` — Print the JSON schema for `--config` files.
- `--config <path>` — Apply configuration values from a JSON file.
- `--preset {minimal,standard,full}` — `full` automatically enables `--install` and `--verify`.
- `--install` — Run the active package manager's install command after updating files.
- `--verify` — Run `type-check`, `lint`, `lint:translations`, and `test` after updating files.
- `--json` — Emit machine-readable JSON output for agents and automation.

Repository agent guidance is included in `AGENTS.md`, `claude.md`, `.github/copilot-instructions.md`, and `.cursor/rules/rn-template.mdc`.
