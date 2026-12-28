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

Start with **PostgreSQL** unless a specific need rules it out. It covers relational data, JSON, full-text search, geospatial data, moderate queues and vectors, and one database is much cheaper to operate than three.

| Need | Consider |
|---|---|
| Relations, constraints, ad hoc queries, reporting | PostgreSQL |
| Self-contained documents read and written whole, varied shapes, built-in sharding | MongoDB |
| Expiring data, counters, rate limits, cache | Redis or Valkey |
| Relevance-ranked search at scale | A search engine, fed from the primary store |
| Large analytical scans | A columnar warehouse |

"The schema is flexible" is not on its own a reason for MongoDB. The schema then lives in application code, where nothing enforces it. Never write to two stores in one request without an outbox or change data capture; they will diverge.

## 3. Rules for both engines

- **Constraints beat application checks.** Unique, foreign key, not null and check constraints hold under concurrency; a read followed by a write does not.
- **Index for queries that exist.** Every index slows writes and uses memory.
- **Compound index order:** equality columns first, then sort, then range.
- **Use keyset pagination** for deep lists. `OFFSET 100000` reads and discards all those rows.
- **Keep transactions short**, with no network calls inside.
- **Read the plan before and after a change.** Use production-like volumes; plans on tiny tables mean nothing.
- **Bound everything:** statement timeout, lock timeout, pool size, result size.
- **Application credentials don't own the schema.** Migrations use a separate role.
- Backups count only when a restore has been tested.

## 4. Pick the reference

- PostgreSQL work, including types, indexes, plans, safe migrations, locking and multi-tenancy: read [references/postgresql.md](references/postgresql.md).
- Atomic designs, ACID explained, isolation anomalies, and what changes with replicas, shards or several services: read [references/transactions-and-distribution.md](references/transactions-and-distribution.md).
- A new schema, denormalising, or leaving room for later extension: read [references/modelling-for-change.md](references/modelling-for-change.md).
- MongoDB work, including embedding, indexes, aggregation, consistency and sharding: read [references/mongodb.md](references/mongodb.md).

## 5. Changing a live schema

Old and new code run together during a deployment, so use expand and contract:

1. **Expand:** add the new structure, nullable or with a constant default.
2. **Write both**, then backfill in small batches, committing each one.
3. **Switch reads** to the new structure and verify it.
4. **Contract:** drop the old structure in a later release.

Renaming a column in one step breaks every running instance. Never edit a migration that has already been applied anywhere shared; add another one.

Dropping or rewriting data is irreversible. Show the statement and its effect, and get explicit approval before running it against anything other than a disposable database.

## 6. Caching

First ask whether an index solves the problem. If you do cache:

- Use cache-aside with a TTL on every key, plus jitter so that keys don't expire together.
- Decide how stale data may be, and write it down.
- Invalidate after commit, not before.
- Protect hot keys against stampedes with a single loader or early refresh.
- The system must still work, more slowly, with the cache empty.

## Before finishing

- [ ] Types, nullability and constraints express the real rules.
- [ ] Each new query has a supporting index, or a reason it needs none, with a plan to show it.
- [ ] The migration is safe under load and works with the previous release.
- [ ] Each denormalised copy has a source of truth, an update path and a way to rebuild it.
- [ ] Concurrent writers were considered: what happens if two run at once?
- [ ] Values are parameterised.
