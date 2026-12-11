# Risk checklist

Read only the sections your diff touches. Each item is a question. If the answer is "no" or "not sure", that's a finding.

## Transactions and concurrency
- Do all writes that must succeed together share one transaction, including the outbox/event row?
- Can two concurrent requests both pass a "check then insert"? Use a unique index, row lock or optimistic concurrency token.
- Is the operation idempotent under retries (same request id → same result, different payload → conflict)?
- Are external calls kept out of open DB transactions?

## Messaging (Kafka, RabbitMQ, outbox)
- Does a poison message get logged and skipped or dead-lettered, instead of blocking the partition forever?
- Is the offset committed only after processing succeeds, and is the handler safe to re-run?
- Do producer and consumer agree on the schema, the key (ordering) and the topic name?
- Are message bodies kept out of logs when they contain personal data?

## Error handling and fail-open
- Does any `catch` return success, an empty list or `true` when it should fail?
- Is an empty result from a dependency treated as "nothing found" when it really means "call failed"?
- Do HTTP status codes match the error (400 validation, 404 not found, 409 conflict, 5xx ours)?
- Do retries have limits and backoff, and do timeouts exist on every outbound call?

## Null and validation
- Are request DTOs validated at the boundary: required fields, ranges, lengths, enums?
- What happens with null, empty or whitespace strings, an empty collection, zero, or negative numbers?
- Are optional fields from external APIs handled when they're missing?

## Contracts and mapping
- Is every new field mapped in both directions: entity ↔ DTO ↔ event ↔ search index?
- Is the change backward compatible for existing consumers (renamed or removed fields, changed types)?
- Are API docs, contract tests and client SDKs updated?

## Security and PII
- Does every new endpoint have the right authorization, enforced on the server and not just hidden in the UI?
- Is ownership checked, so user A can't read or modify user B's resource by changing an id?
- Are phone numbers, emails, tokens and IDs absent from logs and error messages?
- Are secrets read from configuration, never hard-coded?

## Database and search
- Do new query filters have an index? Any N+1 queries in loops?
- Does the migration include rollback, and is it safe on a large table (locks, defaults)?
- Are pagination and sorting deterministic?
- Is the search index updated, or reindexed, when the source of truth changes?

## Cache
- Does the key include every dimension that changes the value (tenant, store, language, version)?
- Is the cache invalidated on every write path, not just the main one?
- Is there a TTL, and is a cache outage non-fatal?

## Money and quantities
- Is `decimal`/fixed-point used, never floating point?
- Is rounding explicit (mode and scale) and applied at the same step everywhere?
- Do totals still reconcile after partial refunds, discounts and returns?

## Time, config and logging
- Are timestamps stored in UTC and converted only for display? Are date-only comparisons timezone-safe?
- Does each new config key have a safe default and exist in every environment's config?
- Are feature flags documented, with their default state?
- Are logs structured, at the right level, and free of noise inside hot loops?
