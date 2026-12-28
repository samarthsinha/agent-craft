---
name: ss-skill-java
description: Expert modern Java (17, 21, 25 and later) - writing, refactoring, modernising and debugging production Java code, including design patterns, SOLID, records, sealed types, pattern matching, streams, virtual threads, concurrency, exceptions, collections, generics, null-safety, JVM performance, Maven or Gradle builds, and JUnit tests. Use whenever the task creates or edits .java files, a pom.xml or build.gradle, or involves a Java stack trace, thread dump, memory leak or GC problem, or Log4j, Logback or OpenTelemetry setup, even when the user doesn't say "best practices". For Spring-specific work also use ss-skill-spring.
---

# Java

Write Java that uses the current language for clarity, models the domain in types, and stays easy to debug in production.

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

## 2. Model the domain in types

- Use a `record` for immutable data. Validate in the compact constructor so that an invalid instance cannot exist, and copy collections with `List.copyOf`.
- Use a `sealed interface` plus records for a closed set of outcomes or states. Switch over it **without `default`**, so that adding a case becomes a compile error at every place that must handle it.
- Wrap identifiers and quantities that could be confused (`OrderId`, `Money`) instead of passing `String` and `long` around.
- Leave JPA entities as normal classes. Records cannot be entities, though they work well as projections and embeddables.

```java
public sealed interface PaymentResult {
    record Approved(String authCode) implements PaymentResult {}
    record Declined(String reason) implements PaymentResult {}
    record Unavailable(Duration retryAfter) implements PaymentResult {}
}

String describe(PaymentResult result) {
    return switch (result) {
        case PaymentResult.Approved(var code) -> "Approved: " + code;
        case PaymentResult.Declined(var reason) -> "Declined: " + reason;
        case PaymentResult.Unavailable(var wait) -> "Retry in " + wait.toSeconds() + "s";
    };
}
```

**Interfaces and patterns.** Add an interface where there are several implementations, a boundary to fake in tests, or a contract other modules depend on. A lone `OrderServiceImpl` behind `OrderService` adds nothing. Use a design pattern when the code already has the problem it solves, and prefer the modern form: a lambda is often the whole Strategy.

Read [references/design-and-patterns.md](references/design-and-patterns.md) before introducing or refactoring towards a pattern, when a class has grown several responsibilities, or when asked about Gang of Four patterns, SOLID or constants.

## 3. Everyday rules

**Nulls.** Return `Optional` from lookups that may find nothing. Don't use it for fields or parameters. Return empty collections, never `null`. Where the project uses JSpecify, put `@NullMarked` on the package and mark only the exceptions `@Nullable`.

**Exceptions.** Use unchecked exceptions for failures the caller cannot fix. Always pass the cause. Include the identifiers someone will need at 3 a.m. Never catch `Exception` merely to log and continue. When catching `InterruptedException`, either rethrow it or restore the flag with `Thread.currentThread().interrupt()`; otherwise shutdown hangs.

**Expected outcomes are not exceptions.** A declined card is a result, so return a sealed type. A lost connection is an exception.

**Streams.** Use them for transformations with no side effects. Use a loop when you need early exit with state, checked exceptions, or index arithmetic. Avoid `parallelStream()` in server code: it shares one common pool across the whole process. `Stream.toList()` returns an unmodifiable list.

**Values.** `BigDecimal` from a string or `valueOf`, compared with `compareTo`, because `equals` treats `1.0` and `1.00` as different. Use `java.time` and inject a `Clock` rather than calling `Instant.now()` in logic you need to test.

**Resources.** Use try-with-resources for everything `AutoCloseable`, including `Files.lines` and, from 21, `ExecutorService`.

**`var`.** Use it when the right-hand side makes the type obvious.

**Dependencies.** Constructor injection, `final` fields, no static mutable state.

**Logging.** SLF4J with placeholders, and the exception as the last argument: `log.error("Charge failed orderId={}", id, e)`. Never log secrets, tokens, whole request bodies or personal data. Read [references/logging-and-telemetry.md](references/logging-and-telemetry.md) when setting up Log4j or Logback, handling sensitive or user-supplied values in logs, or adding metrics and traces.

## 4. Concurrency

Choose the simplest option that works:

1. No sharing: immutable data and confinement.
2. `java.util.concurrent` types: `ConcurrentHashMap.computeIfAbsent`, `LongAdder`, `Semaphore`, `BlockingQueue`.
3. Explicit locks, held briefly and never across a remote call.

Use **virtual threads** for blocking I/O, one per task, never pooled. They don't speed up CPU-bound work. The former thread pool was also a concurrency limit, so protect downstream systems with a `Semaphore` or the connection pool size. On JDK 21 to 23, blocking inside `synchronized` pins the carrier thread, so use `ReentrantLock` around I/O; JDK 24 removed that restriction.

Read [references/concurrency-and-performance.md](references/concurrency-and-performance.md) when writing concurrent code, or when diagnosing latency, memory, GC, or thread problems.

## 5. Tests

JUnit with AssertJ, following whatever the project already uses. Name tests after behaviour (`rejectsOrderWhenStockIsInsufficient`). Use `@ParameterizedTest` for boundaries. Mock only types you own at architectural boundaries; construct value objects for real. Await asynchronous results with Awaitility, never `Thread.sleep`.

## 6. Build

- Use the wrapper (`./mvnw`, `./gradlew`) so everyone builds with the same version.
- Set `release`, not `source` and `target`; only `release` checks against the correct JDK API.
- Import a BOM for library families rather than listing versions one by one.
- Turn on `-Xlint:all`. Add Error Prone, SpotBugs or NullAway only if the team agrees to keep them passing.

## Before finishing

- [ ] Compiles at the project's release level with no new warnings.
- [ ] No `null` returned from a collection or `Optional` method.
- [ ] Every blocking call has a timeout, every resource is closed.
- [ ] `equals` and `hashCode` are consistent, and not based on mutable fields for keys.
- [ ] Shared mutable state is identified and its protection is evident.
- [ ] The tests ran.
