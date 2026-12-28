# <Project name>

<One sentence: what this is and who uses it.>

<!--
How to use this template
1. Copy it to the repository root as AGENTS.md.
2. Replace every <placeholder>. Delete lines that don't apply; an unfilled placeholder misleads agents.
3. Keep it under about 150 lines. It loads into every session.
-->

## Rules for every change

- Read similar existing code before writing. This file and the code here win over general guidance in any skill.
- Change only what the task needs.
- Validate external input at the boundary. Never swallow errors.
- Every remote call has a timeout. Retry only idempotent operations.
- Authorise access to the specific object on the server.
- Never commit or log secrets or personal data.
- Run `<check command>` before finishing. Report what was verified and what was not.
- Ask before: adding a dependency, changing a public contract, running a migration, deleting data, deploying.

For more detail use the skill `ss-global-guidelines`, plus the ss-* skill for the stack in use.

## Commands

- Set up: `<command>`
- Run locally: `<command>`
- Test one file: `<command>`
- Check everything: `<command>`

## Our choices

| Topic | Choice |
|---|---|
| Language and version | <e.g. Java 25> |
| Build tool | <Maven or Gradle> |
| Framework and version | <e.g. Spring Boot 4.2> |
| Database and migrations | <e.g. PostgreSQL 19, Flyway> |
| Messaging | <e.g. Kafka, topics named domain.event.v1> |
| Frontend | <e.g. Next.js 16, Tailwind 4> |
| Cloud and deployment | <e.g. AWS, ECS> |
| Formatter and linter | <tools; config is the source of truth> |
| Test tools and expected coverage | <e.g. JUnit, Testcontainers; every bug fix has a test> |
| Logging, metrics, tracing | <e.g. JSON logs, OpenTelemetry> |
| API style and errors | <e.g. REST, Problem Details with a code field> |
| Branches and commits | <e.g. short-lived branches, Conventional Commits> |
| Design system | <path to DESIGN.md, or none> |

## Code to imitate

New code should look like these. Read the matching one first.

- `<path to a service class>`: <what is typical about it>
- `<path to a test>`: <naming, fixtures, assertion style>

## Layout

- `<path>`: <what it owns, and what must not depend on it>

## Conventions that differ from the usual

- <Rule, and the reason>

## Hazards

- `<path or command>`: <what goes wrong, and what to do instead>
