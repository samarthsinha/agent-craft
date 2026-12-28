# Messaging patterns

## Contents
- Transactional outbox
- Idempotent consumer
- Retries
- Sagas
- Event sourcing and CQRS
- Schema evolution
- Replay
- Testing

## Transactional outbox

```sql
create table outbox (
    seq          bigint generated always as identity,
    id           uuid primary key,
    aggregate_id text not null,
    type         text not null,
    payload      jsonb not null,
    created_at   timestamptz not null default now(),
    published_at timestamptz
);
create index outbox_unpublished_idx on outbox (seq) where published_at is null;
```

```java
@Transactional
public UUID placeOrder(PlaceOrder command) {
    Order order = orders.save(Order.place(command));
    outbox.append(order.id().toString(), "order-placed.v1", OrderPlaced.from(order));
    return order.id();
}
```

Relay options:

- **Polling:** simple, and enough for most systems. Code below.
- **Change data capture** such as Debezium: preserves log order and adds little latency, but is another system to run.

```java
@Component
class OutboxRelay {
    record Row(UUID id, String aggregateId, String type, String payload) {}

    private final JdbcClient jdbc;
    private final KafkaTemplate<Object, Object> kafka;

    OutboxRelay(JdbcClient jdbc, KafkaTemplate<Object, Object> kafka) {
        this.jdbc = jdbc;
        this.kafka = kafka;
    }

    @Scheduled(fixedDelay = 500)
    @Transactional(timeout = 30)
    public void publishBatch() throws Exception {
        // One active relay across all instances, which keeps events in order
        boolean leader = jdbc.sql("select pg_try_advisory_xact_lock(7421)").query(Boolean.class).single();
        if (!leader) {
            return;
        }
        List<Row> rows = jdbc.sql("""
                select id, aggregate_id, type, payload::text as payload
                from outbox where published_at is null
                order by seq limit 100
                """).query(Row.class).list();
        if (rows.isEmpty()) {
            return;
        }
        var sends = rows.stream()
            .map(row -> kafka.send("orders." + row.type(), row.aggregateId(), row.payload()))
            .toList();
        for (var send : sends) {
            send.get(10, TimeUnit.SECONDS); // A failure rolls back, and the batch is sent again
        }
        jdbc.sql("update outbox set published_at = now() where id in (:ids)")
            .param("ids", rows.stream().map(Row::id).toList())
            .update();
    }
}
```

The payload is the complete envelope, including the event ID that consumers use to detect duplicates. This is a deliberate exception to "no network calls in a transaction": the transaction is short, uses one connection, and holds no business rows. Alert on the age of the oldest unpublished row.

Delete or partition old rows; the table otherwise grows forever.

## Idempotent consumer

```java
@Transactional
public void handle(EventEnvelope<OrderPlaced> event) {
    int inserted = jdbc.sql("""
            insert into processed_events (consumer, event_id)
            values (:consumer, :eventId)
            on conflict do nothing
            """)
        .param("consumer", "billing")
        .param("eventId", event.id())
        .update();
    if (inserted == 0) {
        return; // Already processed
    }
    invoices.createFor(event.data());
}
```

The primary key is `(consumer, event_id)`. Keep rows for longer than the longest possible redelivery or replay. If the operation is naturally idempotent, such as setting a status to a value, you may not need the table.

For out-of-order events, carry a version per aggregate and apply only if newer: `update ... where id = :id and version < :version`.

## Retries

1. A few quick retries in process for brief faults.
2. Delayed retries through a retry topic or delay queue, so later messages proceed. **This breaks per-key order**; if order matters, block the partition or park that key.
3. The dead-letter queue, with original headers, error and attempt count.

Use exponential backoff with jitter. Synchronised retries from many consumers can keep a recovering dependency down.

## Sagas

Use a saga when one business process spans services with separate databases.

- **Choreography:** services react to events. Suits two or three steps; beyond that nobody can see the whole flow.
- **Orchestration:** one component stores the state and issues commands. Prefer it for longer flows, timeouts or compliance. Consider a workflow engine such as Temporal before writing your own.

Every step needs a compensating action that is itself idempotent and retryable. Put steps that can't be undone last. Compensation is a new business action, such as a refund, not a rollback. Every saga needs a timeout.

## Event sourcing and CQRS

CQRS separates read models from the write model, and is useful alone when read and write shapes differ greatly. Tell the user that reads become eventually consistent, and design the UI for it.

Event sourcing stores events as the source of truth. It is justified by audit or temporal requirements. It is costly: old events must stay readable forever, and erasure of personal data needs a plan such as encryption with deletable keys. Don't adopt it merely because the system uses Kafka.

## Schema evolution

| Change | Compatible? |
|---|---|
| Add an optional field with a default | Yes |
| Remove an optional field | Yes, once no consumer reads it |
| Add a required field, rename, change type or meaning | No: publish a `v2` type |
| Add an enum value | Only if consumers handle unknown values |

For a breaking change, publish both versions, move consumers across, then retire the old one.

## Replay

Before replaying: confirm consumers are idempotent, disable outward effects such as emails, limit the rate, and use a new consumer group where possible. Resetting offsets on a live group affects production; get approval first.

## Testing

- Use a real broker through Testcontainers. In-memory fakes don't reproduce rebalancing, acknowledgement or redelivery.
- Test: duplicate delivery, malformed payload, failure mid-processing, out-of-order arrival, and restart with messages in flight.
- Await outcomes with a deadline instead of sleeping.
- Validate producer output and consumer fixtures against the same schema.
