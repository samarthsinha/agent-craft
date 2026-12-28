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

## 2. Choose the simplest design that works

Start with the first row that meets the stated need. Move down only for a requirement you can quote from the request, and say which one it was.

| Need | Start with | Move up when |
|---|---|---|
| Transform or copy many rows in one database | One `insert ... select` or `update`, per day or key range | Each row needs Java logic or a remote call: then Spring Batch |
| Run on a schedule | `@Scheduled` with a database lock, or a platform cron job | Runs need history, restart in the middle and skip rules: Spring Batch |
| Query | A derived method or `@Query` | Filters combine freely: specifications |
| React to something in the same process | A method call | Several independent listeners: application events. Must survive a crash: outbox |
| Concurrent blocking calls | MVC with virtual threads | Streaming, or already reactive throughout: WebFlux |
| Slow read | An index or a better query | Still too slow and staleness is acceptable: cache |

- Match the size of the answer to the request. Don't add layers, interfaces with one implementation, profiles, endpoints or modules that nobody asked for. Mention them in a sentence instead.
- A small service needs a controller, a service, a repository and response records. Package by feature.
- Settings go in a validated `@ConfigurationProperties` record, but one or two don't justify a class.

Read [references/components-and-lombok.md](references/components-and-lombok.md) when resolving a missing, duplicate or circular bean, or when the project uses Lombok. Never put `@Data` on a JPA entity.

## 3. Web API and security

- Never expose entities. Return errors as `ProblemDetail` from one `@RestControllerAdvice`.
- Cap page size. `Page` adds a count query; `Slice` doesn't.
- Set connect and read timeouts on every outbound client.
- Act as an OAuth2 resource server and validate issuer **and audience**. Don't write your own JWT filter.
- Check object ownership in the query (`findByIdAndOwnerId`), not only roles on the route, and test the denied case.
- End the `SecurityFilterChain` in `denyAll()` or `authenticated()`. Disable CSRF only where cookies don't authenticate.
- Expose only `health`, `info` and `prometheus` from Actuator. `env` and `heapdump` leak secrets.
- Liveness must not check the database, or a database blip restarts every instance.

## 4. Data and transactions

These cause most production problems in Spring applications:

- **Self-invocation bypasses the proxy**, so `this.save()` ignores `@Transactional`, `@Async`, `@Cacheable` and `@Retryable`.
- Checked exceptions do **not** roll back by default.
- **No remote calls inside a transaction.** They hold a pooled connection while waiting.
- Set `spring.jpa.open-in-view=false` and `spring.jpa.hibernate.ddl-auto=validate`. Flyway or Liquibase owns the schema.
- `@ManyToOne` and `@OneToOne` are eager by default. Mark them `LAZY`.
- A collection fetch join with pagination makes Hibernate page in memory.
- Use `@Version` wherever two users can edit the same row.
- Connections used are pool size times instances. Start near 10 per instance.

Read [references/data-and-security.md](references/data-and-security.md) for locking, batch writes, and complete security configurations.

## 5. Other Spring projects

Read the matching reference before writing code, because defaults here cause silent faults:

- [references/batch-scheduling-caching.md](references/batch-scheduling-caching.md): nightly and bulk work, Spring Batch, `@Scheduled` with several instances, `@Cacheable`.
- [references/cloud-reactive-integration.md](references/cloud-reactive-integration.md): Spring Cloud versions, Gateway, circuit breakers, WebFlux, Spring Integration.
- Messaging: ss-skill-event-driven has listener and publisher code for each broker.
- Logging and telemetry: ss-skill-java has the setup in its `logging-and-telemetry` reference.

## 6. Testing

Plain JUnit for logic, `@WebMvcTest` with a `@MockitoBean` service for HTTP and security rules, and `@DataJpaTest` with Testcontainers, not H2, for queries. Keep `@SpringBootTest` for a few critical flows. Each distinct set of mocks and properties creates another cached context.

## Before finishing

- [ ] Starters, packages and annotations match the project's Boot generation.
- [ ] Every class and dependency you added serves a stated requirement.
- [ ] Authorisation has a test for the **denied** case.
- [ ] A schema change has a migration that the previous version tolerates.
- [ ] Tests ran, including the Testcontainers ones, or you said they did not.
