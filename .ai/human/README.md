# Human-Authored Documentation (Highest Authority)

Files in `.ai/human/` are owned by humans and **override** everything in `.ai/agent/`.

## Authority Order

1. `.ai/human/*` — **Highest authority** (product rules, constraints, ADRs, boundaries)
2. **Codebase** — Source of truth for current implementation
3. `.ai/agent/*` — Live, token-efficient map maintained by agents 1:1 with the codebase

## Rules for AI Agents

- **Never silently overwrite** a file whose frontmatter says `status: human-authored`.
- If a file says `status: unset` or `status: agent-draft`, you may draft best-practice defaults **once** (setting `status: agent-draft`) so work isn't blocked, and remind the human to review it.
- If a conflict arises between `.ai/human/*` and the existing code, **stop and flag the conflict** rather than guessing.
