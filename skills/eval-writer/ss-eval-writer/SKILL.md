---
name: ss-eval-writer
description: Writes evaluations for LLM features, prompts, agents, tools, RAG pipelines and agent skills - turning vague quality goals into test cases, code-based checks, LLM-judge rubrics, baselines, regression gates and error analysis. Use whenever the user wants to test, measure, benchmark, compare or monitor AI output, asks "is this prompt better", "how do I know my agent or skill works", "why did quality drop", or is changing a model or prompt, and also when building an AI feature that has no way of measuring success yet. Not for ordinary unit tests of deterministic code.
---

# Eval writer

An eval is worth having if its result changes a decision. Begin with the decision, then collect real cases, then use the cheapest check that gives a trustworthy answer.

## 1. Define success

Write down:

- **Decision:** what will this result decide? Shipping, choosing a model, catching regressions?
- **Behaviour:** what must the system do, what must it never do?
- **Costs:** which error is worse, a false positive or a false negative?
- **Threshold:** set before seeing results.

"Good answers" can't be measured. "Cites a source for every price, and refuses when none is found" can.

## 2. Read real outputs first

Before writing graders, look at 20 to 50 real transcripts. Note each failure in plain words, group them, and count the groups. This shows which failures actually occur. Evals invented without this step usually measure things that never go wrong.

With no real data, write cases from the specification, mark them as synthetic, and replace them as traffic arrives.

## 3. Build the dataset

- Start with 20 to 50 good cases. Grow it from production failures.
- Cover normal use, boundaries, ambiguous input, adversarial input, and cases where the right answer is to **do nothing, ask, or refuse**. Without those you reward a system that always acts.
- Write inputs as users do, with typos and missing details.
- Check that each case is solvable and that two experts would agree on the verdict. An ambiguous case measures noise.
- Keep a held-out set that you don't look at while improving the prompt.
- Remove personal data. Store cases in version control.

## 4. Choose graders

Use the first that works:

1. **Code:** exact match, schema, tests pass, database state, a tool was called, latency, cost. Fast, cheap, repeatable.
2. **LLM judge:** for meaning, tone, groundedness. Needs calibration.
3. **Human:** for calibration, high-risk decisions and new failure types.

**Grade the outcome rather than the path.** An agent may find a valid route you didn't expect. Check the path only where it matters, such as "asked before deleting".

Read [references/graders.md](references/graders.md) for judge prompts, calibration, agent and RAG metrics, statistics, and skill eval format.

## 5. Run it properly

- Always include a **baseline**: the current version, or no skill or prompt at all. A score alone says little.
- Change one thing at a time. Record model ID, prompt version, parameters and dataset version.
- Output varies, so run each case several times, at least three for agents, and report the pass rate.
- Give each trial a clean environment. Leftover files or cached data distort results.
- Compare case by case. An equal average can hide five fixed cases and five broken ones.
- With 50 cases, a difference of a few points is probably noise. Say so.

Runs cost money. Estimate the number of calls first, and confirm with the user before a large one.

## 6. Read the failures

For each failure decide who is at fault: the system, the grader, or the case. Grader and case errors are common, especially at first. Never adjust a grader merely to raise the score.

## 7. Put it to work

- **Regression set:** should pass nearly always. Run it in CI on changes to prompts, models or tools, and block on failure.
- **Capability set:** hard cases with a low pass rate, showing progress. Doesn't block. Move cases across once reliable.
- **Production:** sample live traffic, track user signals, and turn each new failure into a case.

If everything passes, the set has stopped teaching you anything; add harder cases.

## Deliverable

1. A short statement of the decision, behaviours and threshold.
2. The dataset with an ID, input, expectation and tags for each case.
3. Runnable graders, tested on known good **and** known bad outputs.
4. One command to run it, and a report per case against the baseline.
5. A note on what isn't covered.

## Before finishing

- [ ] Each case has one clear verdict.
- [ ] "Should not act" cases are included.
- [ ] Every grader was shown to fail on a bad output.
- [ ] Judges were compared with human labels, or are marked uncalibrated.
- [ ] Results state sample size, trials and uncertainty.
