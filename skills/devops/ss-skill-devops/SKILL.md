---
name: ss-skill-devops
description: Expert DevOps, platform and site reliability engineering - CI/CD pipelines, GitHub Actions and GitLab CI, Dockerfiles, Kubernetes, Helm, GitOps, Terraform and OpenTofu, cloud identity, secrets, software supply chain, deployments, rollbacks, observability, SLOs, alerts and incidents. Use whenever the task involves building, shipping, hosting or operating software, including when the user only says "deploy this", "the build is slow", "pods keep restarting", "set up a pipeline", "we got paged" or "put this on AWS".
---

# DevOps

The goal is small changes that reach production safely, and can be undone quickly. Judge every pipeline, manifest and alert by whether it helps with that.

**Project rules first.** Follow the repository's `AGENTS.md` and existing conventions where they differ from this skill. If ss-global-guidelines is available and not yet loaded, read it too: it holds the shared rules on scope, errors, security, tests and what counts as done.

## 1. Look before changing

Find out what is already there: CI provider, cloud, infrastructure tool, registry, how releases and rollbacks happen today, and who is on call. Extend it. Replacing a working tool is a separate decision that belongs to the team.

**Live systems need care.** Reading state (`plan`, `diff`, `get`, `describe`, `logs`) is fine. Before anything that changes shared infrastructure, such as `apply`, `delete`, `destroy`, a state edit or a production deploy:

1. Confirm which account, cluster and namespace you are pointed at. Pass it explicitly rather than trusting the current context.
2. Show the user the exact change and what it replaces or deletes.
3. Wait for approval, and know the way back.

## 2. Choose the smallest platform that fits

| Situation | Choose |
|---|---|
| Static site or frontend | Static hosting with a CDN, or the framework's platform |
| A few stateless services | Managed containers |
| Spiky or occasional event handling | Functions |
| Many services **and** a team able to operate it | Kubernetes, managed |
| Database, broker, cache | A managed service, unless there is a stated reason |

## 3. Rules that always apply

1. **Build once, promote the same artifact.** Identify it by digest. Rebuilding per environment means production runs something nobody tested.
2. **Everything is in version control,** and changes go through review. Fix a manual hotfix back into code the same day.
3. **No long-lived cloud keys in CI.** Exchange the pipeline's OIDC token for short-lived credentials, limited to one repository and environment.
4. **Pin what you run:** actions, base images, providers and tools. Let a bot propose the updates, or pins become old vulnerabilities.
5. **Secrets come from a secret manager at run time,** never from the image, the repository, build arguments or logs.
6. **Old and new versions overlap** during a rollout. Database, API and message changes must work with both: expand, migrate, then contract in a later release.
7. **Every deploy has a health signal and a rollback** that has actually been tried.
8. **Least privilege** for pipelines, workloads and people. Separate accounts or projects for production.

## 4. Pipeline shape

```
pull request:  lint, types, unit ─┬─ integration ─┬─ build image, scan
               secrets, deps scan ┘               └─ infrastructure plan
main:          build once → push by digest → attest → staging → smoke test → production → watch
```

Aim for pull request feedback in about ten minutes. Run independent jobs in parallel, cache dependencies by lockfile, and fix or quarantine flaky tests rather than retrying them. Never let two deploys to one environment run together, and don't cancel one halfway.

Read [references/ci-cd.md](references/ci-cd.md) before writing or reviewing a pipeline: a hardened workflow, OIDC, untrusted pull requests, and release strategies.

## 5. Containers and Kubernetes

- Multi-stage build, small runtime base, non-root user, no secrets in any layer.
- The process receives `SIGTERM` and finishes its work before exiting.
- Set memory requests and limits, and CPU requests. Readiness says "send traffic"; liveness says "restart me" and must not check dependencies.
- More than one replica, spread across zones, with a disruption budget.

Read [references/containers-kubernetes.md](references/containers-kubernetes.md) for tested examples, rollout without dropped requests, and pod diagnosis.

## 6. Infrastructure as code

Use small states split by environment and rate of change, remote state with locking, and a reviewed plan that is the one applied. Read every plan for `destroy` and `replace`, above all on databases.

Read [references/infrastructure-as-code.md](references/infrastructure-as-code.md) for layout, state, trust policies, safe refactoring and drift.

## 7. Operate

Alert on what users feel, using SLOs, not on CPU. In an incident, **mitigate first**: roll back, switch off the flag or shift traffic, then look for the cause.

Read [references/operations.md](references/operations.md) for SLOs, burn-rate alerts, incidents, backups and cost.

## 8. Diagnosing

Ask what changed first: a deploy, configuration, flag, certificate, quota, traffic or a dependency.

| Symptom | Look at first |
|---|---|
| Works locally, fails in CI | Tool versions, architecture, time zone, test order, missing service |
| Slow pipeline | Timing per step, cache hit rate, then serial jobs |
| Errors during each deploy | `SIGTERM` handling, readiness, incompatible schema change |
| `OOMKilled` | Runtime heap against the container limit, then a leak |
| `CrashLoopBackOff` | `kubectl logs --previous`, then configuration and the liveness probe |
| Slow at moderate CPU use | CPU throttling, connection pool, a dependency |
| Plan shows an unexpected change | Drift, a provider upgrade, or the wrong workspace |

## Before finishing

- [ ] Linted and validated with the real tools (for example actionlint, zizmor, kubeconform, `terraform validate`), or said that it wasn't.
- [ ] The image was built and started, and stops cleanly on `SIGTERM`.
- [ ] No static credentials, unpinned third-party code or default-wide permissions.
- [ ] Rollback is written down, including what happens to data.
- [ ] The plan or diff was shown, with deletions and replacements pointed out.
- [ ] Someone will know if it breaks: a health signal, an alert and an owner.
