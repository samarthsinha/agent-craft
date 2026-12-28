# Logging and telemetry

Use this when logging or telemetry is part of the request, or when the service has none and you are setting it up. Don't replace a working logging stack as a side effect of another task. Examples were run with Spring Boot 4.2 and Log4j 2.26 in December 2026.

## Contents
- Choosing the backend
- What to log
- Keeping logs safe
- Log4j 2
- Structured logs in Spring Boot
- Metrics and traces
- Checking it

## Choosing the backend

Code always logs through **SLF4J**. The backend is a deployment choice:

| Situation | Backend |
|---|---|
| Spring Boot with no stated preference | Logback, the default |
| The team standardises on Log4j, or needs its asynchronous loggers or JSON templates | Log4j 2 |
| A library | None. Depend on `slf4j-api` only |

Have exactly one backend and one binding on the classpath. Log4j 1.x is unsupported, so replace it. For Log4j 2 take the current release; anything before 2.17.1 has known remote code execution or denial of service flaws. Check the resolved version with `mvn dependency:tree`, because it is often transitive.

## What to log

- `ERROR`: someone must act. `WARN`: unexpected but handled. `INFO`: a business event. `DEBUG`: off in production.
- Say what happened and to which entity: `Payment declined orderId=... reason=...`.
- Log an exception once, where it is handled, as the last argument.
- Put the trace ID on every line, and carry business identifiers through MDC. Clear it in `finally` or with `MDC.putCloseable`, or it leaks into the next request on a pooled thread. MDC doesn't follow work handed to another thread by itself.

## Keeping logs safe

1. **Leave sensitive data out at the source.** Never log passwords, tokens, session IDs, `Authorization` or `Cookie` headers, card numbers, or whole request and response bodies. Log an internal ID instead of a name or email address.
2. **Make sensitive types safe to print.** A record's generated `toString` prints every field:

```java
public record ApiToken(String value) {
    @Override
    public String toString() {
        return "ApiToken[redacted]";
    }
}
```

3. **Pattern masking is a safety net only.** A regular expression in the layout misses new formats and costs time on every line.
4. **Prevent log injection.** A user-supplied line break can forge a log entry. JSON output escapes it. In pattern layouts, encode the message: `%enc{%m}{CRLF}` in Log4j, `%replace(%msg){'[\r\n]+', '_'}` in Logback.
5. **Never use input as the format string.** Write `log.info("Search term={}", term)`, not `log.info(term)`.
6. Exception messages can hold data too, such as SQL values or URLs with tokens.
7. Restrict who can read logs, set a retention period, and keep audit events in a separate stream that the application can't edit.

## Log4j 2

In Spring Boot, exclude the default backend everywhere it arrives and add the Log4j starter:

```xml
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter</artifactId>
  <exclusions>
    <exclusion>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-logging</artifactId>
    </exclusion>
  </exclusions>
</dependency>
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-log4j2</artifactId>
</dependency>
<dependency>
  <groupId>org.apache.logging.log4j</groupId>
  <artifactId>log4j-layout-template-json</artifactId>
</dependency>
```

`log4j2-spring.xml`, writing JSON to standard output for the platform to collect:

```xml
<Configuration status="WARN">
  <Appenders>
    <Console name="json" target="SYSTEM_OUT">
      <JsonTemplateLayout eventTemplateUri="classpath:EcsLayout.json"/>
    </Console>
  </Appenders>
  <Loggers>
    <Logger name="com.acme" level="INFO"/>
    <Root level="WARN">
      <AppenderRef ref="json"/>
    </Root>
  </Loggers>
</Configuration>
```

Outside Spring Boot, use `log4j-slf4j2-impl` with SLF4J 2, import `log4j-bom`, and name the file `log4j2.xml`. Asynchronous loggers raise throughput but can lose the last events in a crash, so keep audit logging synchronous.

## Structured logs in Spring Boot

From Boot 3.4 no layout is needed, with either backend:

```properties
logging.structured.format.console=ecs
```

`logstash` and `gelf` are the other built-in formats. Include MDC values and key-value pairs: `log.atInfo().addKeyValue("orderId", id).log("Order placed")`.

## Metrics and traces

Choose one approach per service. Using both creates duplicate spans.

| Approach | Choose when |
|---|---|
| OpenTelemetry Java agent | No code changes wanted, mixed frameworks, or older services |
| Framework support, Micrometer in Spring Boot | You want it in the build, tested, and with custom business metrics |

Spring Boot 4, in addition to Actuator:

```xml
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-opentelemetry</artifactId>
</dependency>
```

```properties
spring.application.name=orders
management.tracing.sampling.probability=0.1
management.opentelemetry.tracing.export.otlp.endpoint=http://collector:4318/v1/traces
management.otlp.metrics.export.url=http://collector:4318/v1/metrics
```

On Boot 3 use `micrometer-tracing-bridge-otel` with `opentelemetry-exporter-otlp`, and the property `management.otlp.tracing.endpoint`.

Record work that matters to the business with one observation, which yields both a timer and a span:

```java
Observation.createNotStarted("invoice.export", registry)
    .lowCardinalityKeyValue("format", format)      // becomes a metric tag: few distinct values
    .highCardinalityKeyValue("invoice.id", id)     // goes on the span only
    .observe(() -> exporter.export(id));
```

- For each entry point and dependency, have rate, errors and duration.
- User IDs, order IDs and raw URLs as metric tags create a time series each and can bring down the metrics store.
- Build HTTP clients from the injected builder. A client made with `new` or a static factory drops the trace context.
- Attributes on spans follow the same rules on sensitive data as logs.
- Export to a collector, not directly to a vendor, so that credentials, sampling and redaction live in one place.

## Checking it

- [ ] One request produces log lines with a trace ID, and that trace arrives in the backend.
- [ ] A test value containing a line break produces one log entry, not two.
- [ ] Search the output for a known test password or token and find nothing.
- [ ] The service still starts and serves traffic when the collector is down.
