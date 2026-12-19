# TWAP Orders

Source: [VALR API docs](https://docs.valr.com/), **Exchange Buy/Sell → TWAP**.
TWAP splits an exchange order into smaller orders at regular intervals.
It supports eligible spot and Perpetual Futures pairs. Use [Trading](trading.md)
for ordinary exchange orders and [Simple Perps](perps.md) for direct Simple
Perps.

| Task | Authenticated request |
|---|---|
| Place a TWAP order | `POST /v1/twap` |
| List active or pending orders | `GET /v1/twap/active` |
| List completed or cancelled orders | `GET /v1/twap/historic` |
| Inspect individual sub-orders | `GET /v1/twap/suborder/{currencyPair}/{orderId}/history` |
| Cancel remaining sub-orders | `DELETE /v1/twap/{currencyPair}/{orderId}` |

## Placement

Use a **Trade** key and confirm the scope and pair before submitting. Check
the pair's live size and precision limits. For a futures pair, target the
futures-enabled subaccount as described in [Perpetual Futures](futures.md).

```bash
python3 {baseDir}/scripts/valr_request.py POST /v1/twap \
  --body '{"side":"BUY","quantity":"0.0002","price":"0","pair":"BTCUSDT","orderType":"MARKET","duration":300,"cadence":30,"randomQuantity":false}'
```

- `quantity` is total base-asset size. `price` is in quote currency; use `"0"`
  for a market order. Supported types include `MARKET`, `LIMIT`, and the
  futures types `MARKET_REDUCE_ONLY` and `LIMIT_REDUCE_ONLY`.
- `duration` is 60–259,200 seconds and must be a multiple of `cadence`, which
  must be 10, 20, 30, or 60 seconds. Set `randomQuantity` explicitly (`false`
  for even sub-order sizes).
- Optional `triggerPrice` starts the schedule when the mark price reaches it.
  `allowMargin` defaults to `false` and requires a margin-enabled subaccount
  when used for margin borrowing.

## Monitoring and cancellation

- Active and historical lists accept `symbol` and `status` (for example
  `ACTIVE` or `COMPLETED` on the respective list). The historical list also
  accepts `skip`, `limit`, and epoch-millisecond `startTime` and `endTime`.
- Sub-order history accepts `skip`, `limit`, and ISO 8601 UTC `startTime` and
  `endTime`. Use the **parent** TWAP `orderId` in the path.
- A placement `202` acknowledges the request. Check the lists for parent
  status and `quantityFilled`; use sub-order history for individual execution
  results. Cancel at the parent path to stop remaining sub-orders. Filled
  quantity is unaffected by cancellation.
