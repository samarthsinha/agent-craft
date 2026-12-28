# Producers and consumers with Spring

Examples compiled against Spring Boot 4.2 and Java 21. Each consumer delegates to the idempotent handler from [patterns.md](patterns.md), so redelivery is harmless.

## Contents
- Shared types
- Kafka
- RabbitMQ
- ActiveMQ and Artemis (JMS)
- Amazon SQS
- Without Spring

## Shared types

```java
record EventEnvelope<T>(UUID id, String type, Instant time, T data) {}
record OrderPlaced(String orderId, String customerId, BigDecimal total, String currency) {}

interface BillingHandler {
    /** Applies the event once, however often it is delivered. */
    void handle(EventEnvelope<OrderPlaced> event);
}
```

The handler is `@Transactional`. The listener isn't, so the broker is told about success only after the database has committed.

## Kafka

Starter: `spring-boot-starter-kafka`.

```yaml
spring:
  kafka:
    producer:
      key-serializer: org.apache.kafka.common.serialization.StringSerializer
      value-serializer: org.apache.kafka.common.serialization.StringSerializer
    consumer:
      group-id: billing
      auto-offset-reset: earliest
      enable-auto-commit: false
      max-poll-records: 100
```

```java
@Configuration
class KafkaConfig {
    @Bean
    RecordMessageConverter kafkaJson(JsonMapper mapper) {
        return new JacksonJsonMessageConverter(mapper);
    }

    @Bean
    DefaultErrorHandler kafkaErrors(KafkaTemplate<Object, Object> template) {
        var backOff = new ExponentialBackOff(500, 2.0);
        backOff.setMaxElapsedTime(10_000); // Must stay well below max.poll.interval.ms
        return new DefaultErrorHandler(new DeadLetterPublishingRecoverer(template), backOff);
    }
}

@Component
class KafkaBillingListener {
    private final BillingHandler billing;

    KafkaBillingListener(BillingHandler billing) {
        this.billing = billing;
    }

    @KafkaListener(topics = "orders.order-placed.v1")
    void on(EventEnvelope<OrderPlaced> event) {
        billing.handle(event);
    }
}
```

- The value is read as a string and converted to the parameter type by the converter. Malformed JSON then fails inside the listener, is treated as permanent, and goes straight to the dead-letter topic. No type headers or trusted packages are needed.
- Dead letters go to `<topic>-dlt`, **same partition number**, so give that topic at least as many partitions.
- Spring commits offsets after the listener returns.

Publish from the outbox relay shown in [patterns.md](patterns.md).

## RabbitMQ

| Spring Boot | Starter for `@RabbitListener` and `RabbitTemplate` |
|---|---|
| 4.2 and later | `spring-boot-starter-rabbitmq` |
| 4.1 and earlier | `spring-boot-starter-amqp` |

**In Boot 4.2 the name `spring-boot-starter-amqp` was reused for generic AMQP 1.0**, so an upgrade that keeps it loses the RabbitMQ classes.

```yaml
spring:
  rabbitmq:
    publisher-confirm-type: correlated
    publisher-returns: true
    template:
      mandatory: true
    listener:
      simple:
        prefetch: 20
        default-requeue-rejected: false
```

```java
@Configuration
class RabbitConfig {
    @Bean
    Declarables billingTopology() {
        var orders = new TopicExchange("orders");
        Queue deadLetters = QueueBuilder.durable("billing.order-placed.dlq").quorum().build();
        Queue queue = QueueBuilder.durable("billing.order-placed")
            .quorum()
            .deadLetterExchange("")
            .deadLetterRoutingKey(deadLetters.getName())
            .build();
        return new Declarables(orders, queue, deadLetters,
            BindingBuilder.bind(queue).to(orders).with("order.placed"));
    }

    @Bean
    MessageConverter rabbitJson(JsonMapper mapper) {
        return new JacksonJsonMessageConverter(mapper);
    }
}

@Component
class RabbitBillingListener {
    private final BillingHandler billing;

    RabbitBillingListener(BillingHandler billing) {
        this.billing = billing;
    }

    @RabbitListener(queues = "billing.order-placed")
    void on(EventEnvelope<OrderPlaced> event) {
        billing.handle(event);
    }
}

@Component
class RabbitPublisher {
    private final RabbitTemplate rabbit;

    RabbitPublisher(RabbitTemplate rabbit) {
        this.rabbit = rabbit;
    }

    void publish(String routingKey, EventEnvelope<?> event) throws Exception {
        var correlation = new CorrelationData(event.id().toString());
        rabbit.convertAndSend("orders", routingKey, event, correlation);
        var confirm = correlation.getFuture().get(5, TimeUnit.SECONDS);
        if (!confirm.ack() || correlation.getReturned() != null) {
            throw new IllegalStateException("Broker did not accept event " + event.id());
        }
    }
}
```

- **By default Spring requeues a failed message at once, forever.** `default-requeue-rejected: false` sends it to the dead-letter queue instead. For delayed retries, dead-letter to a queue with a TTL that routes back.
- The publisher checks both the confirm and the return: an unroutable message is still *confirmed*.
- Waiting for each confirm is slow. For volume, send a batch and then wait for all of them.

## ActiveMQ and Artemis (JMS)

Starter: `spring-boot-starter-artemis`, or `spring-boot-starter-activemq` for Classic. The code is the same.

```java
@Configuration
class JmsConfig {
    @Bean
    MessageConverter jmsJson(JsonMapper mapper) {
        var converter = new JacksonJsonMessageConverter(mapper);
        converter.setTargetType(MessageType.TEXT);
        converter.setTypeIdPropertyName("eventType");
        converter.setTypeIdMappings(Map.of("order-placed.v1", OrderPlacedEvent.class));
        return converter;
    }
}

record OrderPlacedEvent(UUID id, Instant time, OrderPlaced data) {}

@Component
class JmsBillingListener {
    private final BillingHandler billing;

    JmsBillingListener(BillingHandler billing) {
        this.billing = billing;
    }

    @JmsListener(destination = "billing.order-placed", concurrency = "2-8")
    void on(OrderPlacedEvent event) {
        billing.handle(new EventEnvelope<>(event.id(), "order-placed.v1", event.time(), event.data()));
    }
}

@Component
class JmsPublisher {
    private final JmsTemplate jms;

    JmsPublisher(JmsTemplate jms) {
        this.jms = jms;
    }

    void publish(OrderPlacedEvent event) {
        jms.convertAndSend("billing.order-placed", event, message -> {
            message.setStringProperty("JMSXGroupID", event.data().orderId()); // Order per key
            return message;
        });
    }
}
```

- Logical type names keep Java class names out of the contract, and stop a sender from choosing which class is created.
- Boot makes listener sessions transacted, so an exception causes redelivery. The number of attempts, the delay and the dead-letter address are **broker** settings:

```xml
<address-setting match="billing.order-placed">
   <dead-letter-address>billing.order-placed.dlq</dead-letter-address>
   <redelivery-delay>1000</redelivery-delay>
   <redelivery-delay-multiplier>2.0</redelivery-delay-multiplier>
   <max-delivery-attempts>5</max-delivery-attempts>
</address-setting>
```

Without a dead-letter address, Artemis discards the message after the last attempt.

## Amazon SQS

`spring-cloud-aws-starter-sqs` is a community project with its own version line. **Check its compatibility table before choosing a Boot version**, because support arrives later: https://github.com/awspring/spring-cloud-aws. In December 2026 the stable 4.2.x line supports Boot 4.0, and support for Boot 4.2 is still in pre-release. If you can't match versions, use the AWS SDK `SqsAsyncClient` directly.

```java
@Component
class SqsBillingListener {
    private final BillingHandler billing;

    SqsBillingListener(BillingHandler billing) {
        this.billing = billing;
    }

    @SqsListener(queueNames = "billing-order-placed", maxConcurrentMessages = "10",
        messageVisibilitySeconds = "60")
    void on(EventEnvelope<OrderPlaced> event) {
        billing.handle(event);
    }
}

@Component
class SqsPublisher {
    private final SqsTemplate sqs;

    SqsPublisher(SqsTemplate sqs) {
        this.sqs = sqs;
    }

    void publish(EventEnvelope<OrderPlaced> event) {
        sqs.send(to -> to.queue("billing-order-placed").payload(event));
    }
}
```

- The message is deleted only when the method returns normally. After an exception it reappears when the visibility timeout ends.
- Attempts and the dead-letter queue come from the queue's redrive policy, so define both in infrastructure code:

```hcl
resource "aws_sqs_queue" "billing_dlq" {
  name                      = "billing-order-placed-dlq"
  message_retention_seconds = 1209600
}

resource "aws_sqs_queue" "billing" {
  name                       = "billing-order-placed"
  visibility_timeout_seconds = 60
  receive_wait_time_seconds  = 20
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.billing_dlq.arn
    maxReceiveCount     = 5
  })
}
```

- By default the starter **creates a missing queue**, without a dead-letter queue. Set `spring.cloud.aws.sqs.queue-not-found-strategy=fail`.
- Messages from SNS arrive inside an SNS envelope unless raw message delivery is on.

## Without Spring

The same rules apply in any language:

1. Fetch a bounded batch.
2. For each message, process it in a transaction that also records its ID.
3. Acknowledge after the commit.
4. On a transient error, leave it unacknowledged or schedule a retry. On a permanent one, publish to the dead-letter queue, **wait for confirmation**, then acknowledge.
5. On shutdown, stop fetching, finish, acknowledge, close.
