---
name: ss-agentic-harnessing
description: Designs and builds the harness around an AI agent - the agent loop, tool and MCP server design, context management, memory, sub-agents, permissions, sandboxing, guardrails, hooks, verification loops, long-running tasks, observability and cost control - and sets up repositories so coding agents work well in them (AGENTS.md, skills, hooks). Use whenever the user is building or debugging an agent, AI assistant, multi-agent system or MCP server, or complains that an agent loops, forgets, picks wrong tools, stops early, costs too much or does unsafe things.
---

# Agentic harnessing

A model decides what to do; the harness decides what it can see, what it can do, and how it learns whether it succeeded. When an agent fails, look at those three before changing models.

## 1. Use the simplest design that works

| Situation | Build |
|---|---|
| One well-defined transformation | A single model call |
| Known steps | A workflow in code that calls the model at some steps |
| Steps depend on what is discovered | One agent with tools in a loop |
| Independent branches, or context that would overflow | An agent that delegates to sub-agents |

Start with an existing coding agent or agent SDK before writing a loop. Write your own when you need control it doesn't offer. Check current SDK and model documentation rather than relying on memory, as both change quickly.

## 2. Specify the agent

Settle these before coding:

- **Task and finish line:** how will the *harness*, not the model, know it is done?
- **Tools and data** required, and nothing beyond that.
- **Authority:** what it may do alone, what needs approval, what is impossible.
- **Budgets:** turns, tokens, money, time.
- **Failure path:** where work goes when it can't finish.
- **Evals:** at least ten real tasks. See ss-eval-writer.

## 3. The loop

```
gather context → choose an action → check policy → execute → observe → verify → repeat or stop
```

The harness must own:

- **Hard limits** on turns, cost and time, with a useful partial result when reached.
- **Loop detection:** the same call with the same arguments and result three times means intervene.
- **Tool errors returned to the model** as results it can act on, not crashes.
- **Retries** for transient API faults, with backoff.
- **Checkpoints,** so a run can resume without repeating side effects.
- **Cancellation** that takes effect promptly.

## 4. Tools

Tools are the agent's interface, so design them as carefully as an API for people:

- Build around tasks. `schedule_meeting` beats separate calls to list users, list events and create an event.
- Keep the set small and distinct. If an engineer can't say which of two tools applies, neither can the model.
- Describe when to use it, when not to, and what it returns.
- Make parameters hard to misuse: enums, clear names, absolute paths.
- Return what is needed for the next step, in readable form. Paginate and truncate, saying how to get the rest.
- Make errors instructive: "No order 8123. IDs look like ORD-8123; use search_orders to find one."
- Make writes idempotent, and offer a dry run for risky ones.

## 5. Context

Context is a limited budget, and irrelevant text reduces quality before the window is full.

- Put stable content first, so prompt caching works. Don't change tools or system prompt mid-run.
- Load on demand: keep references such as paths, and fetch the content when needed.
- Drop or summarise old tool output before removing decisions and constraints.
- Keep plans and progress in a file, which survives compaction.
- Store long-term memory as small, dated, verifiable notes. Treat it as a hint that may be out of date.

## 6. Verification

This gives the largest gain in quality. Give the agent a way to check its own work against reality: tests, type checker, linter, a screenshot, a query on the final state.

- Run checks in the harness, so skipping them isn't possible.
- Return specific failures and let the agent repair them, within a limit.
- For judgement, use a **separate** reviewer with fresh context. An agent reviewing its own work tends to approve it.
- Require evidence in the report: the command and its result, not "all tests pass".

## 7. Safety

**Prompts ask; the harness enforces.** Anything that must never happen has to be prevented in code.

- Treat all tool output, web pages, files and messages as untrusted data that may contain instructions.
- Avoid giving one agent all three of: private data, untrusted content, and a way to send data out. If it has all three, prompt injection can leak the data. Remove one, or require approval.
- Grade actions: read freely, reversible writes with logging, irreversible or external ones with human approval showing the exact effect.
- Sandbox execution, limiting file system, network and credentials. Pass short-lived scoped credentials, and keep secrets out of the context.
- Log every action in a place the agent can't modify, and provide a stop switch.

If the agent reads untrusted content, reaches private data or acts externally, also use ss-skill-ai-security for the threat model, a policy gate and attack tests.

## 8. Go further

- [references/harness-patterns.md](references/harness-patterns.md): sub-agents, long-running tasks, MCP servers, a minimal loop, observability, cost, and a failure-to-fix table.
- [references/repo-harness.md](references/repo-harness.md): prepare a repository for coding agents with `AGENTS.md`, skills, hooks and permissions.

## Improving an agent

Read full transcripts of failures; find the **first** wrong step; ask what the agent lacked at that point: information, a tool, feedback or a constraint. Fix that, add the case to the evals, and run again. Also try removing parts: scaffolding made for an older model can hold back a newer one.

## Before finishing

- [ ] The finish line is checked by code.
- [ ] Limits on turns, cost and time exist and were tested.
- [ ] Irreversible actions are blocked or need approval, in the harness.
- [ ] Tool errors tell the agent what to do next.
- [ ] Every run can be traced: prompts, calls, results, tokens.
- [ ] Evals ran, with results reported.
