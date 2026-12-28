# Broker reference

Latest releases in December 2026: Kafka 4.4, RabbitMQ 4.4, Artemis 2.58, ActiveMQ Classic 6.4. Check the deployed broker version before relying on them.

## Contents
- Kafka
- Kafka with Spring
- RabbitMQ
- ActiveMQ and Artemis
- Amazon SQS, SNS and EventBridge

## Kafka

4.x runs in KRaft mode only; ZooKeeper is gone. Clients must be 2.1 or later.

**Topic:** replication factor 3 with `min.insync.replicas=2`. Partitions set the maximum parallelism of a consumer group. **Adding partitions later changes the key-to-partition mapping and breaks ordering per key**, so size with headroom. Turn off automatic topic creation in production. Configure brokers with `node.id`; `broker.id` is deprecated from 4.4.

**Producer:** `acks=all` and `enable.idempotence=true` are the defaults; don't weaken them. Handle the send result, because `send()` is asynchronous and an ignored failure is a lost message. Use `compression.type=zstd` or `lz4`, and a small `linger.ms` for throughput. Create one producer per process.

**Consumer:**
- Set `enable.auto.commit=false` and commit after processing.
- `auto.offset.reset` defaults to `latest`, so a new group skips existing messages. Choose deliberately.
- If processing is slow, lower `max.poll.records` before raising `max.poll.interval.ms`.
- `group.protocol=consumer` enables the newer broker-driven rebalance protocol from 4.0, which avoids stopping the whole group. With the classic protocol, use `CooperativeStickyAssignor`. Set `group.instance.id` to avoid rebalances on rolling restarts.
- Committed offsets expire after `offsets.retention.minutes` (7 days by default) once a group is inactive.

**Share groups** (production-ready from 4.2) provide queue semantics: more consumers than partitions, and per-record acknowledgement. They give up ordering. Use them for work queues, not for keyed event streams.

**Compacted topics** keep the latest value per key. A null value is a delete marker.

**Transactions** cover consume-process-produce inside Kafka. Consumers need `isolation.level=read_committed`.

Alert on under-replicated partitions, offline partitions, and consumer lag measured in time rather than count.

## Kafka with Spring

```java
@Bean
DefaultErrorHandler errorHandler(KafkaTemplate<Object, Object> template) {
    var backOff = new ExponentialBackOff(500, 2.0);
    backOff.setMaxElapsedTime(10_000);
    var handler = new DefaultErrorHandler(new DeadLetterPublishingRecoverer(template), backOff);
    handler.addNotRetryableExceptions(InvalidEventException.class);
    return handler;
}
```

- Boot applies a single `CommonErrorHandler` bean to the listener container factory.
- Wrap deserialisers in `ErrorHandlingDeserializer`. Otherwise a malformed record fails before your listener and repeats forever.
- `DefaultErrorHandler` blocks the partition and preserves order. `@RetryableTopic` doesn't block, but loses order.
- Restrict trusted packages for JSON deserialisation; never use `*`.
- The template used for dead letters must be able to serialise raw bytes, since failed records may not have been deserialised.

## RabbitMQ

- Use **quorum queues** for durable work. Classic queues are not replicated in 4.x; mirrored queues were removed. Use **streams** for replay and large fan-out.
- Three things together make a message survive: durable queue, persistent message, and **publisher confirms**.
- Publish with `mandatory=true` and handle returns, or use an alternate exchange. Unroutable messages are otherwise dropped silently.
- Quorum queues have a default delivery limit of 20 from 4.0; beyond it, messages are dropped or dead-lettered. **Always configure a dead-letter exchange.** From 4.3, an explicit `basic.nack` with requeue doesn't count towards the limit, so such a loop can run forever.
- Use manual acknowledgement and set prefetch. Start with 10 to 50; use 1 for long jobs.
- Don't requeue immediately on failure; that is a hot loop. Dead-letter to a delay queue with a TTL. From 4.4, quorum queues also support delayed messages through the `x-opt-delivery-time` header.
- `single active consumer` preserves order at the cost of parallelism.
- Use long-lived connections, and one channel per thread.
- Declare topology in code or definitions. Arguments on an existing queue can't change; use policies for what may vary.

## ActiveMQ and Artemis

Apache Artemis is the newer broker, now its own Apache project, and the choice for new systems. ActiveMQ Classic 6 uses the `jakarta.jms` namespace; 5.x uses `javax.jms`. They must match your Spring generation.

- Use transacted sessions or `CLIENT_ACKNOWLEDGE`. `AUTO_ACKNOWLEDGE` can lose a message if processing fails in asynchronous code.
- Pool or cache connections. Opening one per send is the most common performance fault.
- Set redelivery delay and maximum attempts, and a dead-letter address for each queue.
- Use `JMSXGroupID` for order per key.
- In Artemis set `address-full-policy` deliberately: `PAGE` writes to disk, `BLOCK` stops producers, `DROP` loses data.
- Prefer JSON text over `ObjectMessage`, since Java deserialisation is a remote code execution risk. Keep brokers patched, and never expose the console or the OpenWire port publicly.

## Amazon SQS, SNS and EventBridge

- Long polling: `WaitTimeSeconds=20`. Short polling costs more and misses messages.
- Set the visibility timeout well above the processing time, commonly six times for Lambda, and extend it for long jobs. If it expires, the message is delivered again while you are still working.
- Delete only after success. Batch up to 10 messages, and **check partial failures** in batch responses.
- For Lambda enable `ReportBatchItemFailures`; otherwise one failure reprocesses the entire batch.
- Set a redrive policy with `maxReceiveCount` around 3 to 5. Give the dead-letter queue the longest retention, because for standard queues message age counts from the original send.
- Maximum message size is 1 MiB, and maximum retention is 14 days (4 by default). Put larger payloads in S3.
- **FIFO queues** order within `MessageGroupId` and deduplicate for only 5 minutes, so consumers still need idempotency. One group is processed serially; use many groups for throughput.
- On standard queues, setting `MessageGroupId` enables fair queuing, which limits one noisy tenant's effect on others.
- For SNS to SQS, enable raw message delivery, and give every subscription its own dead-letter queue.
- EventBridge does not guarantee order. Configure a dead-letter queue per target.
- Restrict queue policies with `aws:SourceArn`, and turn on encryption.

Alert on `ApproximateAgeOfOldestMessage`, which reflects user impact better than depth.
