# agent-craft

Eighteen skills that give any coding agent professional engineering, design and review practices.

They follow the open [Agent Skills](https://agentskills.io) format, using only standard fields and plain Markdown. Nothing in them depends on one agent, model or vendor.

## Skills

| Category | Skill | Use it for |
|---|---|---|
| foundation | `ss-global-guidelines` | Baseline for all code: scope, errors, security, tests, definition of done |
| git | `ss-skill-git` | Commits, pull requests, conflicts, history rewriting, recovery, leaked secrets |
| backend | `ss-skill-java` | Modern Java, design patterns, SOLID, concurrency, Log4j and telemetry, JVM diagnosis |
| backend | `ss-skill-spring` | Spring Boot 3 and 4, components, Lombok, Data, Security, Batch, Cloud, WebFlux, Integration, testing, migration |
| backend | `ss-skill-databases` | PostgreSQL, MongoDB, ACID and replication, denormalisation, caching, safe migrations |
| backend | `ss-skill-event-driven` | Kafka, RabbitMQ, ActiveMQ and Artemis, SQS, SNS, EventBridge |
| frontend | `ss-skill-javascript` | HTML, CSS, JavaScript, TypeScript, accessibility, performance |
| frontend | `ss-skill-react-nextjs` | React 19, Next.js App Router |
| devops | `ss-skill-devops` | CI/CD, containers, Kubernetes, Terraform, SLOs, incidents |
| security | `ss-skill-ai-security` | Prompt injection, agent and MCP permissions, RAG isolation, red teaming |
| design | `ss-skill-ux-design` | UX, visual direction, design systems, HTML prototypes |
| architect | `ss-system-architect` | System design comparing at least three options, diagrams, ADRs, architecture reviews |
| quality | `ss-quality-reviewer-be` | Backend code review |
| quality | `ss-quality-reviewer-fe` | Frontend code review |
| quality | `ss-quality-reviewer-db` | Review of database calls, with ranked optimisations |
| quality | `ss-quality-qa` | Script-first integration and end-to-end testing with JUnit and Playwright |
| eval-writer | `ss-eval-writer` | Evals for prompts, agents, RAG and skills |
| harness-creator | `ss-agentic-harnessing` | Agent loops, tools, context, safety, repository setup |

## Install

```bash
scripts/install.sh
```

This installs every skill for all your projects, in both places agents look:

| Folder | Read by |
|---|---|
| `~/.agents/skills` | Codex, Cursor, Gemini CLI, GitHub Copilot, OpenCode and others using the shared folder |
| `~/.claude/skills` | Claude Code |

Some agents read both folders. The copies are identical, but if one lists a skill twice, use `--agent shared` or `--agent claude` to install only one.

Some skills, in one project, so that the team gets them from version control:

```bash
scripts/install.sh --project ~/code/shop backend ss-quality-reviewer-be
```

An agent with its own folder:

```bash
scripts/install.sh --dir ~/.my-agent/skills
```

`--link` creates symlinks, so edits in this repository apply immediately. An existing skill that differs is never replaced without `--force`, which backs it up first.

**Agents without skills support.** Add a line to the instruction file the agent does read, usually `AGENTS.md`: "Before backend Java work, read `.agents/skills/ss-skill-java/SKILL.md`."

**Claude Code plugins (optional).** `.claude-plugin/marketplace.json` also offers each category as a plugin. It is packaging only, and the skills don't need it. Don't combine it with the script.

## Set your team's standards

The skills hold general best practice. Your own decisions, such as build tool, versions, naming and test expectations, belong in each project's `AGENTS.md`, which most agents read in every session:

```bash
cp skills/foundation/ss-global-guidelines/assets/AGENTS.template.md ~/code/shop/AGENTS.md
```

Then replace each `<placeholder>`. To make agents write code like yours, list a few of your own files under "Code to imitate". If an agent reads a different file, make that file a symlink to `AGENTS.md`. Every coding skill tells the agent that project rules win over its own advice.

## Use

Start a new session. Skills load when a request matches their description. You can also name one: "Use ss-system-architect to design a booking platform". Many agents have a shortcut such as `/ss-system-architect` or `$ss-system-architect`.

## Layout

```
skills/<category>/<skill>/
  SKILL.md           instructions; the description decides when it loads
  references/        detail, read only when needed
  assets/ scripts/
  evals/             test tasks (evals.json) and loading checks (triggers.json); not installed
```

A skill must be a folder containing `SKILL.md`. A loose `ss-skill-java.md` isn't recognised as a skill.

## Change or add a skill

1. Edit `SKILL.md`, or create `skills/<category>/<name>/SKILL.md` with `evals/evals.json` and `evals/triggers.json`. A new category also needs an entry in `.claude-plugin/marketplace.json`.
2. Write for any agent: describe the action ("run the tests", "take a screenshot"), not a product's tool names.
3. Check it (needs `pip install pyyaml`). This also rejects vendor names inside skills:

```bash
python3 scripts/validate.py
```

4. Measure the effect. In each agent you support, run the prompts from `evals/evals.json` in clean sessions with and without the skill, then grade both against the assertions. Use `evals/triggers.json` to check that the skill loads when it should, and only then. These are ordinary, billed agent runs.

Version-specific facts were checked in December 2026. They go stale quickly, so review them every three months: search for "December 2026" and "verified", and compare with Maven Central, npm, OWASP and the vendors' release notes.

## License

[MIT](LICENSE)
