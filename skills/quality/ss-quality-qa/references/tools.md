# Test tools

Examples checked in December 2026 with Playwright 1.66. Follow the versions in the project.

## Contents
- JUnit integration tests
- API checks
- Playwright
- One command
- Keeping output small

## JUnit integration tests

- Use the real database or broker in a container, at the same major version as production. In-memory substitutes accept SQL that production rejects.
- Share one container per suite, and isolate by data. Starting one per class costs most of the run time.
- Rolling back after each test hides faults at commit time, such as deferred constraints and after-commit listeners. For those flows, commit and clean up.
- With Maven, name integration tests `*IT` and run them with Failsafe in `verify`, so that `test` stays fast. Failsafe needs both goals, `integration-test` and `verify`; without `verify`, failures don't fail the build.
- Test concurrency for real: start two threads on a latch, and assert the final state.
- Wait for asynchronous work with Awaitility and a time limit.

For Spring test slices and container setup, use ss-skill-spring if it is available.

```java
@ParameterizedTest
@CsvSource({
    "0,    REJECTED",
    "1,    ACCEPTED",
    "100,  ACCEPTED",
    "101,  REJECTED"
})
void enforcesQuantityLimits(int quantity, OrderStatus expected) {
    assertThat(orders.place(quantity).status()).isEqualTo(expected);
}
```

## API checks

For every endpoint in scope: success, validation error, no credentials, **another user's object**, not found, and the same request twice if it must be idempotent. Check status, body and stored state. Validate responses against the OpenAPI document if there is one, rather than writing each field by hand.

## Playwright

```typescript
import { expect, test } from '@playwright/test';

test('a customer sees the total after adding an item', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Quantity').fill('2');
  await page.getByRole('button', { name: 'Add to basket' }).click();
  await expect(page.getByRole('status')).toHaveText('Total: 20.00');
});
```

- Locate by role, label or text. Use a test ID when there is no accessible name, and mention the missing name as a finding.
- Use assertions that wait, such as `await expect(locator).toHaveText(...)`. `expect(await locator.textContent())` checks once and is a common cause of flakiness.
- Never use `waitForTimeout`. Wait for the result the user would see.
- Create data through the API, and use the page only for the behaviour under test.
- Sign in once in a setup project and reuse `storageState`. Keep that file out of version control, because it holds a session.
- Intercept third-party calls with `page.route`. Don't intercept your own backend in an end-to-end test.

```typescript
import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  failOnFlakyTests: !!process.env.CI,
  reporter: [['dot'], ['junit', { outputFile: 'test-results/junit.xml' }]],
  use: {
    baseURL: 'http://localhost:3000',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  webServer: {
    command: 'npm run start',
    url: 'http://localhost:3000',
    reuseExistingServer: !process.env.CI,
  },
});
```

For a failure, read the error and the page snapshot in `test-results/` first. Open the trace only if they don't explain it.

## One command

```bash
#!/usr/bin/env bash
set -euo pipefail
trap 'docker compose -f compose.test.yaml down -v' EXIT
docker compose -f compose.test.yaml up -d --wait
./mvnw verify
npx playwright test
```

`--wait` relies on health checks in the compose file. `down -v` deletes volumes, so use a compose file and project name that belong only to the tests.

## Keeping output small

| Instead of | Do |
|---|---|
| Printing the whole build log | Write it to a file, print the summary |
| Rerunning everything after each edit | `-Dtest=OrderServiceTest#rejectsZero`, `--tests`, `--last-failed`, then the full suite once |
| Walking through the page again after a fix | Run the test |
| A screenshot at each step | Assertions; one screenshot on failure |
| Reading two large JSON files | `diff` or `jq` in the script, print only differences |
| Pasting a full stack trace | The message and the first line in the project's own code |
