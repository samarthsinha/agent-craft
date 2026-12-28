# Moving to Spring Boot 4

Official guide: https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Migration-Guide. Read it for anything not covered here.

## Order of work

Make each step a separate commit that builds and passes tests.

1. Upgrade to the latest **3.5.x** first and clear every deprecation warning. Deprecated 3.x APIs are removed in 4.0.
2. Confirm Java 17 or later, and that third-party starters have Boot 4 versions. This is the usual blocker.
3. Change the parent version. Add `spring-boot-properties-migrator` temporarily; it reports renamed properties at startup.
4. If compilation fails widely, use `spring-boot-starter-classic` and `spring-boot-starter-test-classic` as a bridge. Remove them at the end.
5. Replace starters, fix imports, then migrate Jackson, then tests.
6. Remove the migrator and the classic starters.
7. Then move one minor at a time to the latest. Each removes what an earlier one deprecated.

## Changes after 4.0

| Version | Check |
|---|---|
| 4.1 | `layertools` jar mode removed; deferred JPA bootstrap needs an executor |
| 4.2 | RabbitMQ: `spring-boot-starter-amqp` now means AMQP 1.0, so change to `spring-boot-starter-rabbitmq`, and `org.springframework.boot.amqp` to `org.springframework.boot.rabbitmq` |
| 4.2 | `RestTemplate` and `TestRestTemplate` deprecated; use `RestClient` and `RestTestClient` |
| 4.2 | `server.forward-headers-strategy` replaced by `server.request.header.forwarded.strategy`; `X-Forwarded-Prefix` ignored unless enabled |
| 4.2 | WebFlux multipart limits on by default |
| 4.2 | Images built with Paketo buildpacks may fail at startup because of Spring Cloud Bindings; set `BP_SPRING_CLOUD_BINDINGS_DISABLED=true` |

OpenRewrite recipes automate many renames. Review their diff like any other change.

## What breaks

| Area | Change |
|---|---|
| Spring Batch | `spring-boot-starter-batch` no longer stores metadata in the database; use `spring-boot-starter-batch-jdbc` to keep it |
| Starters | `web` → `webmvc`, `aop` → `aspectj`, `web-services` → `webservices` |
| Auto-configuration | Split into modules. A bare `flyway-core` or `spring-kafka` dependency no longer configures itself; use the starter |
| Undertow | Support removed; use Tomcat or Jetty |
| Packages | Boot classes moved to `org.springframework.boot.<technology>` |
| Jackson | Group and package `tools.jackson`; `ObjectMapper` → `JsonMapper`; exceptions are unchecked; annotations remain in `com.fasterxml.jackson.annotation` |
| Test slices | `@WebMvcTest` is now in `org.springframework.boot.webmvc.test.autoconfigure`, `@DataJpaTest` in `org.springframework.boot.data.jpa.test.autoconfigure` |
| Mocks | `@MockBean` and `@SpyBean` removed; use `@MockitoBean` and `@MockitoSpyBean` |
| `@SpringBootTest` | No longer supplies MockMvc or `TestRestTemplate`; add `@AutoConfigureMockMvc` or `@AutoConfigureTestRestTemplate` |

## Jackson 3 is a data risk

Defaults changed: for example `null` for a primitive field and extra content after the JSON value are now rejected, and property order can differ. Code may compile while requests start failing or output changes under your clients. Before migrating, capture responses and messages as golden files, then compare. `spring.jackson.use-jackson2-defaults=true` keeps the earlier behaviour while clients adapt. Also check JSON stored in databases, caches and topics.

## Features worth adopting afterwards

- `@Retryable` and `@ConcurrencyLimit` in the framework, enabled with `@EnableResilientMethods`.
- API versioning in request mappings, such as `@GetMapping(path = "/{id}", version = "2")`.
- `@ImportHttpServices` to register groups of HTTP interface clients.
- JSpecify annotations across the portfolio, giving useful null checks with NullAway.
- From 4.1: `InetAddressFilter` on HTTP clients to block SSRF, and gRPC auto-configuration.
