---
name: ss-global-guidelines
description: Cross-stack engineering baseline for writing or changing production code in any language - how to read an existing codebase first, scope a change, handle errors, secrets, input validation, tests, logging, dependencies, commits, and what "done" means. Use alongside the stack-specific ss-* skills whenever implementing a feature, fixing a bug, refactoring, or scaffolding a new service or app, even if the user only says "build this" or "add an endpoint". Not needed for pure questions or prose.
---

# Global engineering guidelines

These rules hold across every stack. A stack skill (Java, Spring, React and so on) adds detail and wins where it is more specific. The repository's own conventions win over both, because consistency inside one codebase is worth more than any individual preference here.

## Team standards

Look for the project's own standards in `AGENTS.md` or the file it points to, and follow them. If there are none and the user is setting up a project or asks for shared standards, offer to create `AGENTS.md` from [assets/AGENTS.template.md](assets/AGENTS.template.md). Fill it from evidence in the repository, and ask about the rest instead of inventing choices.

## Before writing

1. Read the build file, the lint and format config, any `AGENTS.md`, other agent instruction file or `CONTRIBUTING.md`, and two or three files that do something similar. Take versions, naming, layering and test style from what you find.
2. State the behaviour you are changing in one sentence. If you can't, the request is ambiguous: ask when the answer changes the design, otherwise pick the conventional option and say which one you picked.
3. Find the code that already does part of this. Extending it usually beats adding a parallel version.

## Scope

- Change what the task needs and nothing else. Unrelated cleanup hides the real change from the reviewer; mention it instead.
- Add an abstraction when a second real caller exists. One implementation behind an interface "for flexibility" is cost with no return, except at a boundary you must fake in tests or swap by configuration.
- Prefer the platform and libraries already present. A new dependency needs a reason: what it saves, its maintenance state, its licence.

## Design

Aim for SOLID in object-oriented code, and for the same ideas at module level elsewhere. Each principle answers a problem you can point to:

| Principle | In practice | Sign that it is broken |
|---|---|---|
| Single responsibility | One reason to change per class or module | You need "and" to describe it; unrelated tests break together |
| Open-closed | A new case is a new type or entry, not another edit to a working branch | The same `switch` or `if` chain is edited in several places for each new case |
| Liskov substitution | A subtype keeps every promise of its parent | Overrides that throw "not supported", or callers that check the concrete type |
| Interface segregation | Callers depend only on the methods they use | Implementations full of empty methods |
| Dependency inversion | Business rules receive their collaborators and don't construct clients, clocks or repositories | A test needs a network, or patches a global |

These don't override the abstraction rule under Scope. Split or abstract when the sign is present, not in case it appears. Prefer composition to inheritance.

**Constants.** Give a repeated literal one named constant, named for its meaning (`MAX_LOGIN_ATTEMPTS`, not `THREE`), in the narrowest scope that covers its uses. Exceptions:

- **Equal by coincidence.** If two uses could change for different reasons, give each its own constant even though the values match today. Ask: "if this one changes, must the other?"
- **Clearer in place.** `0`, `1`, an empty string, a message used once, and expected values in tests, which should be spelled out so that a wrong constant is caught.
- **Differs by environment.** That is configuration, not a constant.

Before changing an existing shared constant, look at every use. If only some should change, split it.

## Correctness

- **Validate at the boundary, trust inside.** Parse external input (HTTP, messages, files, env) into typed values once. Repeated defensive checks deep in the code obscure which layer is responsible.
- **Make failure explicit.** Never swallow an exception. Either handle it with a real recovery, or let it propagate with context. Log an error once, at the place that handles it.
- **Every remote call gets a timeout.** Retry only idempotent operations, with a bounded count, exponential backoff and jitter. Unbounded retries turn a slow dependency into an outage.
- **Assume concurrency and redelivery.** Ask what happens if this runs twice, or twice at once. Enforce the answer with a constraint, a lock or an idempotency key, not with a prior read.
- **Money is decimal or integer minor units; time is stored as UTC instants.** Keep the zone separately when the local time itself matters, such as future appointments.

## Security

- Secrets come from the environment or a secret manager. Never commit them, log them, or put them in a client bundle. If you find one committed, tell the user it needs rotating, since deleting the line does not remove it from history.
- Parameterise queries and commands; encode output for its context.
- Authorise on the server for the specific object, not just the route. "Is logged in" does not answer "may read invoice 42".
- Give each credential, token and role the least access that works.
- Keep personal data out of logs, URLs and error messages.

## Tests

- Test behaviour through the public surface, so refactoring does not break tests.
- For a bug, write the failing test first; it proves you found the cause.
- Cover the main path, the boundaries, and each failure the code claims to handle.
- Use real infrastructure in containers for database and broker behaviour. Mocks only confirm your assumptions about them.
- Tests must be independent, with no fixed sleeps, no real network, and an injected clock and random source.

## Operability

- Structured logs with a correlation or trace ID. `INFO` marks business events, `ERROR` means someone should act.
- Expose rate, errors and duration for every entry point and every dependency.
- Schema, API and message changes must work with the previous version still running, because deployments overlap.
- Know how the change is turned off or rolled back.

## Comments, commits, docs

- Comments explain why: a constraint, a trade-off, a surprising workaround. Names and structure explain what.
- One logical change per commit, imperative subject, body explaining the reason.
- Update the README or runbook when setup, configuration or operation changes.

## Done means

- [ ] It builds, and formatter, linter and type checks pass.
- [ ] The relevant tests were run, and you saw them pass.
- [ ] Failure paths are handled, not only the main path.
- [ ] No secrets, debug output, commented-out code or stray TODOs.
- [ ] The summary says what changed, what was verified and how, and what was not verified.

Report the last item honestly. "Compiles, integration tests not run because Docker is unavailable" is useful; "should work" is not.
