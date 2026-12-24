# AGENTS.md — rn-template (Expo SDK 58)

Guide for AI coding agents working in this repository.

## Token-Efficient Context Loading (Start Here)

Do **not** ingest the whole repository into context. On every new session:

1. Read **`.ai/agent/INDEX.md`** to jump straight to only the files needed for your task.
2. Read **`.ai/human/rules.md`** and **`.ai/human/goals.md`** (highest authority).
3. Read **`.ai/agent/handoff.md`** to pick up exactly where the last session left off.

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

## Setup Orchestrator (`setup.py`)

`setup.py` is a zero-dependency Python 3 orchestrator that stays permanently in the repo. Always inspect state before modifying project identity, package manager, or config.

```bash
# Inspect current state + AI docs status as JSON (read-only)
python3 setup.py --status --json

# Print JSON schema for --config files
python3 setup.py --schema

# Apply configuration non-interactively from a JSON file
python3 setup.py --config setup.json --yes --json

# Manage dynamic .ai/ docs (never overwrites status: human-authored)
python3 setup.py --ai-docs bootstrap --yes --json   # populate live .ai/agent/ + draft unset .ai/human/
python3 setup.py --ai-docs init --yes --json        # ensure .ai/ folders/files exist
python3 setup.py --ai-docs reset --yes --json       # reset .ai/agent/ (protects .ai/human/)

# Full orchestrated setup (configure + install + verify + bootstrap AI docs)
python3 setup.py --name "MyApp" --package "com.acme.myapp" --pm pnpm --preset full --ai-docs bootstrap --yes --json
```

**Important**: Do **not** commit `.rn-template.json` when packaging this repository as a reusable template.

## Mandatory Conventions

- **Imports**: Use `@/` path aliases (`@/components/ui`, `@/lib/storage`).
- **Navigation & Theming**: Import `Stack`, `ThemeProvider`, `DarkTheme`, `DefaultTheme`, and `useIsFocused` from **`expo-router`** (not `@react-navigation/native`).
- **SafeAreaView**: Always import `SafeAreaView` from `react-native-safe-area-context` (or `@/components/ui`).
- **SplashScreen**: Guard `SplashScreen.setOptions(...)` with `!isRunningInExpoGo()` from `'expo'`.
- **Storage**: Always import from `@/lib/storage` (auto-detects Expo Go `AsyncStorage` ↔ native/prod `react-native-mmkv`).
- **Forms**: Use **TanStack Form + Zod**.
- **Testing**: With `@testing-library/react-native` v14, always `await render(...)` / `await setup(...)`.
- **Native folders**: Do not edit `android/` or `ios/` directly; use Expo config plugins and `app.config.ts`.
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
