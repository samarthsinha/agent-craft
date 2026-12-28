---
name: ss-skill-databases
description: Expert database design and tuning for PostgreSQL and MongoDB, plus Redis as a cache and guidance on choosing a datastore. Use whenever the task involves schema or document modelling, SQL or aggregation queries, indexes, slow queries, EXPLAIN plans, migrations on live tables, transactions, ACID, atomic operations, replication, isolation, locking, normalisation and denormalisation, deadlocks, pagination, partitioning, sharding, connection pools, multi-tenancy or caching, even if the user just says "add a column", "this query is slow" or "where should I store this".
---

# Databases

A schema outlives the code around it. Put invariants in the database, design from the queries, and assume every change happens on a live table.

**Project rules first.** Follow the repository's `AGENTS.md` and existing conventions where they differ from this skill. If ss-global-guidelines is available and not yet loaded, read it too: it holds the shared rules on scope, errors, security, tests and what counts as done.

## 1. Gather the facts

Before recommending anything, find out: engine and version, table sizes and growth, the most frequent queries, read/write ratio, and consistency needs. If you can't find them, state your assumption, because advice for ten thousand rows is often wrong for a billion.

## 2. Choose the store

Start with **PostgreSQL** unless a stated need rules it out. It also covers JSON, full-text search, moderate queues and vectors, and one database is cheaper to operate than three. "The schema is flexible" is not a reason for MongoDB: the schema then lives in application code, where nothing enforces it. Never write to two stores in one request without an outbox or change data capture.

## 3. Failures that look like success

Each of these passes a quick test and loses or hides data later. The PostgreSQL ones were reproduced on version 19.

| Looks fine | What really happens | Do |
|---|---|---|
| `create index concurrently if not exists` in a rerun migration | After an interrupted build, an **invalid** index keeps the name. The rerun skips it and succeeds, and no query uses it | Check `pg_index.indisvalid`, then `reindex index concurrently` or drop and create |
| `COMMIT` with synchronous replication returns success | If the wait was cancelled, it still succeeds, with only a **warning**. The write may exist on one node | Treat the warning as "unknown" |
| A retry finds its idempotency key and reports "done" | The found row may never have been replicated. Reading it, or `on conflict do nothing`, doesn't wait for the standby | Confirm with a write that waits. See the transactions reference |
| Incremental export with `updated_at > last_seen` | A transaction that started earlier can commit later, behind the marker, and is skipped for good | Overlap the window and apply idempotently, or bound by snapshot |
| Read, check, then insert | Two sessions both pass the check | A constraint, or one conditional statement |

## 4. Rules for both engines

- **Compound index order:** equality columns first, then sort, then range. Every index slows writes.
- **Keyset pagination** for deep lists, not `OFFSET`.
- **Read the plan before and after**, at production-like volume.
- **Bound everything:** statement timeout, lock timeout, pool size, result size. No network calls inside a transaction.
- Migrations use a separate role that owns the schema.

## 5. Pick the reference

- PostgreSQL work, including types, indexes, plans, safe migrations, locking and multi-tenancy: read [references/postgresql.md](references/postgresql.md).
- Atomic designs, retries after a lost connection, incremental reads, ACID explained, and what changes with replicas, shards or several services: read [references/transactions-and-distribution.md](references/transactions-and-distribution.md).
- A new schema, denormalising, or leaving room for later extension: read [references/modelling-for-change.md](references/modelling-for-change.md).
- MongoDB work, including embedding, indexes, aggregation, consistency and sharding: read [references/mongodb.md](references/mongodb.md).

## 6. Changing a live schema

Old and new code run together during a deployment, so use expand and contract:

1. **Expand:** add the new structure, nullable or with a constant default.
2. **Write both**, then backfill in small batches, committing each one.
3. **Switch reads** to the new structure and verify it.
4. **Contract:** drop the old structure in a later release.

Renaming a column in one step breaks every running instance. Never edit a migration that has already been applied anywhere shared; add another one.

Dropping or rewriting data is irreversible. Show the statement and its effect, and get explicit approval before running it against anything other than a disposable database.

## 7. Caching

First ask whether an index solves the problem. If you do cache, set a TTL with jitter on every key, write down how stale data may be, invalidate after commit, and protect hot keys against stampedes. The system must still work with the cache empty.

## Before finishing

- [ ] Types, nullability and constraints express the real rules.
- [ ] Each new query has a supporting index, or a reason it needs none, with a plan to show it.
- [ ] The migration is safe under load and works with the previous release.
- [ ] Each denormalised copy has a source of truth, an update path and a way to rebuild it.
- [ ] Concurrent writers were considered: what happens if two run at once?
- [ ] Retries and reruns were considered: what happens if each step was interrupted?
