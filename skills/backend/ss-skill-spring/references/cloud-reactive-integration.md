# Spring Cloud, WebFlux and Spring Integration

Examples compiled against Spring Boot 4.2 and Spring Cloud 2026.0.

## Contents
- Spring Cloud: versions
- Spring Cloud: which parts to use
- Gateway
- Circuit breakers
- WebFlux
- Spring Integration

## Spring Cloud: versions

The release train must match the Boot version. A mismatch fails in confusing ways at startup.

| Spring Boot | Spring Cloud |
|---|---|
| 4.2.x | 2026.0.x |
| 4.0.x, 4.1.x | 2025.1.x (from 2025.1.2 for Boot 4.1) |
| 3.5.x | 2025.0.x |

Import `spring-cloud-dependencies` as a BOM and leave versions off individual starters. Check https://spring.io/projects/spring-cloud for newer rows.

## Spring Cloud: which parts to use

Much of Spring Cloud predates Kubernetes. Use what the platform doesn't already provide.

| Need | On Kubernetes or a cloud platform | Otherwise |
|---|---|---|
| Service discovery | Platform DNS and services | Eureka or Consul |
| Configuration | ConfigMaps, secret manager | Config Server |
| Load balancing | Platform service, or a mesh | Spring Cloud LoadBalancer |
| Edge routing | Managed gateway or ingress; Spring Cloud Gateway when routing needs Java logic | Spring Cloud Gateway |
| Circuit breaker | Resilience4j through Spring Cloud CircuitBreaker | Same |
| Declarative HTTP client | HTTP interfaces from Spring Framework | Same. OpenFeign is feature-complete, so don't choose it for new code |
| Tracing | Micrometer Tracing with OpenTelemetry. Sleuth ended with Boot 2 | Same |
| Broker abstraction | Use Spring Kafka or Spring AMQP directly, unless you really switch brokers | Spring Cloud Stream |

If you use Config Server: secure it, encrypt secrets, and decide what happens when it is down at startup. Use `spring.config.import=optional:configserver:` only if the defaults are safe.

## Gateway

Choose `spring-cloud-starter-gateway-server-webmvc` for servlet applications and `-webflux` for reactive ones. Don't mix them.

```java
@Configuration
class GatewayRoutes {

    @Bean
    RouterFunction<ServerResponse> orders() {
        return GatewayRouterFunctions.route("orders")
            .route(RequestPredicates.path("/api/orders/**"), HandlerFunctions.http())
            .before(BeforeFilterFunctions.uri("http://orders:8080"))
            .before(BeforeFilterFunctions.removeRequestHeader("X-User-Id"))
            .build();
    }
}
```

- Remove identity headers sent by clients before adding your own. Otherwise anyone can claim to be another user.
- Keep business logic out of the gateway. It should route, authenticate, limit and observe.
- Services must still authorise. The gateway isn't the only way to reach them.
- Set connect and response timeouts, and a request size limit.

## Circuit breakers

```java
Rates current(String currency) {
    return circuitBreakers.create("rates").run(
        () -> ratesClient.latest(currency),
        failure -> lastKnownRates(currency, failure));
}
```

- Configure a time limit with it. A breaker that waits 30 seconds per failure protects nothing.
- A fallback must be honest: mark stale data as stale. Never return an empty list that looks like "no results".
- Don't count client errors (4xx) as failures.
- Export the breaker state as a metric, and alert when it opens.

## WebFlux

Choose it for streaming, server-sent events, or very many idle connections. For ordinary request and response work, MVC with virtual threads is as scalable and far easier to debug.

```java
@RestController
class QuoteController {
    private final WebClient suppliers;

    QuoteController(WebClient.Builder builder) {
        this.suppliers = builder.baseUrl("http://suppliers:8080").build();
    }

    @GetMapping("/api/quotes")
    Flux<Quote> quotes(@RequestParam List<String> supplierIds) {
        return Flux.fromIterable(supplierIds)
            .flatMap(this::quote, 8); // At most eight calls at once
    }

    private Mono<Quote> quote(String supplierId) {
        return suppliers.get()
            .uri("/quotes/{id}", supplierId)
            .retrieve()
            .bodyToMono(Quote.class)
            .timeout(Duration.ofSeconds(2))
            .retryWhen(Retry.backoff(2, Duration.ofMillis(200)).jitter(0.5)
                .filter(QuoteController::isTransient))
            .onErrorResume(error -> Mono.empty()); // Partial results are acceptable here
    }

    private static boolean isTransient(Throwable error) {
        return error instanceof TimeoutException
            || error instanceof WebClientResponseException response && response.getStatusCode().is5xxServerError();
    }
}
```

- **Never block on an event-loop thread:** no JDBC, `block()` or `Thread.sleep`. Wrap an unavoidable blocking call with `subscribeOn(Schedulers.boundedElastic())`. BlockHound finds violations in tests.
- Nothing happens without a subscription. Return the publisher; calling `subscribe()` inside a handler loses errors, cancellation and context.
- `flatMap` runs concurrently and unordered, `concatMap` one at a time in order. Always give `flatMap` a limit when it calls a service.
- Use R2DBC for reactive database access. Transactions work through the Reactor context, not thread-locals.
- `ThreadLocal` values such as MDC need context propagation.
- From Boot 4.2, multipart parts are limited to 1 MB on disk and 50 parts by default.
- Test with `WebTestClient` and `StepVerifier`, using virtual time for delays.

## Spring Integration

Use it to connect to files, FTP, mail and similar systems with polling, filtering and routing. For plain Kafka or RabbitMQ consumers it adds a layer without a benefit.

```java
@Bean
IntegrationFlow supplierFiles(SupplierImport supplierImport) {
    return IntegrationFlow
        .from(Files.inboundAdapter(new File("/data/inbox"))
                .patternFilter("*.csv")
                .useWatchService(false),
            endpoint -> endpoint.poller(Pollers.fixedDelay(Duration.ofSeconds(10))
                .maxMessagesPerPoll(5)
                .errorChannel("importErrors")))
        .handle(File.class, (file, headers) -> {
            supplierImport.load(file.toPath());
            return file;
        })
        .handle(Files.outboundGateway(new File("/data/processed")).deleteSourceFiles(true))
        .nullChannel();
}
```

- Files may be read while still being written. Ask the sender to write under a temporary name and rename, or wait until the size is stable.
- The default filter remembers seen files in memory only. Use a persistent metadata store with several instances or restarts.
- Handle `importErrors` explicitly: move the file aside and alert.
- A channel without a queue runs in the caller's thread and transaction. Adding a queue or executor channel ends both.
