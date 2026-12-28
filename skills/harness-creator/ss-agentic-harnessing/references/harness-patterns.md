# Harness patterns

## Contents
- A minimal loop
- Sub-agents
- Long-running tasks
- MCP servers
- Observability
- Cost and latency
- From failure to fix

## A minimal loop

Provider-neutral pseudocode. The parts around the model call are the harness.

```python
def run(task, tools, policy, limits, verify):
    messages = [user(task)]
    repairs = 0
    while True:
        if limits.exceeded():
            return Result("incomplete", summary=summarise(messages))

        reply = model(system=SYSTEM, tools=tools.schemas, messages=messages)
        limits.record(reply.usage)
        messages.append(reply.message)

        if reply.tool_calls:
            messages.append(tool_results([execute(c, tools, policy) for c in reply.tool_calls]))
            continue

        if not reply.finished:                   # truncated, refused, paused
            return Result("incomplete", reason=reply.stop_reason)

        failures = verify()                      # tests, schema, final state
        if not failures:
            return Result("done", output=reply.text)
        repairs += 1
        if repairs > limits.max_repairs:
            return Result("needs_human", failures=failures)
        messages.append(user(f"Verification failed. Fix these:\n{failures}"))


def execute(call, tools, policy):
    decision = policy.check(call)                # allow, deny or ask a person
    if decision.denied:
        return error(call, f"Not permitted: {decision.reason}")
    try:
        return ok(call, truncate(tools.run(call, timeout=60)))
    except ToolError as e:
        return error(call, e.guidance)
```

Return a result for **every** tool call, including denied ones; APIs reject a conversation with missing results. Run calls in parallel only if they are independent reads.

## Sub-agents

Use them to isolate context (searching fifty files to return one paragraph), to run independent work in parallel, or for unbiased review. Avoid them when steps depend closely on each other or edit the same files: agents don't share what they have decided.

A brief contains the goal, relevant facts already known, boundaries, expected output format and stopping condition. The sub-agent sees nothing else. Limit depth and number, since multi-agent runs use several times more tokens. The parent verifies results rather than accepting them.

## Long-running tasks

For work that exceeds one context window:

1. The first session creates the environment, a list of features **each with a pass or fail check**, and a progress file.
2. Every later session reads the progress and version history, runs a quick health check, and takes **one** item.
3. It verifies end to end, commits, and updates the progress file.
4. The harness doesn't let the agent delete or weaken checks to make them pass.

This prevents the two usual failures: attempting everything at once, and declaring victory early.

## MCP servers

- Use MCP when several clients need the same tools. For one application, plain functions are simpler.
- Expose tasks rather than mirroring every REST endpoint.
- Validate all input on the server, and authorise as the **user**, not with one shared powerful credential.
- For remote servers, use the OAuth flow from the specification. Never pass a client's token through to another API.
- Annotate read-only and destructive tools, though clients may ignore it, so still enforce on the server.
- With stdio transport, write logs to stderr; stdout carries the protocol.
- Test with the MCP Inspector and then with a real agent doing real tasks.
- Treat third-party servers as code you are running: review, pin the version, limit permissions.

## Observability

One trace per run, with a span for each model and tool call: model, prompt version, tokens including cached, latency, cost, arguments, result size, policy decision and stop reason. OpenTelemetry has conventions for generative AI. Redact secrets and personal data before storing.

Watch: completion rate, turns per task, tool error rate, cost per **completed** task, human intervention rate, limit hits.

## Cost and latency

In order of usual effect:

1. Prompt caching, with a stable prefix. Check the cache hit rate.
2. Smaller tool results.
3. Fewer turns through better tools and parallel reads.
4. Smaller models for simple sub-tasks, confirmed by evals.
5. Batch processing where nobody is waiting.

## From failure to fix

| Failure | Probable cause | Fix |
|---|---|---|
| Repeats the same action | Error says nothing useful | Instructive error, loop detection |
| Wrong tool | Overlapping tools | Merge, rename, clarify descriptions |
| Claims success wrongly | No verification | Harness-run checks |
| Forgets instructions | Overfull context | Trim output, plan file, repeat key constraints |
| Stops early | Vague finish line | Explicit checklist and verification |
| Does too much | Unclear scope | State boundaries, limit permissions |
| Invents facts | Information unavailable | Provide a lookup tool, permit "not found" |
| Good in demo, poor in use | Tested on easy cases | Evals from real transcripts |
