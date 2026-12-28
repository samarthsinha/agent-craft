# Operations

## Contents
- Observability
- SLOs and alerts
- Incidents
- After an incident
- Backups and recovery
- Cost

## Observability

Instrument with OpenTelemetry, so that the backend can change without touching code.

- **Metrics** say that something is wrong. For each entry point and dependency: rate, errors, duration as a histogram. For each resource: use, saturation, errors.
- **Traces** say where. Propagate context through HTTP and messages. Keep all errors and slow requests, and sample the rest.
- **Logs** say why. Structured, with trace ID, and without secrets or personal data.

Don't put user IDs, order IDs or raw URLs in metric labels: each value creates a new series, and the cost and memory grow without limit. Mark deploys on the dashboards, since "what changed?" is always the first question.

## SLOs and alerts

Choose one to three indicators per user journey, measured as close to the user as possible: "99.9% of checkout requests succeed within 800 ms, over 30 days". That allows 0.1% bad requests, the error budget. When it is used up, reliability work goes before features.

Alert on how quickly the budget is burning. For a 99.9% SLO:

```yaml
groups:
  - name: checkout-slo
    rules:
      - record: job:slo_errors:ratio_rate5m
        expr: |
          sum(rate(http_server_requests_seconds_count{job="checkout",status=~"5.."}[5m]))
          / sum(rate(http_server_requests_seconds_count{job="checkout"}[5m]))
      - record: job:slo_errors:ratio_rate1h
        expr: |
          sum(rate(http_server_requests_seconds_count{job="checkout",status=~"5.."}[1h]))
          / sum(rate(http_server_requests_seconds_count{job="checkout"}[1h]))
      - alert: CheckoutErrorBudgetFastBurn
        expr: |
          job:slo_errors:ratio_rate1h > (14.4 * 0.001)
          and job:slo_errors:ratio_rate5m > (14.4 * 0.001)
        labels: { severity: page }
        annotations:
          summary: Checkout is using its 30-day error budget 14 times too fast
          runbook_url: https://runbooks.example.com/checkout-errors
```

A burn rate of 14.4 uses 2% of a 30-day budget in an hour. The five-minute window makes the alert stop soon after recovery. Add a slower one, 6 times over 6 hours, and a ticket for 1 time over 3 days. At low traffic one failure can trigger it, so add a minimum request count or a synthetic check.

A page must be urgent, about users, and need a person. Everything else is a ticket or a dashboard. Each page links to a runbook: meaning, impact, first checks, mitigation, escalation. Also alert on absence: a job that didn't run, or metrics that stopped arriving.

## Incidents

1. **Declare early,** and name one person who coordinates. Others investigate and communicate.
2. **Assess the impact:** who is affected, since when, is it getting worse?
3. **Mitigate:** roll back, turn off the flag, shift traffic, scale, shed load. If a deploy came just before it, roll back first and investigate afterwards.
4. **Record** actions with times, one change at a time.
5. **Communicate** at fixed intervals, even with no news.
6. **Close** when the user-facing signal has recovered and stayed so.

Preserve evidence before restarting: logs, a thread or heap dump, and the pod description. If it may be a security incident, involve the security owner before changing or deleting anything.

## After an incident

Write a blameless review within a few days: impact, timeline, how it was detected, contributing causes, what went well, and actions with an owner and date. "Human error" is never the cause; ask why the system let it through. Prefer actions that prevent or detect over "be more careful".

## Backups and recovery

- Agree on how much data may be lost (RPO) and how long recovery may take (RTO), per system.
- **A backup counts only after a restore was tested.** Schedule one, time it, and compare with the RTO.
- Keep a copy in another account that production credentials can't delete.
- Replication isn't a backup: it copies the mistaken `DELETE` too.
- List what else recovery needs: DNS, secrets, encryption keys, images, infrastructure state.

## Cost

Tag by owner first, then look at the largest lines. The common waste is idle non-production environments, oversized requests, unattached disks, old snapshots, log volume and traffic between zones. Set retention on logs, images and object storage. Commit to discounts only after sizing properly. Set a budget alert on every account.
