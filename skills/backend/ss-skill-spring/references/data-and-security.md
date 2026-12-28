# Spring data access and security in depth

## Contents
- Locking
- Batch writes
- Proxies and propagation
- Resource server configuration
- Object-level authorisation
- Error handling
- Testcontainers

## Locking

| Situation | Use |
|---|---|
| Users rarely edit the same row | `@Version`; map `ObjectOptimisticLockingFailureException` to 409 |
| Short, contended update | `@Lock(PESSIMISTIC_WRITE)` with a lock timeout |
| Counter or stock | One atomic statement: `update ... set stock = stock - :n where id = :id and stock >= :n`, then check the row count |
| Must be unique | A unique constraint, and handle the violation. A prior `existsBy` check is a race |

## Batch writes

Set `spring.jpa.properties.hibernate.jdbc.batch_size=50` and `hibernate.order_inserts=true`. **`IDENTITY` keys disable insert batching**, so use a sequence with a matching `allocationSize`, or assigned UUIDs. Flush and clear the persistence context every batch. For large loads use `JdbcClient`, `JdbcTemplate.batchUpdate` or Postgres `COPY` instead of JPA.

After a `@Modifying` query the persistence context is stale; set `clearAutomatically = true` if you continue to read.

## Proxies and propagation

- `@Transactional` has no effect on private methods or on self-invocation. Move the method to another bean.
- `REQUIRES_NEW` takes a second connection while the first is held. Under load this can deadlock the pool.
- Use `@TransactionalEventListener(phase = AFTER_COMMIT)` for in-process side effects. It is lost on a crash, so use an outbox when delivery matters.

## Resource server configuration

```java
@Configuration
@EnableMethodSecurity
class SecurityConfig {

    @Bean
    SecurityFilterChain api(HttpSecurity http) throws Exception {
        return http
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/actuator/health/**").permitAll()
                .requestMatchers(HttpMethod.GET, "/api/orders/**").hasAuthority("SCOPE_orders:read")
                .requestMatchers("/api/orders/**").hasAuthority("SCOPE_orders:write")
                .anyRequest().denyAll())
            .oauth2ResourceServer(oauth -> oauth.jwt(Customizer.withDefaults()))
            .sessionManagement(session -> session.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .csrf(csrf -> csrf.disable()) // Bearer tokens only; no cookie authentication
            .build();
    }
}
```

```yaml
spring:
  security:
    oauth2:
      resourceserver:
        jwt:
          issuer-uri: ${OIDC_ISSUER}
          audiences: orders-api
```

Without `audiences`, a token issued for another service by the same issuer is accepted here.

For a browser application, prefer server-side sessions or a backend-for-frontend with `HttpOnly`, `Secure`, `SameSite` cookies, and keep CSRF protection on. Tokens in `localStorage` are readable by any injected script.

CORS: list exact origins. Never combine a wildcard origin with credentials.

## Object-level authorisation

```java
@Transactional(readOnly = true)
public OrderResponse get(UUID orderId, String ownerId) {
    return orders.findByIdAndOwnerId(orderId, ownerId)
        .map(OrderResponse::from)
        .orElseThrow(() -> new OrderNotFoundException(orderId));
}
```

Return 404 rather than 403 when revealing that the object exists would itself be a leak.

## Error handling

```java
@RestControllerAdvice
class ApiExceptionHandler extends ResponseEntityExceptionHandler {

    @ExceptionHandler(OrderNotFoundException.class)
    ProblemDetail notFound(OrderNotFoundException e) {
        var problem = ProblemDetail.forStatusAndDetail(HttpStatus.NOT_FOUND, "Order not found");
        problem.setProperty("code", "ORDER_NOT_FOUND");
        return problem;
    }
}
```

Give clients a stable `code`. They will otherwise match on the message text.

## Testcontainers

```java
@TestConfiguration(proxyBeanMethods = false)
class ContainersConfig {
    @Bean
    @ServiceConnection
    PostgreSQLContainer postgres() {
        return new PostgreSQLContainer("postgres:18"); // Match the production major version
    }
}
```

Import it with `@Import(ContainersConfig.class)`. Before Boot 3.4, `@DataJpaTest` also needs `@AutoConfigureTestDatabase(replace = NONE)`; later versions keep a test container by default. Testcontainers 2 uses artifact `testcontainers-postgresql` and class `org.testcontainers.postgresql.PostgreSQLContainer`; version 1 uses artifact `postgresql` and the generic class in `org.testcontainers.containers`.
