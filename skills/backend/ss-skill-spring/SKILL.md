---
name: ss-skill-spring
description: Expert Spring Boot and the Spring ecosystem - Spring Framework, MVC, WebFlux, Data JPA, JDBC, Security, transactions, validation, components and Lombok, Actuator, Spring Cloud, Gateway, Spring Batch, Spring Integration, scheduling, caching, and testing with Testcontainers. For Kafka, RabbitMQ, JMS or SQS also use ss-skill-event-driven. Use whenever the task builds, changes, debugs, tests, secures or upgrades a Spring application, including REST APIs, controllers, services, repositories, "bean not found" or LazyInitializationException errors, N+1 queries, JWT or OAuth2 setup, and Spring Boot 2 or 3 to 4 migrations, even if the user only says "add an endpoint" in a Spring project.
---

# Spring

**Project rules first.** Follow the repository's `AGENTS.md` and existing conventions where they differ from this skill. If ss-global-guidelines is available and not yet loaded, read it too: it holds the shared rules on scope, errors, security, tests and what counts as done.

## 1. Establish the generation first

Check the Spring Boot version in the build file before writing anything. Boot 3 and Boot 4 differ in starters, packages and JSON library, so code for one often fails to compile on the other.

| | Boot 3.x | Boot 4.x (4.2 is the latest in December 2026) |
|---|---|---|
| Base | Framework 6, Security 6 | Framework 7, Security 7, Java 17 or later |
| MVC starter | `spring-boot-starter-web` | `spring-boot-starter-webmvc` |
| Kafka, Flyway | Library dependency was enough | Needs `spring-boot-starter-kafka`, `spring-boot-starter-flyway` |
| Test starters | `spring-boot-starter-test` | One per technology, such as `spring-boot-starter-webmvc-test` |
| JSON | Jackson 2, `com.fasterxml.jackson` | Jackson 3, `tools.jackson` (annotations keep the old package) |
| RabbitMQ starter | `spring-boot-starter-amqp` | The same up to 4.1; **`spring-boot-starter-rabbitmq` from 4.2** |
| HTTP clients | `RestTemplate` or `RestClient` | `RestClient`; `RestTemplate` and `TestRestTemplate` are deprecated from 4.2 |
| Mocks in context | `@MockBean`, or `@MockitoBean` from 3.4 | `@MockitoBean` only |
| Retry | `spring-retry` dependency | `@Retryable` built in, with `@EnableResilientMethods` |

New project: the latest Boot release with Java 25, provided every library you need supports it. Look the version up on Maven Central instead of trusting this table; a new minor appears every six months. Upgrading: read [references/boot-4-migration.md](references/boot-4-migration.md).

## 2. Structure

Package by feature, not by layer, so related code changes together and package-private visibility means something:

```
com.acme.orders/
  OrderController      HTTP only: map, validate, delegate
  OrderService         use cases and transaction boundaries
  Order                domain and entity
  OrderRepository
  dto/                 request and response records
```

- Constructor injection with `final` fields. No field `@Autowired`: it hides dependencies and complicates tests.
- Controllers hold no business logic. Services know nothing about `HttpServletRequest`.
- Never expose entities through the API. It couples clients to the schema, triggers lazy loading during serialisation, and allows mass assignment on input.
- Bind settings to a validated `@ConfigurationProperties` record rather than scattering `@Value`; bad configuration then fails at startup.

Read [references/components-and-lombok.md](references/components-and-lombok.md) when choosing between `@Component`, `@Service` and `@Bean`, resolving a missing, duplicate or circular bean, or working in a project that uses Lombok. In particular, never put `@Data` on a JPA entity.

## 3. Web API

```java
@RestController
@RequestMapping("/api/orders")
class OrderController {
    private final OrderService orders;

    OrderController(OrderService orders) {
        this.orders = orders;
    }

    @PostMapping
    ResponseEntity<OrderResponse> create(@Valid @RequestBody CreateOrderRequest request) {
        OrderResponse created = orders.create(request);
        return ResponseEntity.created(URI.create("/api/orders/" + created.id())).body(created);
    }
}

record CreateOrderRequest(@NotNull UUID customerId, @NotEmpty List<@Valid Line> lines) {
    record Line(@NotBlank String sku, @Positive int quantity) {}
}
```

- Return errors as `ProblemDetail` (RFC 9457) from one `@RestControllerAdvice` that extends `ResponseEntityExceptionHandler`. Never leak stack traces or SQL.
- Always cap page size. Prefer `Slice` or keyset pagination on large tables, since `Page` adds a count query.
- For outbound calls use `RestClient` or HTTP interfaces, and set connect and read timeouts. Use `WebClient` in reactive code.
- Choose MVC with virtual threads (`spring.threads.virtual.enabled=true`) for ordinary blocking services. Choose WebFlux for streaming or when the whole chain is already reactive; one blocking call on the event loop stalls everything.

## 4. Data and transactions

These cause most production problems in Spring applications:

- Put `@Transactional` on service methods, with `readOnly = true` for queries.
- **Self-invocation bypasses the proxy.** Calling `this.save()` from the same class ignores its `@Transactional`, `@Async`, `@Cacheable` and `@Retryable`.
- Checked exceptions do **not** roll back by default. Use unchecked exceptions or set `rollbackFor`.
- **No remote calls inside a transaction.** They hold a pooled connection while waiting. Write an outbox row and send after commit.
- Set `spring.jpa.open-in-view=false`, and fetch what you need in the service.
- Set `spring.jpa.hibernate.ddl-auto=validate`. Flyway or Liquibase owns the schema.
- Mark `@ManyToOne` and `@OneToOne` as `LAZY`; they default to eager.
- Fix N+1 with a fetch join, `@EntityGraph` or a DTO projection. Don't combine a collection fetch join with pagination, because Hibernate then pages in memory.
- Use `@Version` for optimistic locking wherever two users can edit the same row.
- Pool size is a limit for the database, not a performance dial. Start near 10 per instance and multiply by instance count.

Read [references/data-and-security.md](references/data-and-security.md) for locking, batch writes, and complete security configurations.

## 5. Security

- Define a `SecurityFilterChain` bean ending in `anyRequest().denyAll()` or `.authenticated()`.
- For APIs, act as an OAuth2 resource server and validate issuer **and audience**. Don't write your own JWT filter.
- Check object ownership in the service or query (`findByIdAndOwnerId`), not only roles on the route.
- Disable CSRF only for stateless APIs that don't authenticate with cookies.
- Expose only `health`, `info` and `prometheus` from Actuator. `env` and `heapdump` leak secrets.

## 6. Other Spring projects

Read the matching reference before writing code, because defaults here cause silent faults:

- [references/batch-scheduling-caching.md](references/batch-scheduling-caching.md): Spring Batch jobs, `@Scheduled` with several instances, `@Cacheable`.
- [references/cloud-reactive-integration.md](references/cloud-reactive-integration.md): Spring Cloud versions, Gateway, circuit breakers, WebFlux, Spring Integration.
- Messaging: ss-skill-event-driven has listener and publisher code for each broker.

## 7. Resilience and observability

- Timeouts first, then bounded retries on idempotent calls, then circuit breakers. A retry without a timeout makes things worse.
- When logging or telemetry is requested, ss-skill-java has the setup in its `logging-and-telemetry` reference: Log4j 2 or Logback, safe structured logs, and OpenTelemetry export.
- Micrometer for metrics with low-cardinality tags. Never tag by user ID.
- Separate liveness from readiness. Liveness must not check the database, or a database blip restarts every instance.
- Set `server.shutdown=graceful` (the default since Boot 3.4), with a termination period longer than the shutdown timeout.

## 8. Testing

| What | How |
|---|---|
| Business logic | Plain JUnit, no Spring context |
| HTTP level assertions | `RestTestClient` or MockMvc |
| Controller, validation, security rules | `@WebMvcTest` with `@MockitoBean` service |
| Repositories and queries | `@DataJpaTest` with Testcontainers, not H2 |
| Critical flows | A few `@SpringBootTest` with Testcontainers and `@ServiceConnection` |

Every distinct combination of mocks and properties creates another cached context, so keep configurations uniform to keep the suite fast.

## Before finishing

- [ ] Starters, packages and annotations match the project's Boot generation.
- [ ] Schema change has a migration that the previous version tolerates.
- [ ] Input validated; errors return `ProblemDetail`; entities not exposed.
- [ ] Authorisation has a test for the **denied** case.
- [ ] SQL checked for N+1 on any new relationship.
- [ ] Timeouts on every outbound client.
- [ ] Tests ran, including the Testcontainers ones, or you said they did not.
