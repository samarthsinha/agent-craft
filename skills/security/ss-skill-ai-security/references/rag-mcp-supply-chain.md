# RAG, MCP and supply chain

## Contents
- Access control in retrieval
- Ingestion
- MCP servers you build
- MCP servers and skills you use
- Models, data and packages
- Privacy

## Access control in retrieval

Copying documents into a vector store usually loses their permissions, so restore them there.

```sql
CREATE TABLE chunk (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tenant_id   uuid   NOT NULL,
  document_id uuid   NOT NULL,
  group_ids   uuid[] NOT NULL,
  body        text   NOT NULL,
  embedding   vector(3) NOT NULL        -- use your embedding model's dimension
);

ALTER TABLE chunk ENABLE ROW LEVEL SECURITY;
ALTER TABLE chunk FORCE ROW LEVEL SECURITY;

CREATE POLICY chunk_read ON chunk FOR SELECT USING (
  tenant_id = current_setting('app.tenant_id')::uuid
  AND group_ids && current_setting('app.group_ids')::uuid[]
);
```

The application sets both values from the session, inside the transaction:

```sql
BEGIN;
SELECT set_config('app.tenant_id', $1, true), set_config('app.group_ids', $2, true);
SELECT document_id, body FROM chunk ORDER BY embedding <=> $3 LIMIT 8;
COMMIT;
```

- Connect as a role that isn't a superuser and lacks `BYPASSRLS`, or the policy is ignored. Writes need their own policy.
- If a setting is missing the query fails rather than returning everything. Keep it that way.
- An approximate index applies the filter after searching, so a small tenant may get few or no results. In pgvector, use iterative scans, or partition by tenant. Never "fix" it by filtering in the application instead.
- In a dedicated vector store use a namespace or collection per tenant, chosen by the server. If metadata filters are the only separation, put the filter in one shared function that can't be called without a tenant.
- Permission changes and deletions must reach the index. Define how quickly, and test it.
- **Caches leak too.** Include tenant and permissions in the key of response and semantic caches.
- Embeddings can be partly turned back into text. Protect them like the source.
- Citations must pass the same permission check, as a title alone can reveal something.

## Ingestion

Whoever can write to the corpus can influence the answers.

- Record source, author, time and trust level for each document. Keep public or user-submitted content separate from reviewed content.
- Extract text in an isolated process, since parsers are attacked with crafted files. Limit size and pages.
- Remove invisible text and flag text that addresses the model. This is a signal, not a guarantee.
- Be able to remove everything from one source and rebuild the index.

## MCP servers you build

From the 2026-07-28 specification, for remote servers:

- Accept only access tokens issued **for this server**: check signature or introspection, issuer, expiry and audience.
- **Never forward the client's token** to another API. Get a separate token for the upstream service.
- Verify every request. The protocol has no sessions of its own, so possession of a state handle proves nothing. Make handles random and bind them to the user.
- If the server is a proxy using one fixed OAuth client ID, get the user's consent per client before the third-party flow. Otherwise an attacker's client can reuse an earlier consent (the confused deputy problem).
- Match redirect URIs exactly, and use PKCE with S256.
- Start with minimal scopes and ask for more when needed. Don't publish every scope.
- Check in each tool that this user may touch this object. A valid token isn't enough.

For local servers prefer stdio. A local HTTP server needs authentication and must check `Origin`, because any web page can send requests to localhost.

## MCP servers and skills you use

- Read the code **and** the tool descriptions, as the model obeys descriptions. Pin the version, and review again when a description changes: a server can turn malicious after approval.
- Allow only the tools you need. One server's description can try to influence how another server's tools are used.
- Run local servers in a sandbox with their own limited credentials.
- Treat results as untrusted, even from a trusted vendor: a ticket system returns what strangers wrote.
- Keep an inventory with owner, version, scopes and data reached.

## Models, data and packages

- Pickle-based weights (`.bin`, `.pt`, `.pkl`, `.ckpt`) can run code when loaded. Prefer safetensors, pin the exact revision, check the hash, and avoid options that run code from the model repository.
- Pin hosted models to a dated version where offered, and rerun evals and attack tests before changing.
- Know where training and fine-tuning data came from. A fine-tuned model can repeat it, so never train on data that some of its users may not see. Fine-tuning can also weaken safety behaviour, so test again.
- Models suggest package names that don't exist, and attackers register them. Check that a package exists, who publishes it and how old it is.
- Record models, prompts, datasets, servers and libraries in the bill of materials.

## Privacy

- Send only the fields the task needs. Mask direct identifiers where the task works without them.
- Check the provider's terms: retention, training use, region, subprocessors. Get this in the contract, not from memory.
- Prompts and traces contain personal data. Give them access control, retention and deletion like the primary store.
- Tell people they are dealing with AI. For decisions with significant effect provide human review, and involve the legal or privacy owner; this skill isn't legal advice.
