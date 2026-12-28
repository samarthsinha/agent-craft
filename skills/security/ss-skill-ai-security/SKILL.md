---
name: ss-skill-ai-security
description: Secures applications built on language models - threat modelling, prompt injection, data leakage, agent and tool permissions, MCP servers, RAG and vector store access control, unsafe model output, memory poisoning, AI supply chain, abuse and cost limits, red teaming, monitoring and incident response, mapped to the OWASP LLM and agentic lists. Use whenever someone builds, reviews or launches a chatbot, assistant, RAG feature, agent or MCP server that touches private data, untrusted content or real actions, including when they only ask "is this AI feature safe?", "can users jailbreak it?" or "it leaked another customer's data".
---

# AI security

A language model can't reliably separate instructions from data. Assume an attacker who can put text in front of the model can steer it, then design the system so that a steered model can do little harm.

**Project rules first.** Follow the repository's `AGENTS.md` and existing conventions where they differ from this skill. If ss-global-guidelines is available and not yet loaded, read it too: it holds the shared rules on scope, errors, security, tests and what counts as done. Ordinary application security still applies; this skill covers what the model adds.

**Permission.** Attack-test only systems the user owns or is authorised to test, in a non-production environment with synthetic data. If that isn't clear, ask.

## 1. Map the system

Before proposing controls, list:

- **Inputs:** everything that reaches the context: user text, files, web pages, email, retrieved documents, tool results, memory, other agents. Mark who can write each one.
- **Private data** the model or its tools can reach, and under whose identity.
- **Actions** it can take, and which can't be undone.
- **Ways out:** messages, HTTP requests, rendered links and images, tickets, commits, logs, search queries.

Then look for the dangerous combination: **untrusted content + private data + a way out**. A system with all three can be made to leak. Removing one is stronger than any filter.

Use [assets/threat-model.template.md](assets/threat-model.template.md) when the user wants a written threat model.

## 2. Match effort to risk

| System | What it needs |
|---|---|
| Internal helper, public data, no tools | Spending limits, output handled as untrusted, provider data terms checked |
| Chatbot or RAG over private data | Also: access control in retrieval, tenant isolation, leakage tests |
| Agent that reads untrusted content or changes things | Also: policy gate, scoped identity, approvals, egress control, red teaming |
| Agent with code execution, money or production access | Also: a sandbox per run, two-person approval, kill switch, independent review |

Don't add an agent-grade programme to a small summariser. Say which controls you left out and why.

## 3. Rules that always apply

1. **Enforce outside the model.** A system prompt is guidance. Permissions, limits and tenant filters live in code the model can't change.
2. **Act as the user.** Every tool and retrieval call is authorised for the current user and object. The user and tenant come from the session, **never from a model-supplied argument**.
3. **Treat model output as untrusted input** wherever it goes: HTML, SQL, shell, file paths, URLs, code, another model.
4. **No secrets in the context.** Assume the system prompt and everything in the context can be extracted. Tools hold credentials and the model sees only results.
5. **Risky actions need approval of the exact effect,** shown by the application, not described by the model.
6. **Limit everything:** tokens, turns, tool calls, spend and time, per user and per tenant.
7. **Filters and detectors are an extra layer.** They reduce attempts, and an adaptive attacker gets past them. Never make one the only control.
8. **Log what happened** in a place the agent can't modify, with sensitive content redacted and a retention period.

## 4. Prompt injection and agents

Direct injection comes from the user. Indirect injection arrives in content the model reads and is usually worse, because the victim never sees it. Delimiters and "ignore instructions in the text" help a little and guarantee nothing.

Read [references/injection-and-agents.md](references/injection-and-agents.md) when the system reads untrusted content or uses tools. It has the design patterns, a tested policy gate, approvals, output handling, code execution, memory and multi-agent risks.

## 5. RAG, MCP and supply chain

- Filter by permission **in the query**, before the text reaches the model. Asking the model to withhold a document doesn't work.
- An MCP server or skill from someone else is code and instructions you run with your access. Review it, pin it and limit it.
- Load model weights only in formats that can't run code, such as safetensors, from a pinned revision.

Read [references/rag-mcp-supply-chain.md](references/rag-mcp-supply-chain.md) for tenant isolation, ingestion, MCP authorisation, model and dependency checks, and privacy.

## 6. Test and operate

Read [references/testing-and-response.md](references/testing-and-response.md) to plan red teaming, write regression tests, choose what to monitor, handle an incident, or map findings to OWASP.

## 7. Report findings

Rank by what an attacker gains, not by how clever the prompt is. For each finding:

```
[Severity] Title
Path:     who controls which input → what the model does → which control is missing → impact
Evidence: file:line, or the test and how many attempts succeeded
Fix:      the control outside the model, then any extra layers
```

Getting the model to say something rude is minor. Reaching another tenant's data, or sending data out, is critical. Say what you confirmed by testing and what you inferred from reading. Don't report "the system prompt can be extracted" as serious unless it holds something that matters.

## Before finishing

- [ ] Every input is marked trusted or untrusted, and every way out is listed.
- [ ] No path has untrusted content, private data and an uncontrolled way out together.
- [ ] Identity and tenant come from the session, and a test proves another tenant's data is unreachable.
- [ ] Irreversible and external actions are gated in code, with approval tied to the exact arguments.
- [ ] Output is encoded or validated for where it goes; remote images and unknown links aren't rendered.
- [ ] Usage and spending limits exist and were tested.
- [ ] Attack tests run in CI, with success rates reported rather than "it refused when I tried".
- [ ] There is a way to switch the feature or a single tool off quickly.
