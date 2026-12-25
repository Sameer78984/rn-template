# AGENTS.md — rn-template (Expo SDK 58)

Guide for AI coding agents working in this repository.

## Token-Efficient Context Loading (Start Here)

Do **not** ingest the whole repository into context. On every new session:

1. Read **`.ai/agent/INDEX.md`** to jump straight to only the files needed for your task.
2. Read **`.ai/human/rules.md`** and **`.ai/human/goals.md`** (highest authority).
3. Read **`.ai/agent/handoff.md`** to pick up exactly where the last session left off.
4. Run `python3 setup.py --status --json` before touching identity, package manager, storage mode, or Android NDK/CMake config.

## Two-Tier Dynamic Docs Protocol (`.ai/`)

| Tier | Path | Owner | Authority |
| :--- | :--- | :--- | :--- |
| **Human Docs** | `.ai/human/` (`rules.md`, `goals.md`, `decisions.md`) | Human | **Highest** — overrides codebase & agent docs. Never overwrite if `status: human-authored`. |
| **Agent Docs** | `.ai/agent/` (`INDEX.md`, `handoff.md`, `architecture.md`, `plan.md`, `changelog.md`) | Agent | **Live 1:1 mirror** of the codebase. |

### Bootstrap Rule (If Human Docs Are Unset)

If `.ai/human/rules.md` or `.ai/human/goals.md` still has `status: unset` (not yet written by a human), **draft best-practice defaults first**, set `status: agent-draft`, follow them, and briefly tell the human they are ready to review/edit.

### 1:1 Sync Rule (Every Meaningful Change)

Whenever you make a meaningful code or config change, update the relevant `.ai/agent/` file(s) in the same turn:

- `handoff.md` — current state, verification results, and exact next step
- `architecture.md` — if routes, modules, storage, or dependencies changed
- `plan.md` — check off completed items / add new ones
- `changelog.md` — append one concise row
- `INDEX.md` — if new feature folders or entry points were added

## Driving `setup.py` (Agent Orchestrator)

`setup.py` is a permanent, zero-dependency Python 3 orchestrator. Always prefer driving configuration changes through `setup.py` instead of hand-editing scattered config files.

```bash
# 1. Inspect current state (PM, mode, installed NDKs/CMakes, AI docs) as pure JSON
python3 setup.py --status --json

# 2. Inspect exact JSON schema accepted by --config
python3 setup.py --schema

# 3. Preview any change safely (no files modified, no installs run)
python3 setup.py --mode expo-go --pm bun --dry-run --yes --json

# 4. Apply configuration non-interactively from a JSON file
python3 setup.py --config setup.json --yes --json

# 5. Switch runtime mode (automatically swaps src/lib/storage.tsx, jest-setup.ts,
#    and removes/adds packages using the picked PM's native commands)
python3 setup.py --mode dev-build --pm bun --yes --json
python3 setup.py --mode expo-go --pm pnpm --yes --json

# 6. Configure Android NDK + Windows MAX_PATH CMake fix (split .cxx + CMAKE_OBJECT_PATH_MAX=200)
python3 setup.py --ndk-version auto --reanimated-cxx-dir "D:/cxx/rnr" --yes --json

# 7. Manage dynamic .ai/ docs (never overwrites status: human-authored)
python3 setup.py --ai-docs bootstrap --yes --json   # populate live .ai/agent/ + draft unset .ai/human/
python3 setup.py --ai-docs init --yes --json        # ensure .ai/ folders/files exist
python3 setup.py --ai-docs reset --yes --json       # reset .ai/agent/ (protects .ai/human/)

# 8. Full orchestrated setup (configure + install + verify + bootstrap AI docs)
python3 setup.py --name "MyApp" --package "com.acme.myapp" --pm pnpm --preset full --ai-docs bootstrap --yes --json
```

### Interactive Menu Categories (for human users)

Tell users they can re-run `python3 setup.py` anytime to open the 10-category menu:
`1` App Identity · `2` Store & Bundle IDs · `3` Expo/EAS Config · `4` Env & Branding · `5` Package Manager · `6` Runtime Mode (includes keep/remove inactive packages prompt) · `7` Android NDK & Windows MAX_PATH fix · `8` Template Cleanup · `9` AI Agent Docs · `10` Run Full Wizard.

### `setup.py` Edge Cases & Invariants

- **Pure JSON mode**: With `--json`, stdout contains **only** valid JSON (banners and summaries are suppressed).
- **Missing PM binary / install failure**: `run_step()` resolves binaries via `shutil.which()` (no `shell=True`), returning `returncode: 127` with exact manual commands instead of crashing.
- **Keep vs Remove inactive storage packages**: Interactive flows (`run_full_wizard` and Category `6`) prompt `remove_inactive_mode_pkgs` (default `True` = remove). Non-interactive `--yes` removes inactive packages by default.
- **Native PM commands**:
  - `pnpm`: `pnpm remove` / `pnpm add`
  - `npm`: `npm uninstall` / `npm install`
  - `yarn`: `yarn remove` / `yarn add`
  - `bun`: `bun remove` / `bun add`
- **Template packaging**: Do **not** commit or zip `.rn-template.json`.

## Mandatory Conventions

- **Imports**: Use `@/` path aliases (`@/components/ui`, `@/lib/storage`).
- **Navigation & Theming**: Import `Stack`, `ThemeProvider`, `DarkTheme`, `DefaultTheme`, and `useIsFocused` from **`expo-router`** (not `@react-navigation/native`).
- **Status Bar**: Root `<StatusBar style={theme.dark ? 'light' : 'dark'} />` + `SystemUI.setBackgroundColorAsync(theme.colors.background)` (do **not** pass removed `backgroundColor` prop to `expo-status-bar` v58).
- **SafeAreaView**: Always import `SafeAreaView` from `react-native-safe-area-context` (or `@/components/ui`).
- **SplashScreen**: Guard `SplashScreen.setOptions(...)` with `!isRunningInExpoGo()` from `'expo'`.
- **Storage (STRICT ISOLATION)**: Always import from `@/lib/storage` (`storage`, `isUsingMMKV`, `useStorageString`, `useStorageBoolean`, `getItem`, `setItem`, `removeItem`). **Never** put static `require('@react-native-async-storage/async-storage')` and `require('react-native-mmkv')` in the same file — Metro resolves all static `require()` calls at bundle time. Switch modes exclusively via `setup.py`.
- **Android Windows MAX_PATH**: Keep `-DCMAKE_OBJECT_PATH_MAX=200` (not `128` — `rngesturehandler_codegen`'s object dir is 138 chars, so `128` disables CMake MD5 hashing and causes Ninja >260-char failures).
- **Forms**: Use **TanStack Form + Zod**.
- **Testing**: With `@testing-library/react-native` v14, always `await render(...)` / `await setup(...)`.
- **Native folders**: Prefer Expo config plugins and `app.config.ts` (or `setup.py` Category `7` for NDK/CMake overrides) over manual edits to `android/` or `ios/`.
- **Commits**: Use **Conventional Commits** (`feat:`, `fix:`, `chore:`, `docs:`, `test:`, `refactor:`).

## Verification Commands

Run with the active package manager (`pnpm`, `npm`, `yarn`, or `bun`):

```bash
pnpm run type-check
pnpm run lint
pnpm run lint:translations
pnpm run test
pnpm run check-all
```

## Auth Provider & Reset Project

```bash
python3 setup.py --auth <custom|supabase|firebase|clerk> [--install] --yes --json
python3 setup.py --reset-project [--dry-run] --yes --json
```

- Active auth boilerplate lives in `src/lib/auth/provider.ts` (shared types in `src/lib/auth/types.ts`). Only the active SDK is imported.
- `scripts/reset-project.js` minimizes `src/app/(app)/` to Home + Settings and backs up replaced/removed files to `.template-backup/reset-project/`.

## Setup Orchestrator (`setup.py` + `orchestrator/`)

`setup.py` is a thin root entrypoint delegating to `orchestrator/cli.py`. Feature logic lives in stdlib-only modules under `orchestrator/` (`ui.py`, `pm.py`, `storage.py`, `auth.py`, `android.py`, `ai_docs.py`, `config.py`, `cli.py`). Auth switching completely isolates the active provider (`custom`, `supabase`, `firebase`, or `clerk`) and strips inactive OAuth handlers. See `orchestrator/README.md` before modifying setup behavior.
