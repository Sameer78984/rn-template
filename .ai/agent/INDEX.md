---
owner: agent
sync: 1:1 with codebase
---

# Agent Docs Index (Read This First — Token-Efficient Router)

Do **not** ingest the entire repo into context. Load only the files required for your task.

## Startup Checklist (Every New Session)

1. Read `.ai/human/rules.md` and `.ai/human/goals.md` (highest authority — never overwrite if `status: human-authored`).
2. Read `.ai/agent/handoff.md` (where the last session left off).
3. Read **only** the task-specific files from the router table below.

## Dynamic Task Router

| If you are working on… | Read only these files |
| :--- | :--- |
| Project identity, PM, CI, or setup | `setup.py`, `env.ts`, `app.config.ts`, `package.json` |
| Routing / app shell / splash / theme | `src/app/_layout.tsx`, `src/components/ui/use-theme-config.tsx`, `src/lib/hooks/use-selected-theme.tsx`, `src/global.css` |
| Local storage / Expo Go vs MMKV | `src/lib/storage.tsx`, `.ai/human/decisions.md` |
| Auth & login flow | `src/features/auth/`, `src/app/login.tsx`, `src/lib/api/` |
| Onboarding | `src/features/onboarding/onboarding-screen.tsx`, `src/app/onboarding.tsx` |
| Feed / posts / React Query | `src/features/feed/`, `src/lib/api/` |
| Settings & language (i18n) | `src/features/settings/`, `src/lib/i18n/`, `src/translations/` |
| Shared UI components | `src/components/ui/index.tsx` + the specific component file |
| Tests | `src/lib/test-utils.tsx`, `jest.config.js`, `jest-setup.ts`, target `*.test.tsx` |
| CI/CD & GitHub Actions | `.github/workflows/`, `.github/actions/` |
| Active plan or past changes | `.ai/agent/plan.md`, `.ai/agent/architecture.md`, `.ai/agent/changelog.md` |

## 1:1 Sync Rule

After every meaningful code change, update:

- `.ai/agent/handoff.md` — current state & next step
- `.ai/agent/architecture.md` — if routes, modules, storage, or dependencies changed
- `.ai/agent/plan.md` — check off completed items / add new ones
- `.ai/agent/changelog.md` — append a single concise entry
- `.ai/agent/INDEX.md` — if new feature folders or key entry points were added
