# Modelling for change

## Start normalised

Store each fact once, usually third normal form, and derive the rest. Joins on indexed keys are cheap. A duplicate that disagrees with its source is not.

List the main queries with their frequency and target latency alongside the schema. This shows early which ones may need denormalised data, and lets you leave room for it.

## When to denormalise

All of these should hold:

1. A measured, frequent query misses its target.
2. Indexes, a better query and a covering index were tried.
3. The data is read far more than it changes.
4. The acceptable staleness is known.

**Copying for history is not denormalisation.** The price on an order line is the price at that time, a separate fact. Always store it.

## Ways to do it, cheapest first

| Technique | Freshness | Fits |
|---|---|---|
| Generated column | Always exact | A value from the same row |
| Copied column, updated in the same transaction | Exact, if every writer does it | One field that saves a hot join |
| Counter or summary row | Exact in the same transaction, but one hot row serialises writers | Totals per parent at moderate write rates |
| Materialised view | As of the last refresh | Reports |
| Read model fed by events or change capture | Seconds behind | Search, other services, very different shapes |

Record for each copy, next to the schema: the source of truth, what updates it, how stale it may be, how to rebuild it from scratch, and a query that finds differences. Schedule that query. Without a rebuild path, the first bug makes the copy permanently wrong.

```sql
-- Exact and maintained by the database
alter table order_lines
    add column line_total numeric(19, 4) generated always as (quantity * unit_price) stored;

-- Difference check for a copied total
select o.id, o.total, coalesce(sum(l.line_total), 0) as expected
from orders o
left join order_lines l on l.order_id = o.id
group by o.id, o.total
having o.total <> coalesce(sum(l.line_total), 0);
```

Adding a stored generated column rewrites the table, so on a large live table add an ordinary column and backfill it.

## Leaving room to extend

| Likely change | Do now | Avoid |
|---|---|---|
| Identifiers from outside change or are reused | A key of your own, with the external one as a unique column | An email address or tax number as primary key |
| One becomes many (address, phone, owner) | A child table if it is plausible within a year | `phone1`, `phone2`, comma-separated lists |
| New statuses or types | `text` with a `check`, or a lookup table if they carry attributes | Meaning hidden in integers |
| Attributes that differ by type | Columns for shared ones and `jsonb` for the rest; promote a key to a column once you filter on it | Entity-attribute-value tables |
| A reference to one of several tables | One nullable foreign key per target, with a check that exactly one is set | A `type` and `id` pair that no foreign key can protect |
| "What was it last March?" | `valid_from` and `valid_to`, or a history table | Overwriting |
| More tenants, or partitioning later | `tenant_id` and the time column on the large tables from the start | Unique keys that can't include the partition key |

Stop there. Tables and columns for features that nobody has asked for cost as much as wrong ones. Because additive changes are cheap, the aim is to avoid decisions that block them. Use expand and contract for the rest.
