---
status: unset
owner: human
priority: highest
---

# Project Rules & Constraints

> **Human-authored file (highest authority).**
> Edit this file with your team's rules and set `status: human-authored` above.
> If left as `status: unset`, an AI agent may bootstrap best-practice defaults here (marked `status: agent-draft`) for you to review.

## Non-Negotiable Rules

- Keep changes minimal, focused, and typed (strict TypeScript).
- Always run `type-check`, `lint`, `lint:translations`, and `test` before handing off work.
- Use Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`).
- Keep `.ai/agent/` synchronized 1:1 with meaningful codebase changes.

## Protected Areas (Ask Before Editing)

- `app.config.ts` / `env.ts` (store IDs, schemes, EAS config)
- `.github/workflows/` (CI/CD pipelines)
- `src/lib/storage.tsx` (auto-switching Expo Go ↔ MMKV adapter)

## Architectural Preferences

- <!-- Add your own preferences here (e.g. styling rules, API conventions, state rules) -->
