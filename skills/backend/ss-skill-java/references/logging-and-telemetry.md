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

- Log an exception once, where it is handled.
- Put the trace ID on every line, and carry business identifiers through MDC. Clear it with `MDC.putCloseable` or in `finally`, or it leaks into the next request on a pooled thread. MDC doesn't follow work handed to another thread.

## Keeping logs safe

**Leave sensitive data out at the source.** Log an internal ID instead of a card number, token, name or email address. A record's generated `toString` prints every field, so override it on sensitive types:

```java
public record ApiToken(String value) {
    @Override
    public String toString() {
        return "ApiToken[redacted]";
    }
}
```

**Prevent forged entries.** A line break in user input can start a line that looks genuine. Say so when you explain the configuration. JSON output escapes it everywhere. In a Log4j pattern layout, encoding only the message is not enough, because **MDC values and exception messages carry input too**, and Log4j prints the exception after the pattern even if you don't mention it:

| Pattern | Still forgeable through |
|---|---|
| `%X{user} %enc{%m}{CRLF}%n` | MDC, exception message |
| `%enc{%X{user} %m}{CRLF}%n%ex` | Exception message |
| `%enc{%X{user} %m %ex}{CRLF}%n` | Line breaks: nothing. The stack trace is on one line |

A user name shown as `[%X{user}]` can still fake the rest of its line without a line break: `bob] Payments - approved`. Restrict such fields to expected characters: `%replace{%X{user}}{[^\w.@-]}{_}`.

**Mask only as a safety net.** Card numbers in free text sit next to other digits: `attempt 2 4111 1111 1111 1111`, `4111111111111111123` with the security code attached, `pan4111111111111111`. A pattern with `\b`, or a Luhn check on the whole run of digits, misses these. Find each run of digits with optional spaces or hyphens, test **every window of 13 to 19 digits** with Luhn, and replace the whole run if any window passes. Some harmless long numbers will be masked too; accept that.

```java
private static final Pattern DIGIT_RUN = Pattern.compile("\\d(?:[ -]?\\d){12,}");

static String redactCards(String text) {
    return DIGIT_RUN.matcher(text).replaceAll(run ->
        containsCard(run.group().replaceAll("[ -]", "")) ? "[card]" : Matcher.quoteReplacement(run.group()));
}

private static boolean containsCard(String digits) {
    for (int start = 0; start + 13 <= digits.length(); start++) {
        for (int end = start + 13; end <= Math.min(start + 19, digits.length()); end++) {
            if (passesLuhn(digits, start, end)) {
                return true;
            }
        }
    }
    return false;
}

private static boolean passesLuhn(String digits, int start, int end) {
    int sum = 0;
    for (int i = end - 1, fromRight = 0; i >= start; i--, fromRight++) {
        int digit = digits.charAt(i) - '0';
        int value = fromRight % 2 == 1 ? digit * 2 : digit;
        sum += value > 9 ? value - 9 : value;
    }
    return sum % 10 == 0;
}
```

Redact exception messages as well; they can hold SQL values or URLs with tokens.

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
- [ ] A line break in the message, in an MDC value and in an exception message each produces one log entry.
- [ ] Search the output for a known test password or token and find nothing.
- [ ] The service still starts and serves traffic when the collector is down.
