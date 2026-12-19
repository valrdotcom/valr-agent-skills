# Webhooks (Beta)

Source: [VALR API docs](https://docs.valr.com/), **Webhooks (Beta)**. Use the
authenticated REST helper to manage webhook subscriptions and inspect deliveries.
Your own HTTPS application receives the events.

| Task | Request |
|---|---|
| Discover available event types | `GET /v1/webhooks/event-types` |
| Register a destination | `POST /v1/webhooks` |
| List visible subscriptions | `GET /v1/webhooks` |
| Inspect a subscription | `GET /v1/webhooks/{webhookId}` |
| Update, pause, or resume | `PUT /v1/webhooks/{webhookId}` |
| Delete and stop pending retries | `DELETE /v1/webhooks/{webhookId}` |
| List delivery attempts | `GET /v1/webhooks/{webhookId}/deliveries?skip=0&limit=100` |
| Inspect an event and all its attempts | `GET /v1/webhooks/{webhookId}/events/{eventId}` |

## Subscription

- Create with `url` (the user's public HTTPS receiver), `eventTypes` (1–20
  names from the discovery endpoint), and optional `description`. A primary
  account key subscribes across the primary and all subaccounts; a subaccount
  key subscribes to its own account only. Confirm the destination, scope, and
  events before enabling delivery.
- The create response is the only place VALR returns `signingSecret`. Have the
  user or their application capture it directly to their secret store. Don't
  run creation where raw responses are logged or shown in the conversation.
  List and detail endpoints show a fingerprint, not the secret.
- Update includes only the fields to change: `url`, `eventTypes` (replaces the
  list), `description`, or `active`. Paused subscriptions stop pending
  retries; events missed while paused are not replayed. Changing the URL
  doesn't rotate the secret.

## Receiving and troubleshooting

Read `Valr-Webhook-Timestamp` (epoch milliseconds) and `Valr-Webhook-Signature`
(`v1=` followed by hex). Verify the HMAC-SHA256 of the timestamp's original
bytes, a literal `.`, and the exact raw request body, using the UTF-8
`signingSecret` as the key. Compare in constant time and reject malformed
signatures and timestamps more than five minutes from the receiver's clock.

Verify and queue the event durably, then return a small `2xx` response within
three seconds. Process events idempotently by envelope `id`. Retries and
overlapping subscriptions can deliver the same ID, and delivery order is not
guaranteed. Ignore unfamiliar fields; use the relevant REST lookup when
current account state matters.

The deliveries list has one record per attempt and paginates by `skip` and
`limit`. Compare `eventId`, `attemptNumber`, `responseStatus`, `errorCategory`,
`nextRetryAt`, and `terminalState`. An event lookup includes the exact posted
body as a string and its attempt history.
