# Transactions and distribution

Use this to design something that must be all or nothing, to explain ACID, or to reason about what a commit means once there is more than one node.

## Contents
- ACID, and what it doesn't promise
- Designing an atomic operation
- Isolation anomalies
- When there are several nodes
- PostgreSQL replication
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
| Several tables in one database | One short transaction |
| Database plus message, email or remote API | Outbox row in the same transaction, sent afterwards |
| Several databases or services | See "Across databases and services" |

3. **Plan for the unknown outcome.** If the connection drops during `commit`, the client can't tell whether it succeeded. Give the operation an idempotency key with a unique constraint, so that a retry is safe.
4. Retry the **whole** transaction on serialisation failures and deadlocks, including its reads, with a limit.

A transfer, complete:

```sql
begin;
insert into transfers (idempotency_key, from_id, to_id, amount)
values ('k-1', 1, 2, 50);                       -- a repeat fails here, so nothing below happens twice
update accounts set balance = balance - 50 where id = 1 and balance >= 50;   -- 0 rows: roll back
update accounts set balance = balance + 50 where id = 2;                     -- 0 rows: roll back
commit;
```

Two opposite transfers can deadlock, so lock or update accounts in ID order when that is likely.

## Isolation anomalies

| Anomaly | Example | Prevented in PostgreSQL from |
|---|---|---|
| Dirty read | Reading uncommitted data | Always |
| Non-repeatable read | The same row differs on a second read | `repeatable read` |
| Lost update | Two sessions read 10, and both write 9 | `repeatable read` (one fails), or an atomic update at any level |
| Write skew | Two doctors each see the other on call, and both go off call | `serializable` only |

Level names aren't portable. "Repeatable read" and the default level differ between engines, so check the documentation of the one in use.

## When there are several nodes

More nodes add questions that one node never raises. Answer them for each kind of data:

- **When is a write acknowledged?** After one node has it, or after a majority? An acknowledgement from one node can be lost if that node fails.
- **Where do reads go?** A replica can be behind, so a user may not see their own change. Read from the primary after a write, or wait for a known position.
- **What happens in a network partition?** Either the minority side refuses writes, or both sides accept them and conflicts must be resolved later. No setting avoids this choice. Even without a partition, stronger consistency costs a network round trip.
- **Who is the primary?** Failover needs a majority vote and fencing of the old primary, or two nodes accept writes (split brain). This is why clusters have an odd number of voters, spread over failure zones.
- **Is the transaction on one node?** With sharding, choose the key so that data changed together lives together. Cross-shard transactions cost more latency and fail in more ways.
- **Are clocks involved?** Clocks differ between nodes. Don't order events by wall-clock time, and don't trust a lock with a timeout unless the protected resource checks a fencing token.

| Topology | Atomic commit | Main risk |
|---|---|---|
| Single node | Full ACID locally | Loss of the node |
| Primary, asynchronous replicas | On the primary | Last commits lost on failover; stale replica reads |
| Primary, synchronous or majority commit | On the primary, stored elsewhere before acknowledgement | Slower writes; writes stop without enough replicas |
| Sharded | Per shard; coordinated across shards | Hot shards, cross-shard cost |
| Several writable primaries | Per node | Conflicts; last-write-wins silently drops data |
| Distributed SQL based on consensus | Across nodes, strongly consistent | Latency between regions; retries are part of normal use |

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
- If a waiting commit is cancelled, the transaction **is** already committed locally. An error there doesn't mean that it was rolled back.
- Automatic failover needs an external tool that does the voting and fencing.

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
