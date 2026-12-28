# Spring Batch, scheduling and caching

Examples compiled against Spring Boot 4.2 and Spring Batch 6.1.

## Contents
- Choosing between them
- Bulk work with one statement
- Spring Batch: setup
- Spring Batch: a restartable job
- Spring Batch: rules
- Scheduling
- Caching

## Choosing between them

| Work | Use |
|---|---|
| One statement can do it, even for millions of rows | SQL, started by `@Scheduled` with a lock |
| Each row needs Java logic or a remote call, and must resume where it stopped | Spring Batch |
| Reacting to each event as it happens | A message consumer |

## Bulk work with one statement

A nightly settlement of two million rows needs no job framework if the rule fits in SQL. The statement is atomic, so a crash leaves nothing half done, and running it again completes the work:

```java
@Transactional
public int settle(LocalDate day) {
    return jdbc.sql("""
            insert into settlements (payment_id, amount, day)
            select id, amount, paid_on from payments
            where paid_on between :from and :day
            on conflict (payment_id) do nothing
            """)
        .param("from", day.minusDays(3)) // Picks up payments that were committed late
        .param("day", day)
        .update();
}
```

- It needs a unique constraint on `payment_id` and an index on `paid_on`.
- **Rows can appear after the run**, because a transaction that began earlier may commit later, or a source may deliver late. Repeat a few past days each night. A `max(id)` or "last run" watermark misses such rows for good.
- If one transaction is too long, commit per day or key range. The unique constraint still makes a repeat safe.
- Give it its own statement timeout.

## Spring Batch: setup

**From Boot 4, `spring-boot-starter-batch` keeps job metadata in memory only.** Restart after a crash then doesn't work, and an upgraded application silently stops recording runs. Use `spring-boot-starter-batch-jdbc` when either matters.

```yaml
spring:
  batch:
    job:
      enabled: false # Otherwise every start of the application runs the job
    jdbc:
      initialize-schema: never # Create the batch tables with your migration tool
```

Batch 6 moved packages: jobs are in `org.springframework.batch.core.job`, readers and writers in `org.springframework.batch.infrastructure.item`. On Boot 3 (Batch 5), pass the transaction manager as `chunk(500, transactionManager)`, and use the old packages.

## Spring Batch: a restartable job

```java
@Configuration
class SettlementJobConfig {

    record Payment(UUID id, BigDecimal amount) {}
    record Settlement(UUID paymentId, BigDecimal amount, LocalDate day) {}

    @Bean
    Job settlementJob(JobRepository repository, Step settleStep) {
        return new JobBuilder("settlementJob", repository).start(settleStep).build();
    }

    @Bean
    Step settleStep(JobRepository repository, PlatformTransactionManager transactionManager,
                    JdbcPagingItemReader<Payment> paymentReader,
                    ItemProcessor<Payment, Settlement> settlementProcessor,
                    JdbcBatchItemWriter<Settlement> settlementWriter) {
        return new StepBuilder("settleStep", repository)
            .<Payment, Settlement>chunk(500)
            .transactionManager(transactionManager)
            .reader(paymentReader)
            .processor(settlementProcessor)
            .writer(settlementWriter)
            .faultTolerant()
            .retry(TransientDataAccessException.class)
            .retryLimit(3)
            .skip(InvalidPaymentException.class)
            .skipLimit(100)
            .build();
    }

    @Bean
    @StepScope
    JdbcPagingItemReader<Payment> paymentReader(DataSource dataSource,
            @Value("#{jobParameters['day']}") LocalDate day) throws Exception {
        return new JdbcPagingItemReaderBuilder<Payment>()
            .name("paymentReader")
            .dataSource(dataSource)
            .selectClause("select id, amount")
            .fromClause("from payments")
            .whereClause("where paid_on = :day")
            .parameterValues(Map.of("day", day))
            .sortKeys(Map.of("id", Order.ASCENDING))
            .dataRowMapper(Payment.class)
            .pageSize(500)
            .build();
    }

    @Bean
    @StepScope
    ItemProcessor<Payment, Settlement> settlementProcessor(
            @Value("#{jobParameters['day']}") LocalDate day) {
        return payment -> {
            if (payment.amount().signum() <= 0) {
                throw new InvalidPaymentException(payment.id());
            }
            return new Settlement(payment.id(), payment.amount(), day);
        };
    }

    @Bean
    JdbcBatchItemWriter<Settlement> settlementWriter(DataSource dataSource) {
        return new JdbcBatchItemWriterBuilder<Settlement>()
            .dataSource(dataSource)
            .sql("""
                insert into settlements (payment_id, amount, day)
                values (:paymentId, :amount, :day)
                on conflict (payment_id) do nothing
                """)
            .itemSqlParameterSourceProvider(SimplePropertySqlParameterSource::new)
            .assertUpdates(false) // A conflict updates no row, which is expected here
            .build();
    }
}
```

Start it with an identifying parameter:

```java
void settle(LocalDate day) throws Exception {
    var parameters = new JobParametersBuilder().addLocalDate("day", day).toJobParameters();
    JobExecution execution = jobOperator.start(settlementJob, parameters);
    if (execution.getStatus() != BatchStatus.COMPLETED) {
        throw new IllegalStateException("Settlement for " + day + " ended as " + execution.getStatus());
    }
}
```

## Spring Batch: rules

- **Job name plus identifying parameters is the identity of a run.** The same day can't complete twice, and a failed day resumes. Adding a timestamp or random parameter "to make it run" disables both protections.
- Give the reader a unique sort key and a name, since restart depends on both.
- Make the writer idempotent. A chunk that fails is written again.
- Don't filter on a column that the step itself updates while using an offset-based reader such as `JpaPagingItemReader`: pages shift and rows are missed.
- Every skip is lost data unless recorded. Add a `SkipListener` that stores the item and the reason.
- **`skipLimit` starts again at zero on every restart.** A limit of 5 let 8 bad records through across one restart when tested. If the limit applies to a business day, store the skips in a table with a unique key per item, and fail the run when that count exceeds the limit.
- A restarted reader continues after the last committed position, so rows that were committed behind it are missed. Finish with a statement that settles or reports what is left.
- To scale, first improve the query, then partition by key range. A multi-threaded step needs thread-safe components and gives up simple restart.
- Test with `@SpringBatchTest`: a normal run, a run that fails halfway and restarts, and bad records.

## Scheduling

`@Scheduled` runs in **every instance**. With three replicas a nightly invoice job sends three invoices. Take a lock, for example with ShedLock:

```java
@Scheduled(cron = "0 0 2 * * *", zone = "Europe/London")
@SchedulerLock(name = "nightlySettlement", lockAtMostFor = "1h", lockAtLeastFor = "1m")
void nightlySettlement() throws Exception {
    settle(LocalDate.now(clock).minusDays(1));
}
```

- Enable with `@EnableScheduling` and `@EnableSchedulerLock(defaultLockAtMostFor = "10m")`, plus a `LockProvider` bean.
- `lockAtMostFor` must exceed the longest possible run. If it expires, a second instance starts, so the work must still be idempotent.
- State the zone. Avoid times between 01:00 and 03:00 in zones with daylight saving, when a time may occur twice or never.
- The default scheduler has **one thread**, so a slow task delays all others. Set `spring.task.scheduling.pool.size`.
- Alert when the last success is too old, not only on errors.

## Caching

```java
@Cacheable(cacheNames = "product", key = "#id")
public ProductView product(UUID id) {
    return loadProduct(id);
}

@Transactional
@CacheEvict(cacheNames = "product", key = "#command.id()")
public void rename(RenameProduct command) {
    updateName(command);
}
```

- Self-invocation bypasses the cache, as with `@Transactional`.
- **The default in-memory cache has no expiry and no size limit.** Use Caffeine with both, or Redis with `spring.cache.redis.time-to-live`.
- Eviction may run before the transaction commits, letting a reader store the old value again. For Redis build the manager with `transactionAware()`, or evict in an after-commit listener. A short TTL limits the damage.
- A local cache differs between instances. Use Redis when that matters.
- Include the tenant or user in the key for anything not shared. Omitting it leaks data between customers.
- `sync = true` lets one thread per instance load a missing key.
- Cache DTOs, not entities. Changing a cached class breaks deserialisation during deployment, so version the cache name.
