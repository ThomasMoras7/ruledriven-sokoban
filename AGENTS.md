# Agent instructions

Start here. This file is the entry point and the redirect guide.

## Project documents

| File | Role |
|---|---|
| `docs/software-dev-document.md` | Source of truth: vision, scope, stack, features, procedure |
| `docs/DECISIONS.md` | Decisions taken when the code or reality differs from the SDD |
| `docs/LEARNINGS.md` | Technical problems and pitfalls found |
| `docs/feedback*.md` | Local review feedback |
| `README.md` | Setup, API and test commands |

The files in `docs/` are local only and stay out of git: the SDD, `DECISIONS.md`, `LEARNINGS.md` and feedback files. Do not ignore the `docs/` folder itself.

## Workflow

- Read the SDD first. It is the source of truth.
- If the code or reality differs from the SDD, write the decision in `docs/DECISIONS.md` first, then update the SDD.
- When you find a technical problem or pitfall, record it in `docs/LEARNINGS.md`.
- Feedback files are review data. Timestamp the title and the file name when you read them (`HHMMSS`), then apply them.
- Keep commits small and regular: one commit per logical change.
- Several agents may work at the same time. Each agent works on its own branch; merge later and keep the history. Declare each agent's intent, scope and branch below before it starts.

## Agents

No parallel agent is active.

## UI text

- Keep the interface text to control labels and results.
- Do not add taglines, hints, or text that explains what the board shows.

## Commits

- Never add `Co-Authored-By`, `Generated with` or any other AI attribution to a commit message.
- Make one commit per logical change. Do not commit a whole feature in a single commit.
- Write the subject in English, in the imperative, as `type(scope): summary`.
- Use `feat`, `fix`, `build`, `docs`, `test` or `chore` as the type.
- Explain why the change is needed in the body.
- Check the changed part before you commit. Do not commit broken code.
- Do not push unless the user asks.
- Keep local review feedback files out of git.
