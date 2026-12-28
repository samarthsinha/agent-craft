# Preparing a repository for coding agents

Whatever helps a new colleague helps an agent: one-command setup, fast tests, clear errors. Fix those before writing instructions.

## Contents
- Which mechanism to use
- AGENTS.md
- Skills
- Hooks
- Permissions
- Checking that it works

## Which mechanism to use

| Requirement | Mechanism |
|---|---|
| Facts needed in every session | `AGENTS.md` |
| Rules for certain directories or file types | Nested file, or path-scoped rules |
| Knowledge or procedure needed sometimes | Skill |
| Must happen **every time** | Hook or CI |
| Must **never** happen | Permission rule, sandbox, branch protection |
| Isolated specialist work | Sub-agent |
| Access to an external system | MCP server or CLI |

## AGENTS.md

`AGENTS.md` is the instruction file most coding agents share. It loads into every session, so each line must earn its place. Aim for under 150 lines. Include what can't be deduced from the code.

```markdown
# <Project>
<One sentence: what it is and who uses it>

## Commands
- Setup: `make setup`
- Test one file: `./mvnw test -Dtest=OrderServiceTest`
- Check everything before finishing: `make check`

## Layout
- `services/orders`: owns the order lifecycle; others must use its API

## Conventions that differ from the usual
- Money is `long` minor units everywhere, never BigDecimal

## Hazards
- `db/migration`: applied files must not be edited; add a new one
- `make deploy` affects production; never run it unasked
```

Omit generic advice, style rules that a formatter enforces, and long explanations; link to those. Add a line when an agent makes the same mistake twice, and delete lines that no longer matter.

If an agent reads a different file name, keep the content in `AGENTS.md` and make the other file a symlink to it, or a one-line import if the agent supports imports. Two hand-maintained copies will drift.

## Skills

- Follow the open Agent Skills format (agentskills.io): one folder per skill containing `SKILL.md`. Put it in `.agents/skills/`, which most agents scan, and use only standard frontmatter fields so that it stays portable. The description decides when it loads: say what it does and when to use it, in words users type.
- Keep the body under 500 lines, with detail in `references/` and repeatable operations in `scripts/`.
- Explain reasons, so the agent can handle cases you didn't foresee.
- Test with and without it.

## Hooks

Hooks run deterministically, whatever the model decides. Not every agent supports them, so put the essential checks in a script that a hook, a Git hook and CI can all call. Common uses:

- After an edit: format and lint that file.
- Before a command: block dangerous ones, with a message suggesting the alternative.
- Before stopping: run quick checks and return failures.

Keep them fast, and make output short on success. A hook runs with your permissions, so review it like any code. Pattern matching on commands is easy to evade, so use it to catch mistakes and rely on sandboxing for security. Event names and formats differ between agents, so check the documentation of the one in use.

## Permissions

Allow routine safe commands such as tests and linting, so that prompts keep their meaning. Deny reading `.env` and credential files. Require confirmation for pushing, deploying, and changing infrastructure or data. Give agents separate credentials without production access.

## Checking that it works

Give a fresh session three typical tasks. Observe where it searches for long, guesses a command or breaks a convention. Each of those is a gap in the harness. Repeat after large changes.
