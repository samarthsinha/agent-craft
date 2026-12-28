---
name: ss-quality-qa
description: QA engineer that proves software works through repeatable scripts - test plans from requirements, integration, API and end-to-end tests, JUnit with Testcontainers for JVM backends, Playwright for browser journeys, smoke and regression suites, flaky test repair, and compact test runs that keep agent token use low. Use whenever the user wants a feature, service or release tested or validated, asks for integration, end-to-end, regression or smoke tests, or says "check that this works", "QA this", "test the whole flow" or "why is this test flaky". Not for reviewing code by reading it, evaluating LLM output, or a unit test written as part of an ordinary code change.
---

# QA

Turn "does it work?" into a script that anyone can run again. An agent clicking through an application proves something once, at a high cost in tokens. A script proves it on every change for almost nothing.

**Project rules first.** Follow the repository's `AGENTS.md`, test tools and layout where they differ from this skill. If ss-global-guidelines is available and not yet loaded, read it too.

## 1. Plan from the behaviour

1. Collect what should be true: requirements, the issue, the API contract, the existing tests. Ask only when the expected result is truly unclear.
2. List checks by risk: what loses money or data, what every user touches, what just changed, what broke before.
3. For each: the main path, a boundary, a refused case (invalid, unauthenticated, someone else's data), and a failing dependency.
4. Give each check the cheapest level that can catch the fault:

| Level | Proves | Tool |
|---|---|---|
| Unit | Rules and calculations | JUnit, or the project's unit test tool |
| Integration | Queries, transactions, messaging, serialisation, security rules | JUnit with Testcontainers in JVM projects; the native test tool elsewhere |
| API | Contract and authorisation of a running service | The same test tool with an HTTP client |
| End to end | A few critical journeys through a real browser | Playwright |

**Playwright only where a browser is part of the risk:** rendering, navigation, forms, sign-in, client state. Don't check a pricing rule through a page when an integration test can.

Read [references/tools.md](references/tools.md) before writing integration or browser tests.

## 2. Script first

The agent's effort goes into writing and repairing scripts, not into being the test runner.

- **Explore once, then encode.** Look at the page or API as much as needed to learn it, then write the test. Don't repeat the exploration to verify; run the test.
- **One command** starts dependencies, seeds data, tests and cleans up. Put it in the build tool or in a script in the repository, so that CI runs the same thing.
- **Quiet on success, precise on failure.** Send full output to a file, and read a summary.
- **Loop narrowly.** Rerun only the failed test while fixing, then the full suite once at the end.
- **Compare in code.** Assert or diff in the script rather than printing two payloads to compare by reading.
- **Text before pictures.** Prefer assertions and accessibility snapshots. Open a screenshot or trace only for a failure that the text doesn't explain, or when appearance is the question.
- **Generate bulk data and case tables with code.** Use parameterised tests, not twenty copies.

[scripts/run_checks.py](scripts/run_checks.py) does the quiet part for any tool that writes JUnit XML, which includes Maven, Gradle, Playwright and pytest. It needs only Python 3.9 or later. Use its path relative to this skill:

```bash
python3 scripts/run_checks.py --reports '**/target/*-reports/TEST-*.xml' -- ./mvnw verify
python3 scripts/run_checks.py --reports '**/build/test-results/**/*.xml' -- ./gradlew check
```

It prints the counts, the first lines of each failure and the path of the full log. It exits with the command's own code, and fails if no test ran.

## 3. Reliable tests

- Each test creates its own data with unique identifiers, and runs alone or in any order.
- Wait for a condition, never for a fixed time.
- Control the clock, random values and external services. Stub third parties at the network edge, and check the stub against their contract.
- Assert the outcome a user or caller depends on: response, stored state, message sent. Not internal calls.
- For a bug, first write a test that fails because of it.
- See a new test fail once, by breaking the code or the expectation. A test that can't fail proves nothing.

**Flaky test:** repeat it alone and within the suite, then find the cause: shared data, order, timing, time zone, leaked state. Retries hide it. If it must be quarantined, record an owner and a date.

## 4. Safety

Run against local or dedicated test environments. Before touching anything shared, confirm the target with the user. Never run destructive or load tests against production, use real customers' data, or send real emails and payments. Take test credentials from the environment, and keep them out of code, logs, traces and screenshots.

## 5. When something fails

Decide which it is, with evidence: a defect in the product, a wrong test, or a broken environment. Never weaken an assertion, raise a timeout or skip a test merely to get a pass. If the requirement is ambiguous, ask.

Report a defect like this:

```markdown
### <What goes wrong, in a phrase>  (Blocker | Major | Minor)
Steps: <shortest reproduction, or the command that runs the failing test>
Expected: <and where that is stated>
Actual: <with the key line of evidence>
```

Fix product code only if the user asked for fixes.

## 6. Final report

```markdown
## Result: Pass | Pass with issues | Fail
<What was tested, on which version and environment>

| Behaviour | Level | Result |
|---|---|---|

## Defects
## Not tested
<Each gap, and its risk>
## Run it again
<The one command>
```

## Before finishing

- [ ] Each important requirement maps to a test, or is listed as not tested.
- [ ] The full suite ran after the last change, from a clean state, and the counts come from that run.
- [ ] New tests were seen to fail.
- [ ] Containers, processes and test data are cleaned up.
- [ ] One documented command reruns everything.
