# Java concurrency and performance

## Contents
- Fan-out with virtual threads
- Context: ThreadLocal or ScopedValue
- Concurrency defects to look for
- Diagnosing a running JVM
- Memory and GC
- Benchmarks

## Fan-out with virtual threads

Works on 21 and later with no preview flags. The semaphore protects the downstream service, since virtual threads remove the natural limit a pool gave you.

```java
List<Quote> fetchAll(List<Supplier> suppliers) throws InterruptedException {
    var permits = new Semaphore(20);
    try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
        List<Callable<Quote>> tasks = suppliers.stream()
            .<Callable<Quote>>map(supplier -> () -> {
                permits.acquire();
                try {
                    return client.quote(supplier);
                } finally {
                    permits.release();
                }
            })
            .toList();
        List<Quote> quotes = new ArrayList<>();
        for (Future<Quote> future : executor.invokeAll(tasks, 5, TimeUnit.SECONDS)) {
            try {
                quotes.add(future.get());
            } catch (ExecutionException | CancellationException e) {
                log.warn("Supplier quote unavailable", e);
            }
        }
        return quotes;
    }
}
```

This returns partial results by design. If every result is required, propagate the first failure instead. Closing the executor waits for running tasks, so the calls themselves also need client timeouts.

## Context: ThreadLocal or ScopedValue

`ScopedValue` (final in 25) is immutable, bounded to a call, and cheap with many threads. Prefer it for request context in new code. `ThreadLocal` remains fine where libraries need it, but remove it in `finally` on pooled threads, or one request sees another's data.

## Concurrency defects to look for

| Pattern | Problem | Fix |
|---|---|---|
| `if (!map.containsKey(k)) map.put(k, v)` | Race between check and act | `computeIfAbsent` |
| `volatile int count; count++` | Lost updates | `AtomicInteger` or `LongAdder` |
| Lock held across HTTP or DB call | Throughput collapses when it slows | Copy state, release, then call |
| Locks taken in different orders | Deadlock | One global order, or `tryLock` with timeout |
| `CompletableFuture.supplyAsync(blockingCall)` | Starves the common pool | Pass an executor |
| Unbounded queue in an executor | Memory grows until failure | Bounded queue and a rejection policy |
| `SimpleDateFormat` in a static field | Not thread-safe | `DateTimeFormatter` |

## Diagnosing a running JVM

Collect evidence before proposing a fix.

| Symptom | First step |
|---|---|
| Hanging or slow | `jcmd <pid> Thread.print`, three times, ten seconds apart; look for threads stuck in the same frame |
| Many virtual threads | `jcmd <pid> Thread.dump_to_file -format=json out.json` |
| High CPU | `jcmd <pid> JFR.start duration=60s filename=cpu.jfr`, then inspect hot methods |
| Memory growth | `jcmd <pid> GC.class_histogram` twice; then a heap dump and dominator tree |
| Memory growth outside heap | Start with `-XX:NativeMemoryTracking=summary`, then `jcmd <pid> VM.native_memory` |

A heap dump pauses the process and contains user data. Ask before taking one in production, and treat the file as sensitive.

Common leaks: unbounded static maps used as caches, listeners never removed, `ThreadLocal` on pooled threads, class loaders kept alive after redeploy.

## Memory and GC

- In containers set `-XX:MaxRAMPercentage=70` or so. Leave room for metaspace, thread stacks and direct buffers.
- Always set `-XX:+HeapDumpOnOutOfMemoryError` with a writable path, and `-XX:+ExitOnOutOfMemoryError` so the orchestrator restarts a broken process.
- G1 is the right default. Consider ZGC when pause times matter more than throughput. Change collectors on measurements, not on reputation.
- Reduce allocation before tuning flags. Most GC trouble is excess garbage or a leak.

## Benchmarks

Use JMH for micro-benchmarks. A hand-written `System.nanoTime()` loop measures warm-up and dead-code elimination. For service performance, load test with realistic data volume and concurrency, and report p95 and p99 rather than the mean.
