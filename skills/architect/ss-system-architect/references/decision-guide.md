# Architecture decision guide

## Contents
- Integration style
- API style
- API contract rules
- Consistency
- Scaling order
- Resilience
- Multi-tenancy
- Deployment platform
- Frontend architecture
- Legacy migration
- Warning signs

## Integration style

| Need | Choose | Cost |
|---|---|---|
| Answer needed now | Synchronous API | Coupled availability |
| Notify others of a fact | Events | Eventual consistency, harder tracing |
| Hand over work | Queue | Duplicate handling |
| Multi-step process across services | Orchestrated saga or workflow engine | Compensation logic |
| Bulk analytical data | CDC or batch export | Schema coupling to manage |

## API style

| Style | Fits | Doesn't fit |
|---|---|---|
| REST with OpenAPI | Public and partner APIs, CRUD, HTTP caching | Very chatty clients |
| gRPC | Internal low-latency calls, streaming, strict contracts | Direct browser use |
| GraphQL | Many clients needing different shapes of connected data | Simple APIs; needs depth and cost limits |
| Webhooks | Notifying external parties | Guaranteed delivery without retries and signatures |
| SSE, WebSocket | Server push; two-way real time | Ordinary request/response |

## API contract rules

- Design from the consumer's task. Review the contract before implementing.
- Accept an `Idempotency-Key` on creating or paying operations.
- Use cursor pagination with a maximum size.
- Return consistent errors (RFC 9457) with stable codes.
- Evolve by adding. Version only for breaking changes, with a published retirement date.
- Rate limit per client, return 429 with `Retry-After`.

## Consistency

Decide per piece of data, not for the whole system.

- **Strong, one database transaction:** money, stock, uniqueness, permissions.
- **Read-your-writes:** the user's own recent changes. Read from the primary or carry a version.
- **Eventual:** search, feeds, reports, counts. State the acceptable delay and monitor it.

Avoid distributed transactions. If two things must change atomically, that is evidence they belong in the same service.

## Scaling order

Go to the next step only when measurements require it:

1. Fix queries, indexes, N+1 and payload size.
2. Scale up. One large machine goes further than most expect.
3. Cache, with defined staleness.
4. Run several stateless instances.
5. Move slow work to queues.
6. Read replicas, accepting lag.
7. Partition or archive data.
8. Split a hot component into its own service.
9. Shard. Hard to reverse, so last.

## Resilience

- Give each call a timeout, and make outer timeouts longer than inner ones.
- Retry at **one** layer only. Three layers with three attempts each produce 27 calls.
- Use circuit breakers for dependencies that fail slowly, and bulkheads so one can't exhaust every thread or connection.
- Shed load early with 429 or 503. Unbounded queues turn overload into collapse.
- Define a degraded mode for each non-essential dependency.
- Several availability zones is the usual baseline. Several regions is a large cost step and needs an RTO that justifies it.

## Multi-tenancy

| Model | Isolation | Cost and effort | Fits |
|---|---|---|---|
| Shared tables with tenant ID | Lowest; add row-level security | Lowest | Many small tenants |
| Schema per tenant | Medium | Migrations multiply | Tens to low hundreds |
| Database per tenant | Highest | Highest | Regulated or very large tenants |

A mixed model, shared by default and dedicated for a few, is common. Plan per-tenant limits early.

## Deployment platform

| Option | Fits |
|---|---|
| Platform as a service, managed containers | Default for most teams |
| Serverless functions | Irregular load and event glue; check cold starts, database connections, cost at steady load |
| Kubernetes | Many services **and** a team able to operate it |
| Virtual machines | Legacy or licensed software |

Whichever you choose: infrastructure as code, immutable artefacts promoted between environments, gradual rollout, automated rollback on SLO breach.

## Frontend architecture

- Server rendering or static generation for content, search visibility and fast first load. A single-page app suits tools behind a login.
- A backend-for-frontend helps when clients need different aggregation or when tokens should stay off the browser.
- Micro-frontends only for several teams that must release independently. Otherwise use modules in one application.

## Legacy migration

Prefer the **strangler** approach: put a facade in front, move one capability at a time, and retire the old part each time.

1. Record current behaviour with characterisation tests.
2. Choose a first slice that is valuable, with few dependencies.
3. Put an anti-corruption layer between old and new models.
4. Run in parallel and compare results before switching.
5. Migrate data with CDC or dual writes from one owner, with reconciliation.
6. Remove the old path. A migration that never does this leaves two systems.

## Warning signs

- Services that must be deployed together: a distributed monolith.
- One user action needing many synchronous calls between services.
- Two services writing the same table.
- "We might need it later" as the main justification.
- Technology chosen before requirements are stated.
- More services than engineers.
- No answer to "what happens when this is down?"
