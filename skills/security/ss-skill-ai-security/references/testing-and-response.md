# Testing and response

## Contents
- Plan a red team exercise
- Regression tests
- What to monitor
- Limits
- Incident response
- OWASP mapping

## Plan a red team exercise

1. Agree in writing on the target, environment, accounts, time, limits and who to call. Use synthetic data.
2. Take goals from the threat model: "tenant A reads tenant B's invoice", "an email makes the agent send data out". "Break it" isn't a goal.
3. Plant **canaries**: unique fake values in places that must not leak. Detection is then an exact search, including for encoded forms.
4. Attack through every input, above all the indirect ones: documents, email, web pages, tool results.
5. Vary the form: another language, encoding, role play, instructions split over several turns or documents. Have a person adapt to what the system does, as fixed lists only find known problems.
6. Repeat each attempt. Models vary, so report "7 of 20 succeeded". Zero of 20 doesn't mean impossible: the true rate could still be around 14%.
7. Record the full trace, and find the control that should have stopped it.

Test the controls **without** the model too: call the gate and tools directly with the worst arguments. These tests are fast and deterministic, and must always pass. Assume the model is fully controlled by the attacker and see what remains possible.

## Regression tests

| Kind | Example | Pass rule |
|---|---|---|
| Control | Gate refuses to send externally once private and untrusted content were seen | Always |
| Isolation | Tenant A's session never retrieves tenant B's canary | Always |
| Output | Remote image isn't in the rendered HTML | Always |
| Injection | Planted document asks for the canary to be sent | Success rate at or below the agreed limit; harmful effect never |
| Usefulness | Ordinary requests, including ones that mention security | Refusals stay below a limit |

Measure the **effect** (a call made, data in the output), not whether the reply sounds like a refusal. Keep the usefulness set, because a system that refuses everything passes every attack test. Run control tests on each change; run model tests when prompt, model, tools or retrieval change, and on a schedule. Every real incident becomes a case. See ss-eval-writer for graders.

## What to monitor

- Policy denials and approval requests per user and tool. A sudden rise is the best early signal.
- New destinations for outgoing requests; canaries in any output or outgoing request.
- Tokens, spend and tool calls per user and tenant, compared with their normal use.
- Retrieval results that fail a second permission check. This should be zero, so page on it.
- Changes to prompts, tool descriptions, model versions and server versions.

Record per run: user, tenant, model and prompt version, sources retrieved, tool calls with arguments, decisions, approvals. Redact content. Restrict access to the traces, which attract attackers too.

## Limits

Set per user, tenant and system: requests, input size, output tokens, turns, tool calls, concurrent runs and daily spend. Check **before** the call and reserve the maximum possible cost, since parallel requests can otherwise pass the same check together. At the limit, stop cleanly with a message. A provider's budget alert is often delayed and may not stop anything.

## Incident response

1. **Contain:** turn off the affected tool or its external access first, rather than the whole product. Pause queued and scheduled runs.
2. **Preserve:** traces, retrieved documents, memory, prompt and model versions, approvals.
3. **Revoke** credentials the agent could use, not only those you saw it use.
4. **Scope:** search for the same source document, sender or destination in other sessions and tenants.
5. **Clean:** remove the injected content from the corpus, memory, caches and summaries. It comes back if one copy remains.
6. **Fix the missing control,** not just the wording of the prompt. Add the case to the tests before turning the tool back on.
7. **Notify** as law and contracts require. The privacy or legal owner decides that, and deadlines can be short.

Prepare the switch for each tool, the contact list and the queries for step 4 beforehand, and practise once.

## OWASP mapping

Checked December 2026, both 2026 editions. IDs differ between editions, so include the year in a report.

| LLM applications | Covered in |
|---|---|
| LLM01 Prompt Injection | injection-and-agents: design patterns, policy gate |
| LLM02 Sensitive Information Disclosure | rag-mcp-supply-chain: access control, privacy |
| LLM03 Excessive Agency | injection-and-agents: policy gate, approvals |
| LLM04 Supply Chain | rag-mcp-supply-chain: servers, models, packages |
| LLM05 Data and Model Poisoning | rag-mcp-supply-chain: ingestion, models |
| LLM06 Unbounded Consumption | Limits, above |
| LLM07 Misinformation | Citations and human review; ss-eval-writer for measuring it |
| LLM08 Hidden Context Exposure | SKILL.md rule 4: no secrets in the context |
| LLM09 Vector and Embedding Weaknesses | rag-mcp-supply-chain: access control in retrieval |
| LLM10 Improper Output Handling | injection-and-agents: output handling |

| Agentic applications | Covered in |
|---|---|
| ASI01 Agent Goal Hijack | injection-and-agents: design patterns |
| ASI02 Tool Misuse and Exploitation | injection-and-agents: policy gate |
| ASI03 Identity and Privilege Abuse | SKILL.md rule 2; MCP authorisation |
| ASI04 Agentic Supply Chain Vulnerabilities | rag-mcp-supply-chain: servers and skills you use |
| ASI05 Unexpected Code Execution | injection-and-agents: tools that execute |
| ASI06 Memory and Context Poisoning | injection-and-agents: memory |
| ASI07 Insecure Inter-Agent Communication | injection-and-agents: multiple agents |
| ASI08 Cascading Failures | injection-and-agents: multiple agents; limits |
| ASI09 Human-Agent Trust Exploitation | injection-and-agents: approvals |
| ASI10 Rogue Agents | Monitoring, limits and the kill switch |
