# WebSocket API

Source: [VALR API docs](https://docs.valr.com/), **WebSocket API**. Use
`valr_ws.py` for bounded sessions. It requires the optional Python
`websocket-client` package, uses the same credential variables as the REST
helper, and prints one JSON message per line. Longer-lived integrations can
use the same protocol with a persistent client.

## Stream market data

`wss://api.valr.com/ws/trade` requires a `SUBSCRIBE` message naming events and
pairs. Use `--public` to connect without sending credentials. VALR closes
unauthenticated connections after 15 minutes.

```bash
python3 {baseDir}/scripts/valr_ws.py trade --public --seconds 10 \
  --message '{"type":"SUBSCRIBE","subscriptions":[{"event":"MARKET_SUMMARY_UPDATE","pairs":["BTCUSDT"]}]}'
```

Other subscriptions include `NEW_TRADE`, `NEW_TRADE_BUCKET`,
`MARK_PRICE_UPDATE`, `AGGREGATED_ORDERBOOK_UPDATE`, `FULL_ORDERBOOK_UPDATE`,
`OB_L1_DIFF`, `OB_L1_D1_SNAPSHOT` (also depths 5, 10, 20, 40, 80),
`PNL_RUN_COMPLETED`, `FUNDING_RUN_COMPLETED`, and
`ALLOWED_ORDER_TYPES_UPDATED`. To unsubscribe from a trade event, send its
subscription with an empty `pairs` array.

An `OB_L1_DIFF` subscription begins with an `OB_L1_SNAPSHOT`; each subsequent
diff advances the sequence by exactly one. Resubscribe after a gap. For a
full order book, the sequence advances by the number of individual updates in
the message, including removals. See the API docs for the checksum and
order-book field formats before building a local book.

## Stream account updates

`wss://api.valr.com/ws/account` requires credentials. It sends existing
balances, open orders and positions, followed by account events. Use the key
issued for the intended account. `MARGIN_INFO` requires an explicit
subscription:

```bash
python3 {baseDir}/scripts/valr_ws.py account --seconds 10 \
  --message '{"type":"SUBSCRIBE","subscriptions":[{"event":"MARGIN_INFO"}]}'
```

For both channels, sign the handshake as `GET` with the exact `/ws/trade` or
`/ws/account` path and an empty body. Send an application-level
`{"type":"PING"}` every 30 seconds; the helper does this automatically. On a
reconnect, sign again, renew subscriptions, and rebuild local state.

## Send an account order request

On `/ws/account`, use the request type below with `clientMsgId` and `payload`.
Use a Trade key, and follow the REST request body formats and precision rules
in [Trading](trading.md).

| WebSocket request type | Payload |
|---|---|
| `PLACE_LIMIT_ORDER` | Limit placement fields |
| `PLACE_MARKET_ORDER` | Market placement fields |
| `MODIFY_ORDER` | Modify order fields |
| `BATCH_ORDERS` | `requests` array; documented types include `PLACE_LIMIT`, `PLACE_MARKET`, `MODIFY_ORDER`, `CANCEL_ORDER` |
| `CANCEL_LIMIT_ORDER` | `pair` and either `orderId` or `customerOrderId` |

For example, the JSON for a requested cancellation is
`{"type":"CANCEL_LIMIT_ORDER","clientMsgId":"cancel-001","payload":{"pair":"BTCUSDT","customerOrderId":"my-order-001"}}`.
Pass it as `--message` on the account channel. Match responses by
`clientMsgId` and verify the final order status or fills. If the connection
drops without a response, check order status before resending. WebSocket rate
limits are per IP and the API can emit `RATE_LIMIT_EXCEEDED`.

`CANCEL_ON_DISCONNECT` is experimental and can cancel **all** open orders for
the account on disconnect. Reserve it for a persistent client with an
explicitly requested disconnect policy; this helper closes after `--seconds`.
