---
name: ss-skill-java
description: Expert modern Java (17, 21, 25 and later) - writing, refactoring, modernising and debugging production Java code, including design patterns, SOLID, records, sealed types, pattern matching, streams, virtual threads, concurrency, exceptions, collections, generics, null-safety, JVM performance, Maven or Gradle builds, and JUnit tests. Use whenever the task creates or edits .java files, a pom.xml or build.gradle, or involves a Java stack trace, thread dump, memory leak or GC problem, or Log4j, Logback or OpenTelemetry setup, even when the user doesn't say "best practices". For Spring-specific work also use ss-skill-spring.
---

# Java

Write the simplest Java that uses the current language well and stays easy to debug in production.

**Project rules first.** Follow the repository's `AGENTS.md` and existing conventions where they differ from this skill. If ss-global-guidelines is available and not yet loaded, read it too: it holds the shared rules on scope, errors, security, tests and what counts as done.

## 1. Establish the version first

Read `maven.compiler.release`, `<java.version>`, or the Gradle toolchain. The language level decides what you may use. Don't raise it as a side effect of another task.

| Release | Status (verified December 2026) | What it makes available without preview |
|---|---|---|
| 17 LTS | Common minimum | Records, sealed types, `instanceof` patterns, text blocks, switch expressions |
| 21 LTS | Widely deployed | Virtual threads, `switch` patterns, record patterns, sequenced collections |
| 25 LTS | Default for new projects | Scoped values, stream gatherers, unnamed `_`, flexible constructor bodies, module imports |
| 27 | Latest feature release | Suitable only for teams that upgrade every six months |

**Structured concurrency (`StructuredTaskScope`) is still a preview API in 27**, and its shape changed between releases. Don't put it in production code unless the project already runs with `--enable-preview`.

## 2. Prefer the smallest design that works

- Solve today's case. Two stable branches need an `if` or `switch`, not a Strategy. One implementation needs no interface, unless it is a boundary that tests must fake or another module depends on.
- Use a `record` for immutable data, and validate in its compact constructor. Copy collections with `List.copyOf`.
- Use a `sealed interface` with records for a closed set of outcomes. Switch over it **without `default`**, so that a new case is a compile error everywhere it must be handled.
- An expected outcome, such as a declined card, is a return value. A lost connection is an exception.
- JPA entities stay normal classes. Records suit projections and embeddables.

Read [references/design-and-patterns.md](references/design-and-patterns.md) when refactoring towards a pattern, splitting a class with several responsibilities, or asked about Gang of Four patterns, SOLID or constants.

## 3. Mistakes that pass review

| Code | What goes wrong | Instead |
|---|---|---|
| `catch (InterruptedException e)` that only logs | Shutdown hangs | Rethrow, or restore the flag with `Thread.currentThread().interrupt()` |
| `BigDecimal.equals` | `1.0` and `1.00` differ | `compareTo` |
| `parallelStream()` or `supplyAsync(blockingCall)` in a server | Starves one pool shared by the whole process | A loop, or pass an executor |
| Replacing a thread pool with virtual threads | The pool was also the limit that protected the database or remote service | Add a `Semaphore`, or rely on a connection pool limit |
| `synchronized` around I/O on JDK 21 to 23 | Pins the carrier thread. JDK 24 removed this | `ReentrantLock` |
| `Files.lines(path)` left open | Leaks a file handle | try-with-resources |
| Changing a public `static final` value in a library | Callers keep the old value until recompiled | A method, if the value may change |
| `Instant.now()` in logic | Can't be tested | Inject a `Clock` |

Read [references/concurrency-and-performance.md](references/concurrency-and-performance.md) when writing concurrent code, or diagnosing latency, memory, GC or thread problems.

## 4. Logging

SLF4J with placeholders, and the exception as the last argument. Never log secrets, tokens, request bodies or personal data.

Read [references/logging-and-telemetry.md](references/logging-and-telemetry.md) before configuring Log4j or Logback, masking sensitive values, logging anything a user supplied, or adding metrics and traces. Encoding only the message, and masking cards with one regular expression, both leave gaps that it covers.

## 5. Tests and build

- Follow the project's libraries. Use `@ParameterizedTest` for boundaries, and Awaitility rather than `Thread.sleep`.
- Mock only types you own at architectural boundaries.
- Use the wrapper (`./mvnw`, `./gradlew`). Set `release`, not `source` and `target`; only `release` checks against the right JDK API.

## Before finishing

- [ ] Compiles at the project's release level with no new warnings.
- [ ] Every type and layer you added is needed by this change.
- [ ] Every blocking call has a timeout, and every resource is closed.
- [ ] Shared mutable state is identified and its protection is evident.
- [ ] The tests ran.
