# Transactions and distribution

Use this to design something that must be all or nothing, to explain ACID, or to reason about what a commit means once there is more than one node.

## Contents
- ACID, and what it doesn't promise
- Designing an atomic operation
- Isolation anomalies
- Reading changes incrementally
- When there are several nodes
- PostgreSQL replication
- Retrying when the commit outcome is unknown
- MongoDB
- Across databases and services
- Explaining a design

## ACID, and what it doesn't promise

| Property | Means | Often misread as |
|---|---|---|
| **Atomicity** | All writes of a transaction happen, or none | "Safe with concurrent users". That is isolation |
| **Consistency** | Declared constraints hold after each commit | "The data is right". The database enforces only the rules you declared. It is also a different idea from the C in CAP |
| **Isolation** | Concurrent transactions don't disturb each other, **up to the chosen level** | "As if they ran one at a time". Only `serializable` gives that, and it is rarely the default |
| **Durability** | A committed write survives a crash | "It can't be lost". On one node it survives a restart, not the loss of the disk or an asynchronous failover |

## Designing an atomic operation

1. Write the invariant as a sentence: "stock never goes below zero", "a payment is recorded once".
2. Choose the simplest mechanism that holds it:

| Situation | Mechanism |
|---|---|
| The rule fits one row or one table | A constraint |
| Read, decide, write on one row | One conditional `update`, then check the row count |
| Logic needs the row first | `select ... for update`, or a version column with a retry |
| The rule spans rows | `serializable` with retries, or lock a parent row that represents the group |
| Database plus message, email or remote API | Outbox row in the same transaction, sent afterwards |
| Several databases or services | See "Across databases and services" |

3. **Plan for the unknown outcome.** If the connection drops during `commit`, the client can't tell whether it succeeded. Give the operation an idempotency key with a unique constraint, so that a retry is safe.
4. Retry the **whole** transaction on serialisation failures and deadlocks, including its reads, with a limit.

Two opposite transfers can deadlock, so update accounts in ID order.

## Isolation anomalies

| Anomaly | Example | Prevented in PostgreSQL from |
|---|---|---|
| Dirty read | Reading uncommitted data | Always |
| Non-repeatable read | The same row differs on a second read | `repeatable read` |
| Lost update | Two sessions read 10, and both write 9 | `repeatable read` (one fails), or an atomic update at any level |
| Write skew | Two doctors each see the other on call, and both go off call | `serializable` only |

Level names aren't portable. "Repeatable read" and the default level differ between engines, so check the documentation of the one in use.

## Reading changes incrementally

`now()` is the start of the transaction, and sequence values are taken before commit. So rows do **not** become visible in the order of `updated_at` or `id`, and "greater than the last one seen" skips rows that commit late.

| Approach | Fits |
|---|---|
| Overlap: read again from a few minutes before the last run, and apply by key | Transactions are short and the target can upsert. Choose the overlap from the longest transaction, and limit that with a timeout |
| Snapshot boundary: store `pg_current_xact_id()` in each row on insert and update, and read rows below `pg_snapshot_xmin(pg_current_snapshot())` | Nothing may be missed. One long transaction delays the export instead of losing rows |
| Logical decoding or change data capture | Deletes matter, or many tables |

```sql
-- Take the upper bound first. The next run starts from it.
select pg_snapshot_xmin(pg_current_snapshot()) as upper_bound;

select * from orders where changed_xid >= $1 and changed_xid < $2 order by changed_xid, id;
```

`changed_xid` is an `xid8` column with an index, set by a trigger on insert and update, or by a default on insert and a trigger on update. Adding the default doesn't rewrite the table: every existing row gets the migration's own ID. Transaction IDs restart in a database restored from a logical dump, so export everything once after such a move.

## When there are several nodes

Answer these for each kind of data:

- **When is a write acknowledged?** An acknowledgement from one node can be lost with that node. With asynchronous replicas, failover loses the last commits.
- **Where do reads go?** A replica can be behind, so a user may not see their own change.
- **What happens in a network partition?** Either the minority side refuses writes, or both accept them and conflicts must be resolved. With several writable primaries, last-write-wins silently drops data.
- **Who is the primary?** Failover needs a majority vote and fencing of the old primary, or two nodes accept writes.
- **Is the transaction on one shard?** Choose the key so that data changed together lives together.
- **Are clocks involved?** Don't order events by wall-clock time, and don't trust a lock with a timeout unless the protected resource checks a fencing token.

## PostgreSQL replication

`synchronous_commit` sets what a commit waits for. It can be set per transaction, so only critical writes need to pay for it:

| Value | Waits for |
|---|---|
| `off` | Nothing. A crash can lose recent commits, without corruption |
| `local` | Local disk |
| `remote_write` | The standby's operating system has it |
| `on` | The standby's disk has it, **only if `synchronous_standby_names` is set**; otherwise the same as `local` |
| `remote_apply` | The standby has applied it, so reads there see it |

- `synchronous_standby_names = 'ANY 1 (a, b)'` with two standbys tolerates the loss of one. With a single synchronous standby, losing it blocks all writes.
- `statement_timeout` does not end the wait for a standby. The commit waits until a standby answers or someone cancels it.
- Automatic failover needs an external tool that does the voting and fencing.

## Retrying when the commit outcome is unknown

With synchronous replication, a waiting commit is **already committed locally**. It isn't visible to others while it waits. If the wait is cancelled or the connection ends, it becomes visible although no standby may have it. A cancelled wait even returns success, with a warning.

So a retry that finds its idempotency key has proof of a local commit only. If it tells the customer "done" and the primary then fails, the money movement is gone. The retry must make a new write and wait for it, because a standby that has the later commit also has the earlier one:

```sql
begin;
insert into transfers (idempotency_key, from_id, to_id, amount)
values ($1, $2, $3, $4)
on conflict (idempotency_key) do update set last_seen_at = now()   -- writes, so this commit waits
returning (xmax = 0) as is_new;
-- is_new: move the money, checking row counts. Otherwise: skip that, it is already done.
commit;   -- confirm only if this returns without an error or a warning
```

- `on conflict do nothing` and a plain `select` write nothing, so their commit doesn't wait. This was confirmed on PostgreSQL 19.
- Compare the stored amount and accounts with the request, and reject a key that is reused for something else.
- Collect warnings from the driver, for example `Connection.getWarnings()` in JDBC, or treat every cancelled commit as unknown.
- With asynchronous replication no retry can prove this. Say that the last commits may be lost, and reconcile after a failover.

## MongoDB

- One document write is atomic. Multi-document transactions work across shards, at a higher cost.
- `w: "majority"` survives failover. `w: 1` can be rolled back.
- Read concern `majority` never returns data that could be rolled back; `snapshot` gives a transaction one view; `linearizable` also guarantees the latest value, for single documents and more slowly.

## Across databases and services

| Option | Gives | Costs |
|---|---|---|
| Put the data in one service | Real ACID | Rethinking the boundary. Try this first |
| Outbox and idempotent consumer | Reliable hand-over, eventually consistent | A delay, and duplicates to handle |
| Saga with compensation | A business process across owners | No isolation: others see the intermediate states |
| Two-phase commit | Atomic commit across resources | Blocks while the coordinator is down, holding locks; many brokers and services don't support it |

In PostgreSQL, `prepare transaction` is disabled by default. A forgotten prepared transaction holds its locks and stops vacuum, so only use it with a transaction manager and an alert on `pg_prepared_xacts`.

## Explaining a design

When asked to explain an atomic design, cover in this order: the invariant, the mechanism that holds it, two concurrent requests step by step, a crash at each step, and what changes with replicas or shards. State the engine, version and isolation level that the explanation depends on.
