# PostgreSQL

19 is the latest major release in December 2026. `uuidv7()` needs 18 or later; `REPACK (CONCURRENTLY)` needs 19.

## Contents
- Types
- Indexes
- Reading a plan
- Pagination and upserts
- Migrations on live tables
- Isolation and locking
- Queues in a table
- Multi-tenancy
- Partitioning
- Operations

## Types

| Data | Use | Avoid |
|---|---|---|
| Time | `timestamptz` | `timestamp`, which silently drops the zone |
| Money | `numeric(19,4)` or `bigint` minor units | `float`, `money` |
| Text | `text`, with a `check` on length if needed | `varchar(255)` by habit |
| Internal key | `bigint generated always as identity` | `serial` |
| Public or distributed key | `uuid`, preferably version 7 | Random v4 as a clustered-like key on huge tables: poor locality |
| Status | `text` with `check`, or a lookup table | Native `enum` when values are removed or reordered |
| Variable attributes | `jsonb` | `jsonb` for fields you filter, join or constrain |

**Foreign keys are not indexed automatically.** Without an index on the referencing column, deleting a parent scans the child table.

```sql
create table orders (
    id          uuid primary key default uuidv7(),
    tenant_id   uuid not null references tenants (id),
    customer_id uuid not null references customers (id),
    status      text not null check (status in ('PENDING', 'PAID', 'SHIPPED', 'CANCELLED')),
    total       numeric(19, 4) not null check (total >= 0),
    created_at  timestamptz not null default now()
);

create index orders_customer_created_idx on orders (customer_id, created_at desc, id desc);
create index orders_pending_idx on orders (created_at) where status = 'PENDING';
```

## Indexes

- **B-tree** for equality, range and sort. **GIN** for `jsonb`, arrays and full text. **BRIN** for huge append-only tables ordered by time. **GiST** for ranges, geometry and exclusion constraints.
- A **partial index** suits a small hot subset. The query must contain the same condition.
- A **covering index** (`include (...)`) allows an index-only scan, if vacuum keeps the visibility map current.
- `where lower(email) = $1` needs an index on `lower(email)`. A function or cast on a column otherwise defeats the index.
- `like '%term%'` needs `pg_trgm`.
- Find unused indexes in `pg_stat_user_indexes`. Check replicas too before dropping one, since each keeps its own statistics.

## Reading a plan

Run `explain (analyze, buffers, settings) <query>`. `analyze` **executes** the statement, so wrap writes in `begin; ... rollback;`.

1. Compare estimated with actual rows. A gap of ten times or more explains most bad plans: run `analyze`, raise the statistics target, or create extended statistics for correlated columns.
2. Multiply a node's time by its `loops`.
3. A large `Rows Removed by Filter` suggests a missing or wrong index.
4. `Sort Method: external merge` means the sort spilled to disk; index the order or raise `work_mem` for that query only.
5. A sequential scan is correct when most of the table is needed.

Find candidates with `pg_stat_statements`, ordered by total time. A 5 ms query run a million times matters more than one slow report.

## Pagination and upserts

```sql
-- Keyset: the order must be unique, so include the key
select id, created_at, total
from orders
where customer_id = $1
  and (created_at, id) < ($2, $3)
order by created_at desc, id desc
limit 50;

-- Idempotent insert
insert into payments (idempotency_key, order_id, amount)
values ($1, $2, $3)
on conflict (idempotency_key) do nothing
returning id;
```

`do nothing` returns no row on a conflict, so the caller must then read the existing one.

## Migrations on live tables

Begin with `set lock_timeout = '3s'` and retry. An `alter table` waiting for its lock blocks every later query on that table, including reads.

| Change | Safe way |
|---|---|
| Add column | Nullable, or with a non-volatile default; this doesn't rewrite the table |
| Add index | `create index concurrently`, outside a transaction. If it fails, drop the invalid index |
| Add foreign key or check | Add as `not valid`, then `validate constraint` separately |
| Set not null | Add a validated `check (col is not null)` first, then `set not null`, then drop the check |
| Change type | New column, dual write, backfill, switch. Most type changes rewrite the table |
| Backfill | Batches of 1,000 to 10,000 by key range, commit each, watch replica lag |
| Drop column | Stop using it in one release, drop it in the next |

Migration tools wrap scripts in a transaction by default. Turn that off for the file containing `concurrently`.

## Isolation and locking

- The default is Read Committed: each statement sees a new snapshot, so read-modify-write can lose updates.
- Prefer one atomic statement: `update accounts set balance = balance - $1 where id = $2 and balance >= $1`, then check the row count.
- Use `select ... for update` when logic needs the row. Lock rows in a consistent order to avoid deadlocks.
- `for no key update` is enough unless you change the key, and doesn't block foreign key checks.
- Use `serializable` for invariants that span rows, and retry on SQLSTATE `40001`. Retry `40P01` for deadlocks as well.
- Prevent overlapping bookings with an exclusion constraint, not a query.

## Queues in a table

```sql
with next_jobs as (
    select id from jobs
    where status = 'READY' and run_at <= now()
    order by run_at
    limit 20
    for update skip locked
)
update jobs j
set status = 'RUNNING', locked_at = now(), attempts = attempts + 1
from next_jobs n
where j.id = n.id
returning j.*;
```

Commit, do the work, then mark it done. Requeue rows whose `locked_at` is too old, so workers must be idempotent. This is sound for moderate rates; high rates create bloat.

## Multi-tenancy

A shared schema with `tenant_id` is the default. Begin composite indexes with `tenant_id`. Row-level security adds a second defence:

```sql
alter table orders enable row level security;
alter table orders force row level security;
create policy tenant_isolation on orders
    using (tenant_id = current_setting('app.tenant_id')::uuid);
```

Set it with `select set_config('app.tenant_id', $1, true)` inside each transaction. The `true` makes it local, which is essential with a connection pooler. Superusers and roles with `BYPASSRLS` ignore policies, so test as the application role.

## Partitioning

Consider it when a table outgrows maintenance, commonly beyond 100 GB, or to drop old data quickly by partition. Queries must filter on the partition key to benefit. Unique constraints must include that key.

## Operations

- Set `statement_timeout`, `idle_in_transaction_session_timeout` and `lock_timeout` for the application role. One idle transaction stops vacuum across the database.
- Use PgBouncer in transaction mode for many clients. Session features such as session-level `set`, `listen` and advisory locks don't work there.
- Tune autovacuum per table on heavily updated tables; don't turn it off.
- `vacuum full` locks the table. Use `pg_repack`, or `repack (concurrently)` on 19.
- Authenticate with SCRAM. MD5 passwords are deprecated.
