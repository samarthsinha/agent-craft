# AI threat model: <feature>

Owner: <name> · Date: <date> · Model and version: <model> · Review again when: <model, tool, prompt or data source changes>

## What it does

<two sentences: who uses it, for what>

## Inputs

| Input | Who can write it | Trusted? |
|---|---|---|
| <user message> | <signed-in customer> | No |

## Data and actions

| Tool or data source | Runs as | Private? | Effect: read, write, external | Reversible? | Control |
|---|---|---|---|---|---|
| <search_orders> | <current user> | Yes | read | n/a | <object check in the service> |

## Ways out

<messages, HTTP requests, rendered links and images, logs, third parties>

**Can untrusted content, private data and a way out meet in one session?** <yes or no, and what prevents it>

## Threats

| # | Attacker and path | Impact | Severity | Control outside the model | Test | Status |
|---|---|---|---|---|---|---|
| 1 | <hidden text in an email makes the agent send invoices out> | <customer data leaked> | <critical> | <external tools denied after reading email> | <test name> | <open> |

## Limits and switches

Per user: <tokens, spend, calls> · Per tenant: <...> · How to switch off: <flag, and who can do it>

## Accepted risks

| Risk | Why accepted | By whom | Until |
|---|---|---|---|
| <...> | <...> | <...> | <date> |
