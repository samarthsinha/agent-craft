# MongoDB

Check the server version (`db.version()`) and compatibility version before using recent features. 9.0 is the latest major release in December 2026, and many deployments still run 8.0. Stay on the latest patch, since security fixes are frequent.

## Contents
- Modelling
- Indexes
- Queries and aggregation
- Consistency and transactions
- Sharding
- Operations

## Modelling

Data read together should be stored together. List the queries before the collections.

| Relationship | Approach |
|---|---|
| One to few, owned by the parent | Embed |
| One to many, read separately | Reference from the child, and index the reference |
| One to unbounded, such as events | Always reference; never a growing array |
| Many to many | Array of references on the side with fewer |
| Need a few fields of another document | Copy those fields, and decide how they are refreshed |

- Documents are limited to 16 MB. Performance suffers much sooner, because the whole document is loaded and rewritten.
- Copy values that must record history, such as the price at time of order.
- Store money as `Decimal128` and times as `Date`, not strings.
- Enforce structure with `$jsonSchema` validation, and add a `schemaVersion` field so documents can be migrated on read.

```javascript
db.createCollection("orders", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["customerId", "status", "total", "createdAt", "schemaVersion"],
    properties: {
      customerId: { bsonType: "objectId" },
      status: { enum: ["PENDING", "PAID", "SHIPPED", "CANCELLED"] },
      total: { bsonType: "decimal" },
      createdAt: { bsonType: "date" },
      schemaVersion: { bsonType: "int" }
    }
  }}
})
```

## Indexes

- Order fields by **Equality, Sort, Range**.
- An index on `{a, b, c}` also serves `{a}` and `{a, b}`, so drop those duplicates.
- Use partial indexes for hot subsets and TTL indexes for expiry. TTL deletion runs in the background, so filter on expiry in queries as well.
- Only one array field can be part of a compound index.
- Check with `.explain("executionStats")`. `COLLSCAN`, an in-memory `SORT`, or `totalDocsExamined` far above `nReturned` all point to a missing index.
- Hide an index with `hideIndex` before dropping it, so you can restore it instantly.

## Queries and aggregation

- Place `$match` first and `$project` only what is needed, so indexes apply.
- `$lookup` runs per input document. Index the foreign field; if you need it on every request, reconsider the model.
- Keep updates atomic: `updateOne({ _id, stock: { $gte: n } }, { $inc: { stock: -n } })`, then check `modifiedCount`. Reading, changing and saving a document loses concurrent updates.
- Upserts are race-free only with a unique index on the filter fields; retry on duplicate key error.
- Paginate with a range on an indexed unique sort, not `skip`.
- Never pass unvalidated request objects as filters. `{"password": {"$ne": null}}` is injection. Require strings to be strings.

## Consistency and transactions

- One document write is atomic. Good modelling removes most need for transactions.
- Use a multi-document transaction for real cross-document invariants. Keep it short, and use the driver's `withTransaction`, which retries transient errors. It may run your callback more than once.
- Keep write concern `majority` for data that matters. `w: 1` can be rolled back on failover.
- Secondary reads may be stale. Use causally consistent sessions for read-your-writes.
- Use **change streams** for integration. Persist the resume token only after processing, and make consumers idempotent.

## Sharding

Delay it until one replica set is not enough. The shard key decides everything: it needs high cardinality, even distribution, and presence in most queries. A key that only increases sends all inserts to one shard. Queries without the shard key visit every shard.

## Operations

- Create **one client per process**. A client per request exhausts connections.
- Run a replica set of three data-bearing members.
- Keep the working set, both indexes and hot documents, in memory.
- Set `maxTimeMS` on user-facing queries.
- Require authentication and TLS, and never expose the port publicly.
