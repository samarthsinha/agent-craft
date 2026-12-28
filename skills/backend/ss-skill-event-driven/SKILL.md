---
name: ss-skill-event-driven
description: Expert event-driven and messaging systems - Apache Kafka, RabbitMQ, ActiveMQ and Artemis, Amazon SQS, SNS and EventBridge. Use whenever the task involves producers, consumers, topics, queues, pub/sub, streams, partitions, consumer lag, rebalancing, retries, dead-letter queues, idempotency, ordering, duplicate or lost messages, transactional outbox, sagas, CQRS, event sourcing, schema evolution, or choosing a broker, including when the user only says "process this in the background", "notify other services" or "decouple these services".
---

# Event-driven systems

Messages get duplicated, delayed, reordered and occasionally poisoned. Good messaging code treats these as normal, not exceptional.

**Project rules first.** Follow the repository's `AGENTS.md` and existing conventions where they differ from this skill. If ss-global-guidelines is available and not yet loaded, read it too: it holds the shared rules on scope, errors, security, tests and what counts as done.

## 1. Check that messaging is warranted

If the caller needs the answer now, use a synchronous call. If one service has a few background jobs, a database-backed queue may be enough. Messaging earns its cost when you need to decouple availability, absorb bursts, or feed several independent consumers.

## 2. Choose the broker

| Need | Choose |
|---|---|
| Replayable log, high throughput, many independent readers, stream processing | Kafka |
| Flexible routing, per-message acknowledgement, priorities, request/reply | RabbitMQ |
| JMS or Jakarta Messaging, existing enterprise estate | Artemis for new work; ActiveMQ Classic where it already runs |
| Work queue on AWS with nothing to operate | SQS |
| Fan-out on AWS | SNS to SQS for simple topics; EventBridge for content-based routing |

What the team already operates well is a valid deciding factor.

## 3. Rules that always apply

1. **Assume at-least-once delivery.** Every consumer must be idempotent. "Exactly once" in Kafka covers Kafka-to-Kafka processing, not your database or an email provider.
2. **Never write to the database and publish separately.** A crash between them loses or invents an event. Use a transactional outbox.
3. **Acknowledge after the work is durable**, never on receipt.
4. **Classify failures.** Retry transient ones with backoff and a limit. Send permanent ones, such as malformed payloads, straight to the dead-letter queue.
5. **A dead-letter queue needs an owner, an alert and a tested replay procedure.** Otherwise it is only a slower way to lose data.
6. **Guarantee order only per key**, and only where the business needs it. Global order removes parallelism.
7. **Version the contract.** Add optional fields; never rename or repurpose one. Consumers ignore unknown fields.
8. **Bound the work in flight** through prefetch, poll size or concurrency.
9. **Propagate trace context** in headers.

## 4. Design the message

Name events as past facts (`OrderPlaced`) and commands as requests (`ReserveStock`). An event has one owner and any number of consumers; a command has one handler.

```json
{
  "id": "0199f0c2-6f0e-7c3a-9b1e-2f6f1b1f3c11",
  "type": "com.acme.orders.order-placed.v1",
  "source": "/orders-service",
  "subject": "order/8123",
  "time": "2026-12-01T10:15:30Z",
  "datacontenttype": "application/json",
  "data": { "orderId": "8123", "customerId": "77", "total": "149.90", "currency": "GBP" }
}
```

Use a CloudEvents-style envelope. `id` identifies the event across retries. Include enough data that consumers needn't call back, but keep out personal data they don't need: a retained log is hard to erase. Put large payloads in object storage and send a reference. Use Avro or Protobuf with a schema registry when many teams share topics, with compatibility checked in CI.

## 5. The two essential patterns

**Outbox (producer).** Insert the business row and an outbox row in one transaction. A relay publishes afterwards and marks the row, so an event may be published twice but never lost.

**Idempotent consumer.** In one transaction, insert the event ID into `processed_events`, and stop if it already exists; then apply the change. Record and effect must commit together. For external effects, pass the event ID as the provider's idempotency key.

Read [references/patterns.md](references/patterns.md) for code covering both, plus sagas, retries, replay and testing.

## 6. Broker specifics

For producer and consumer code in Spring, read [references/spring-clients.md](references/spring-clients.md): Kafka, RabbitMQ, JMS and SQS.

Read [references/brokers.md](references/brokers.md) before configuring or debugging a particular broker. It covers the settings that lose data, and current version differences.

## 7. Diagnosing

| Symptom | Look at first |
|---|---|
| Consumer lag grows | Processing time per message, then hot partitions, then consumer count against partition count |
| Repeated rebalances | Processing longer than `max.poll.interval.ms`, or frequent restarts |
| Duplicates | Acknowledgement after a timeout, SQS visibility timeout too short. Fix with idempotency |
| Missing messages | Early acknowledgement, auto-commit, unroutable messages, retention shorter than an outage |
| One message blocks everything | Poison message with endless retry; no dead-letter queue |

## Before finishing

- [ ] A test delivers the same message twice and the effect happens once.
- [ ] A test covers a poison message reaching the dead-letter queue.
- [ ] Publishing is atomic with the state change.
- [ ] Partition or group key chosen deliberately, and skew considered.
- [ ] Retry, visibility and processing timeouts are consistent with each other.
- [ ] Alerts exist for lag or age of oldest message, and dead-letter depth.
- [ ] The consumer shuts down cleanly: stop fetching, finish, acknowledge, close.
