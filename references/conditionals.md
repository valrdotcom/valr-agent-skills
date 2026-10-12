# Conditional Orders

> **Always call the API.** Do not answer from the examples in this file —
> call the endpoint via `{baseDir}/scripts/valr_request.py` every time.

## Permissions

- **Trade** — required for all endpoints in this file

## Contents

| What you need | Section | Key endpoint |
|---|---|---|
| Place a standalone TP, SL, or OCO conditional | Place | `POST /v1/orders/conditionals` |
| Attach TP/SL to a new limit or market order (OT_OCO) | Attach to Order | `conditionalOrderData` on `POST /v2/orders/limit` or `/market` |
| List all active conditional orders | List Active | `GET /v1/orders/conditionals` |
| Check a single conditional order | Check Status | `GET /v1/orders/conditionals/conditional/{pair}/orderid/{id}` |
| Modify trigger prices or quantity | Modify | `PUT /v1/orders/conditionals/modify` |
| Cancel one, all for a pair, or all | Cancel | See Cancel section |
| Browse past conditional orders | History | `GET /v1/orders/conditionals/{pair}/history` |

> Read the full section for any operation before calling the endpoint.

---

## Disambiguation: Conditional Orders vs Stop-Limit Orders

There are two distinct systems on VALR for price-triggered orders:

**Stop-limit orders** (`POST /v2/orders/stop/limit`, documented in `{baseDir}/references/trading.md`):
- Standalone orders that appear in the regular order book
- Listed in `GET /v1/orders/open`
- Cancelled with `DELETE /v2/orders/order`
- Support `STOP_LOSS_LIMIT` and `TAKE_PROFIT_LIMIT` types

**Conditional orders** (this file):
- A separate order system with their own endpoints
- Listed in `GET /v1/orders/conditionals` (not in `GET /v1/orders/open`)
- Cancelled with conditional-specific DELETE endpoints
- Support OCO pairing (TP and SL together; when one triggers, the other cancels)
- Can be attached to a regular limit or market order at placement time (OT_OCO)
- Work on both spot and futures pairs

Use conditional orders when you need OCO pairing, position-level TP/SL management on futures, or TP/SL that activates only after a parent order fills.

---

## Concepts

### Conditional types (`conditionalType`)

| Value | Meaning |
|---|---|
| `TAKE_PROFIT` | Standalone take-profit — triggers when price rises to the TP level |
| `STOP_LOSS` | Standalone stop-loss — triggers when price falls to the SL level |
| `OCO` | One-cancels-other — TP and SL paired; when one triggers, the other is cancelled |
| `OT_OCO` | One-trigger OCO — attached to a parent order via `conditionalOrderData`; activates when the parent order fills; has a `linkedOrderId` pointing to the parent |

### Trigger type (`triggerType`)

- `LAST_TRADED` — triggers based on the last traded price
- `MARK_PRICE` — triggers based on the mark price (futures only; more resistant to manipulation)

### Quantity (`quantity`)

On futures, `quantity` controls how much of the position to close:

| Value | Meaning |
|---|---|
| `"0"` | Close the entire open position |
| `"-1"` | Close only the quantity that was added by the triggering order |
| `"> 0"` | Specific base amount (reduce-only) |

On spot, `quantity` is the base amount to trade.

### Order price

- `"-1"` — execute as a **market order** when triggered (no limit price)
- Any positive value — place as a **limit order** at that price when triggered

### Field name mapping

The request and response use different field names for the same values:

| Request field | Response field |
|---|---|
| `takeProfitOrderPrice` | `takeProfitPlacePrice` |
| `stopLossOrderPrice` | `stopLossPlacePrice` |

### Spot vs futures behaviour

| | Spot | Futures |
|---|---|---|
| `triggerOrderType` in response | `"limit"` | `"limit-reduce-only"` |
| `side` | Must be specified explicitly | Auto-inferred from position direction (buy for short, sell for long) |
| `quantity: "0"` | N/A | Closes entire position |

---

## Place a Conditional Order

`POST /v1/orders/conditionals` — returns `202 Accepted` with `{ "id": "<orderId>" }`.

The `202` response means the request was accepted, not necessarily that the order is active. Use the status endpoint to confirm it is `"Placed"`.

### Request body

| Field | Required | Description |
|---|---|---|
| `pair` | Yes | Currency pair symbol, e.g. `"BTCUSDT"` or `"BTCUSDTPERP"` |
| `quantity` | Yes | Base amount. On futures: `"0"` (close all), `"-1"` (close added qty), or specific amount |
| `triggerType` | Yes | `"LAST_TRADED"` or `"MARK_PRICE"` |
| `takeProfitTriggerPrice` | Required for TP | Price level that triggers the take-profit |
| `takeProfitOrderPrice` | Required for TP | Price at which the TP order is placed. `"-1"` for market |
| `stopLossTriggerPrice` | Required for SL | Price level that triggers the stop-loss |
| `stopLossOrderPrice` | Required for SL | Price at which the SL order is placed. `"-1"` for market |
| `side` | Spot only | `"buy"` or `"sell"` (required on spot; auto-inferred on futures) |
| `customerOrderId` | No | Alphanumeric reference ID, unique across all open orders |

Specifying only TP fields creates a `TAKE_PROFIT` conditional. Only SL fields creates a `STOP_LOSS`. Both together creates an `OCO`.

### Examples

**Take-profit only on spot:**

```bash
python3 {baseDir}/scripts/valr_request.py POST /v1/orders/conditionals \
  --body '{
    "pair": "BTCUSDT",
    "quantity": "0.0001",
    "triggerType": "LAST_TRADED",
    "side": "sell",
    "takeProfitTriggerPrice": "200000",
    "takeProfitOrderPrice": "199000"
  }'
```

**OCO on futures — close entire position at market (TP and SL):**

```bash
python3 {baseDir}/scripts/valr_request.py POST /v1/orders/conditionals \
  --body '{
    "pair": "BTCUSDTPERP",
    "quantity": "0",
    "triggerType": "LAST_TRADED",
    "takeProfitTriggerPrice": "30000",
    "takeProfitOrderPrice": "-1",
    "stopLossTriggerPrice": "200000",
    "stopLossOrderPrice": "-1"
  }' \
  --subaccount-id <futures-subaccount-id>
```

**Stop-loss only on spot:**

```bash
python3 {baseDir}/scripts/valr_request.py POST /v1/orders/conditionals \
  --body '{
    "pair": "ETHUSDT",
    "quantity": "0.01",
    "triggerType": "LAST_TRADED",
    "side": "sell",
    "stopLossTriggerPrice": "1000",
    "stopLossOrderPrice": "990"
  }'
```

### Response

```json
{ "id": "7a19f5a1-afad-4138-bb9a-65a136e6c507" }
```

### Common errors

| Code | Message | Fix |
|---|---|---|
| `-21403` | Could not place conditional order as it would have triggered immediately | The trigger price is already past the current market price — adjust it |
| `-21405` | No open position for conditional order | On futures, an open position must exist before attaching a conditional |
| `-21408` | Maximum number of conditional orders exceeded | Cancel some existing conditionals first |
| `-21401` / `-21402` | Take profit / stop loss price conflict | TP trigger must be above SL trigger for buys; below for sells |

---

## Attach a Conditional to a New Order (OT_OCO)

When placing a limit or market order, you can include a `conditionalOrderData`
object in the request body to attach TP/SL that activates **when the parent order fills**.
The resulting conditional has `conditionalType: "OT_OCO"` and a `linkedOrderId`
pointing to the parent order.

This is supported on:
- `POST /v2/orders/limit`
- `POST /v2/orders/market`

For the base order fields (`side`, `quantity`, `price`, `pair`, etc.), see
`{baseDir}/references/trading.md`.

### `conditionalOrderData` fields

The fields are identical to the standalone `POST /v1/orders/conditionals` body:

| Field | Required | Description |
|---|---|---|
| `quantity` | Yes | Base amount for the conditional. `"0"` closes all (futures), `"-1"` closes added qty |
| `triggerType` | Yes | `"LAST_TRADED"` or `"MARK_PRICE"` |
| `takeProfitTriggerPrice` | Required for TP | Price level that triggers the take-profit |
| `takeProfitOrderPrice` | Required for TP | Price for the TP order. `"-1"` for market |
| `stopLossTriggerPrice` | Required for SL | Price level that triggers the stop-loss |
| `stopLossOrderPrice` | Required for SL | Price for the SL order. `"-1"` for market |
| `customerOrderId` | No | Reference ID for the conditional (separate from the parent order's ID) |

### Example — limit buy with TP+SL attached

```bash
python3 {baseDir}/scripts/valr_request.py POST /v2/orders/limit \
  --body '{
    "side": "BUY",
    "quantity": "0.001",
    "price": "60000",
    "pair": "BTCUSDT",
    "timeInForce": "GTC",
    "conditionalOrderData": {
      "quantity": "0.001",
      "triggerType": "LAST_TRADED",
      "takeProfitTriggerPrice": "80000",
      "takeProfitOrderPrice": "79000",
      "stopLossTriggerPrice": "55000",
      "stopLossOrderPrice": "54000"
    }
  }'
```

The response includes `conditionalOrderId` alongside the order `id` when a conditional is attached.

### Note

The conditional is **not active until the parent order fills**. While the parent order is open, you will not see the conditional in `GET /v1/orders/conditionals`. Once the parent fills, the conditional appears with `conditionalType: "OT_OCO"`.

---

## List Active Conditional Orders

`GET /v1/orders/conditionals` — returns all currently active conditional orders across all pairs.

```bash
python3 {baseDir}/scripts/valr_request.py GET /v1/orders/conditionals
```

### Response fields

| Field | Type | Description |
|---|---|---|
| `orderId` | string | VALR-assigned UUID for the conditional order |
| `conditionalType` | string | `TAKE_PROFIT`, `STOP_LOSS`, `OCO`, or `OT_OCO` |
| `currencyPair` | string | Pair symbol |
| `triggerType` | string | `LAST_TRADED` or `MARK_PRICE` |
| `triggerOrderSide` | string | Which side the triggered order will be placed on |
| `triggerOrderType` | string | `"limit"` (spot) or `"limit-reduce-only"` (futures) |
| `quantity` | string | Base amount for the triggered order |
| `takeProfitTriggerPrice` | string | TP trigger price (if applicable) |
| `takeProfitPlacePrice` | string | TP order price (if applicable) |
| `stopLossTriggerPrice` | string | SL trigger price (if applicable) |
| `stopLossPlacePrice` | string | SL order price (if applicable) |
| `linkedOrderId` | string | Parent order ID for OT_OCO (if applicable) |
| `customerOrderId` | string | Your reference ID (if provided) |
| `allowMargin` | boolean | Whether margin is enabled |
| `createdAt` | string | ISO 8601 creation timestamp |
| `updatedAt` | string | ISO 8601 last-updated timestamp |

### Example response

```json
[
  {
    "orderId": "019d880d-51d7-78cb-97d3-f84ae26ccc9e",
    "triggerOrderSide": "sell",
    "triggerOrderType": "limit",
    "currencyPair": "BTCUSDT",
    "createdAt": "2026-04-13T18:14:27.543Z",
    "updatedAt": "2026-04-13T18:14:27.543Z",
    "triggerType": "LAST_TRADED",
    "conditionalType": "TAKE_PROFIT",
    "quantity": "0.0001",
    "takeProfitTriggerPrice": "200000",
    "takeProfitPlacePrice": "199000",
    "allowMargin": false
  },
  {
    "orderId": "019d880d-cfe4-7a01-845c-83409fe64061",
    "triggerOrderSide": "sell",
    "triggerOrderType": "limit",
    "currencyPair": "BTCUSDT",
    "createdAt": "2026-04-13T18:14:59.812Z",
    "updatedAt": "2026-04-13T18:14:59.812Z",
    "triggerType": "LAST_TRADED",
    "conditionalType": "OCO",
    "quantity": "0.0001",
    "takeProfitTriggerPrice": "200000",
    "takeProfitPlacePrice": "199000",
    "stopLossTriggerPrice": "30000",
    "stopLossPlacePrice": "29000",
    "allowMargin": false
  }
]
```

Returns `[]` if no active conditional orders exist.

---

## Check Conditional Order Status

`GET /v1/orders/conditionals/conditional/{currencyPair}/orderid/{orderId}`

```bash
python3 {baseDir}/scripts/valr_request.py GET \
  /v1/orders/conditionals/conditional/BTCUSDT/orderid/019d880d-51d7-78cb-97d3-f84ae26ccc9e
```

### Additional response fields (vs list endpoint)

| Field | Type | Description |
|---|---|---|
| `orderStatusType` | string | `"Placed"`, `"Triggered"`, `"Cancelled"`, or `"Failed"` |
| `failedReason` | string | Why the order failed (if applicable) |
| `removeReason` | string | Why the order was removed (e.g. `"CANCELLED_BY_USER"`) |

### Example response

```json
{
  "orderId": "019d880d-51d7-78cb-97d3-f84ae26ccc9e",
  "triggerOrderSide": "sell",
  "triggerOrderType": "limit",
  "currencyPair": "BTCUSDT",
  "createdAt": "2026-04-13T18:14:27.543Z",
  "updatedAt": "2026-04-13T18:15:32.879Z",
  "triggerType": "LAST_TRADED",
  "conditionalType": "TAKE_PROFIT",
  "orderStatusType": "Placed",
  "quantity": "0.0001",
  "takeProfitTriggerPrice": "210000",
  "takeProfitPlacePrice": "209000"
}
```

---

## Modify a Conditional Order

`PUT /v1/orders/conditionals/modify` — returns `202 Accepted` with the order ID.

Modified conditional orders retain their original `orderId`.

### Request body

`orderId` and `pair` are required to identify the order. All price and quantity fields are optional — include only the fields you want to change.

| Field | Required | Description |
|---|---|---|
| `orderId` | One of | VALR order UUID. Required if `customerOrderId` is not used |
| `customerOrderId` | One of | Your reference ID. Required if `orderId` is not used |
| `pair` | Yes | Currency pair of the conditional order |
| `newQuantity` | No | New base amount |
| `newTakeProfitTriggerPrice` | No | New TP trigger price |
| `newTakeProfitOrderPrice` | No | New TP order price |
| `newStopLossTriggerPrice` | No | New SL trigger price |
| `newStopLossOrderPrice` | No | New SL order price |

> Adding SL fields to a `TAKE_PROFIT` order upgrades it to `OCO`. Adding TP fields to a `STOP_LOSS` order also upgrades it to `OCO`.

### Example

```bash
python3 {baseDir}/scripts/valr_request.py PUT /v1/orders/conditionals/modify \
  --body '{
    "orderId": "019d880d-51d7-78cb-97d3-f84ae26ccc9e",
    "pair": "BTCUSDT",
    "newTakeProfitTriggerPrice": "210000",
    "newTakeProfitOrderPrice": "209000"
  }'
```

### Response

```json
{ "id": "019d880d-51d7-78cb-97d3-f84ae26ccc9e" }
```

### Common errors

| Code | Message |
|---|---|
| `-21413` | Could not find conditional order to modify |
| `-21414` | Modify would not have changed anything |
| `-21416` | Modification would trigger the order immediately |

---

## Cancel Conditional Orders

Conditional orders are **not** cancelled with `DELETE /v2/orders/order` — that endpoint only cancels regular orders. Use the endpoints below.

### Cancel a single conditional order

`DELETE /v1/orders/conditionals/conditional` — returns `202 Accepted` (no body).

```bash
python3 {baseDir}/scripts/valr_request.py DELETE /v1/orders/conditionals/conditional \
  --body '{"orderId": "019d880d-51d7-78cb-97d3-f84ae26ccc9e", "pair": "BTCUSDT"}'
```

Body must include `pair` and either `orderId` or `customerOrderId`.

### Cancel all conditional orders for a pair

`DELETE /v1/orders/conditionals/{currencyPair}` — returns `200 OK` with an array of cancelled order IDs.

```bash
python3 {baseDir}/scripts/valr_request.py DELETE /v1/orders/conditionals/BTCUSDT
```

### Cancel all conditional orders

`DELETE /v1/orders/conditionals` — cancels all conditional orders across all pairs. Returns `200 OK` with an array of cancelled order IDs.

```bash
python3 {baseDir}/scripts/valr_request.py DELETE /v1/orders/conditionals
```

### Cancel response (pair and all-pairs endpoints)

```json
[
  { "orderId": "019d880d-cfe4-7a01-845c-83409fe64061" },
  { "orderId": "019d880d-51d7-78cb-97d3-f84ae26ccc9e" }
]
```

---

## Conditional Order History

`GET /v1/orders/conditionals/{currencyPair}/history` — returns past conditional orders for a pair, including triggered, cancelled, and failed ones.

```bash
python3 {baseDir}/scripts/valr_request.py GET /v1/orders/conditionals/BTCUSDT/history
```

### Query parameters

| Parameter | Type | Description |
|---|---|---|
| `skip` | integer | Records to skip. Default: 0 |
| `limit` | integer | Max records to return |
| `startTime` | string | ISO 8601 UTC start filter |
| `endTime` | string | ISO 8601 UTC end filter |
| `triggeredOnly` | boolean | Return only triggered orders. Default: false |
| `removedOnly` | boolean | Return only removed/cancelled orders. Default: false |
| `failedOnly` | boolean | Return only failed orders. Default: false |

### Response

Same fields as the status endpoint, including `orderStatusType`, `removeReason`, and `failedReason`.

When presenting history results, include `orderStatusType` and `removeReason` (if present) for each record — do not collapse these into a single summary sentence. `removeReason` tells the user why each specific order ended (e.g. `"CANCELLED_BY_USER"`, `"TRIGGERED"`). Include `failedReason` per-record when present.

### Example response

```json
[
  {
    "orderId": "019d880d-cfe4-7a01-845c-83409fe64061",
    "triggerOrderSide": "sell",
    "triggerOrderType": "limit",
    "currencyPair": "BTCUSDT",
    "createdAt": "2026-04-13T18:14:59.812Z",
    "updatedAt": "2026-04-13T18:16:04.074Z",
    "triggerType": "LAST_TRADED",
    "conditionalType": "OCO",
    "orderStatusType": "Cancelled",
    "removeReason": "CANCELLED_BY_USER",
    "quantity": "0.0001",
    "takeProfitTriggerPrice": "200000",
    "takeProfitPlacePrice": "199000",
    "stopLossTriggerPrice": "30000",
    "stopLossPlacePrice": "29000"
  }
]
```
