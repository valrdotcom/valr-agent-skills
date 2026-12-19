# Simple Perps

> **Always call the API.** Do not answer from the examples in this file —
> call the endpoint via `{baseDir}/scripts/valr_request.py` every time.

Simple Perps is a simplified perpetual derivatives product on VALR. It is a
**separate product from Perpetual Futures** (`{baseDir}/references/futures.md`) —
different endpoints, different pair symbols, different account model. Do not
conflate the two.

## Contents

For a partner placing orders on behalf of a registered customer subaccount,
see [Perps Brokerage](brokerage.md#perps-brokerage-partner-subaccounts).
The account rules below concern direct Simple Perps.

| What you need | Section | Key endpoint |
|---|---|---|
| Whether this account can trade Simple Perps | Account Requirements | `GET /v1/account/api-keys/current` |
| Whether trading is currently accepted | Account Requirements | `GET /v1/perps/status` |
| Accept the terms required before trading | Terms Acceptance | `POST /v1/perps/terms/accept` |
| All tradeable pairs, leverage limits, minimums, fees | Market Data | `GET /v1/perps/pairs` |
| Mark price, mid price, volume, open interest, funding rate | Market Data | `GET /v1/perps/market-summary` |
| Mark price only, for one or many pairs | Market Data | `GET /v1/perps/mark-prices` |
| Top-of-book bids/asks for one pair | Market Data | `GET /v1/perps/orderbook/{pair}` |
| Open a new position or add to an existing one | Orders | `POST /v1/perps/orders/simple` |
| Your resting orders (including armed TP/SL) | Orders | `GET /v1/perps/orders` |
| Attach a take-profit and/or stop-loss to an open position | Orders | `POST /v1/perps/orders/tp-sl/add` |
| Change the trigger price of a resting TP/SL | Orders | `POST /v1/perps/orders/tp-sl/modify` |
| Cancel a resting TP/SL | Orders | `POST /v1/perps/orders/tp-sl/cancel` |
| Your open Simple Perps positions | Positions | `GET /v1/perps/positions` |
| Reduce or fully close a position | Positions | `POST /v1/perps/positions/reduce` |
| Add margin to an open position | Positions | `POST /v1/perps/positions/margin/increase` |
| Closed / partially-reduced position history | History | `GET /v1/perps/positions/history` |
| Order lifecycle history (status transitions) | History | `GET /v1/perps/orders/history` |
| Individual fill history | History | `GET /v1/perps/trade-history` |
| Funding paid/received on your positions | History | `GET /v1/perps/funding-history` |
| Margin committed to or returned from positions | History | `GET /v1/account/transactionhistory` |

> **Read the full section before calling any endpoint.** The table doesn't
> show required fields, body schemas, or the constraints that decide whether
> a write is accepted.

## Simple Perps vs Perpetual Futures

| | Simple Perps | Perpetual Futures |
|---|---|---|
| Account | **Main account only** — subaccounts are not supported at this time | **Subaccount only** — cannot trade on the main account |
| Endpoint namespace | `/v1/perps/*` | `/v1/positions/*`, `/v1/margin/*`, `/v1/public/futures/*` |
| Pair symbol | `BTCUSDC`, `xyz:GOLDUSDC` | `BTCUSDTPERP` |
| Collateral / quote currency | USDC | USDT |
| Margin model | Isolated per position, funded from main account spot balance | Cross margin on the futures subaccount |
| Order types | Market-only open/increase, plus one take-profit and one stop-loss per position | Full limit/market/stop/conditional order suite |
| Leverage | Set per order at open time, capped per pair by `maxLeverage` | Set per pair via `PUT /v1/margin/leverage`, applies until changed |
| Asset classes | Crypto, plus **stocks, commodities, FX, and indices** (`xyz:` prefix) | Crypto only |
| Market data | Requires authentication (no public equivalent) | Public under `/v1/public/futures/*` |
| Gating | One-time terms acceptance (`POST /v1/perps/terms/accept`) + venue-wide `readOnly` flag | Per-subaccount futures enablement |

## Which product does the user mean?

A request that mentions "perps"/"futures" language but has no pair symbol,
subaccount, or leverage wording to key on (e.g. *"I want to trade perps on
VALR — what cryptos can I trade?"*) cannot be resolved by the account-model
or pair-symbol signals alone — there's nothing structural to check yet. For
these, resolve on **product terminology** first, using this precedence
ladder (highest-priority signal wins; stop at the first match):

1. **Explicit pair symbol** — a `BTCUSDTPERP`-style symbol means Perpetual
   Futures; an `xyz:`-prefixed symbol means Simple Perps (no spot/futures
   equivalent exists for `xyz:` pairs).
2. **Account context** — a named or futures-enabled subaccount in the
   request means Perpetual Futures (Simple Perps never has a subaccount).
3. **Product terminology** — **the word "futures" is the only tell for the
   orderbook product.** If the user says "futures" or "perpetual futures",
   route to Perpetual Futures (`futures.md`). Otherwise, "perps", "perp",
   "perpetuals", or "simple perps" all route to **Simple Perps** — including
   "perpetuals" on its own, despite sounding like a synonym for "perpetual
   futures".
4. **Nothing above applies** — default to Simple Perps.

**Route decisively — do not hedge by presenting both products as equally
likely candidates and asking the user to pick.** Instead, state which
product you're answering for and name the other one in a single line (e.g.
"This is about Simple Perps — VALR also has a separate Perpetual Futures
product if that's what you meant"). This is not a request for confirmation:
answer the routed product's question immediately in the same response,
without waiting for the user to reply. Do not fetch and present both
products' full pair lists side by side as the primary answer.

**Example:** *"I want to trade perps on VALR — what cryptos can I trade?"*
has no symbol, no subaccount, and says "perps" not "futures" → Simple Perps.
Call `GET /v1/perps/pairs` and answer from that response.

**Example (precedence):** *"What's my BTCUSDTPERP perps position?"* — the
word "perps" is present, but the explicit `BTCUSDTPERP` symbol (rule 1)
outranks it → Perpetual Futures.

## Pair Symbol Collision (read before routing any order)

Simple Perps pairs and VALR spot pairs share the same symbol space, and
**many symbols exist as both** — including `BTCUSDC`, `ETHUSDC`, `SOLUSDC`,
`DOGEUSDC`, `AVAXUSDC`. Unlike `BTCUSDTPERP`, a symbol like `BTCUSDC` does
**not** tell you which product a user means. Do not assume the exact set of
colliding symbols — cross-check `GET /v1/public/pairs` (spot) against
`GET /v1/perps/pairs` (Simple Perps) if you need to know precisely which
symbols collide; VALR can add or remove pairs from either list at any time.

**Default rule: treat a bare symbol + amount as a spot order** (see
`{baseDir}/references/trading.md`). Spot is the long-standing meaning of
these symbols and carries no liquidation risk, so it is the safer default
when intent is unstated. **Mention in your response that Simple Perps is
also available on that pair** for leveraged exposure when you successfully
place a spot order on a colliding symbol — not only when the user asks
about leverage. Do not place the order silently as if Simple Perps didn't
exist on that symbol. If the order fails, or you are still clarifying
intent, keep the response focused on that — do not append a leveraged-
product suggestion to an error or a clarifying question.

**Route to Simple Perps instead** when the request includes any of:
- Leverage (e.g. "5x", "with 10x leverage")
- Position language: "long", "short", "open a position", "close my position"
- Take-profit / stop-loss framing tied to a new trade
- An explicit mention of "perps" or "Simple Perps"
- An `xyz:`-prefixed symbol (these only exist on Simple Perps — no collision
  risk, see below)

`xyz:`-prefixed symbols (stocks, commodities, FX, indices — e.g.
`xyz:AAPLUSDC`, `xyz:GOLDUSDC`, `xyz:EURUSDC`, `xyz:XYZ100USDC`) exist **only**
on Simple Perps. There is no spot equivalent, so these never need
disambiguation — route them to Simple Perps directly.

## Account Requirements

### Main account only — do not scope to a subaccount

Simple Perps trades **only on the VALR main account**. Subaccounts are not
supported at this time.

- **Never pass `--subaccount-id` to any `/v1/perps/*` endpoint — not even to
  check or confirm something.** It is silently accepted and returns `[]`,
  indistinguishable from "no positions/orders", so there is no error to
  catch the mistake. To answer a subaccount-scoped Simple Perps question,
  explain that Simple Perps has no subaccount scope, then (if helpful) query
  the unscoped endpoint for the main account.
- Before assuming Simple Perps is usable, check
  `GET /v1/account/api-keys/current`. If `isSubAccount: true`, the current
  key **cannot use Simple Perps at all** — tell the user plainly that a
  main-account key is required, rather than reporting empty positions/orders
  as if the account simply has none.
- Margin for Simple Perps positions is funded from the **main account's spot
  balance** — consistent with the main-account-only scoping.

This is the inverse of Perpetual Futures, which requires a futures-enabled
**subaccount** and cannot be traded on the main account. See
`{baseDir}/references/futures.md`.

### Every endpoint requires authentication

Unlike Perpetual Futures — where market data (`/v1/public/futures/*`) is
public — **every `/v1/perps/*` endpoint requires a valid API key**, including
pair listings, mark prices, and the order book. There is no unauthenticated
equivalent. A request without credentials returns:

```json
{"code":-11268,"message":"API key header missing: X-VALR-API-KEY"}
```

### Rate limits and data freshness

Limits are per account, shared across all `/v1/perps/*` routes: 60
requests/second for `POST`/`PUT`, 300 requests/second for `GET`.

Read endpoints (positions, orders, history, market data) can lag slightly
behind the latest state. Writes are confirmed in their own response — use
the `position` returned by an order, reduce, or margin call rather than
immediately re-reading `GET /v1/perps/positions`. Apart from the expected
`null` after a full close, the `position` in a write response can
occasionally be `null` or stale; if so, read `GET /v1/perps/positions` to
confirm.

### Terms acceptance gates trading

Trading requires one-time acceptance of the Simple Perps terms. Until
accepted, every write endpoint fails with `-14`. See Terms Acceptance below.

VALR's Perps documentation lists a one-time USD 1 activation fee, deducted
on the account's first filled Simple Perps trade.

### Venue can be read-only — `GET /v1/perps/status`

Reports whether the venue currently accepts writes:

```bash
python3 {baseDir}/scripts/valr_request.py GET /v1/perps/status
```

```json
{"readOnly": false, "serverTime": 1789641746370}
```

When `readOnly: true`, all write endpoints return `503 SERVICE_UNAVAILABLE`.
The underlying reason is not exposed. Check this before attempting a write
if you are polling or retrying.

## Terms Acceptance

Before an account can place any Simple Perps order, it must accept the
applicable terms via `POST /v1/perps/terms/accept` — a one-time action.
Until accepted, every write endpoint fails with:

```json
{"code":-14,"message":"Our terms and conditions must be accepted before trading"}
```

**This check runs before field-level validation.** A request that is
invalid for other reasons too (e.g. an amount below the minimum) still
returns `-14` specifically, not a generic validation error, until terms are
accepted. Do not assume a `-14` response tells you anything about whether
the rest of the request was well-formed.

**Never call `POST /v1/perps/terms/accept` on the user's behalf without
explicit instruction to do so in that turn.** This endpoint accepts a legal
agreement (Terms of Service and Risk Disclosures) on the user's behalf. If a
trade attempt fails with `-14`, explain that Simple Perps terms have not been
accepted, and only call the endpoint if the user explicitly tells you to
accept them. Read-only endpoints (positions, orders, history, market data)
work regardless of terms acceptance.

### Accept trading terms — `POST /v1/perps/terms/accept`

Accepts the Terms of Service and Risk Disclosures required before any
Simple Perps order can be placed. One-time in intent, but safe to call more
than once (see Idempotency below).

```bash
python3 {baseDir}/scripts/valr_request.py POST /v1/perps/terms/accept
```

**Request body:** none.

**Response:** `200 OK` with an empty body on success.

**Idempotency:** calling this endpoint again after terms have already been
accepted also returns `200` with an empty body — it does not error, and has
no additional effect beyond the first call. It is safe to call once per
session if you are unsure whether terms were already accepted, **but only
when the user has explicitly asked you to accept them** — idempotency is not
licence to call this speculatively or defensively.

**Terms status cannot be read.** There is no endpoint that reports whether
terms have been accepted. **Never send a write request to find out** — not
with an empty body, a placeholder body, or a minimum-size order. A `-14` is
only meaningful as the response to a trade the user has explicitly asked you
to place. If terms status matters before the user trades, tell them it will
be confirmed when they place their first order.

## Market Data

### All pairs, limits, and fees — `GET /v1/perps/pairs`

Returns trading rules for every enabled Simple Perps pair. This is the
source of truth for `minMarginAmount`, `minMarginIncrement`, `minNotional`,
decimal places, per-pair `maxLeverage`, `riskLimit`, and fee rates.

```bash
python3 {baseDir}/scripts/valr_request.py GET /v1/perps/pairs
```

**Response** is an array, one object per pair, spanning categories such as
`CRYPTO`, `STOCKS`, `COMMODITIES`, `FX`, `INDICES`, and `PRE_IPO` — call the
endpoint for the current pair count and category list, both of which VALR
can change without notice:

```json
{
  "pair": "BTCUSDC",
  "baseAsset": "BTC",
  "baseDecimalPlaces": 5,
  "maxLeverage": 40,
  "category": "CRYPTO",
  "minNotional": "11",
  "minMarginAmount": "2",
  "minMarginIncrement": "0.01",
  "priceDecimalPlaces": 1,
  "priceSignificantFigures": 5,
  "valrTakerFeePercentage": "0.055",
  "thirdPartyTakerFeePercentage": "0.045",
  "riskLimit": "20",
  "longName": "Bitcoin",
  "tags": []
}
```

| Field | Type | Description |
|---|---|---|
| `pair` | string | Pair symbol. `xyz:`-prefixed for non-crypto assets |
| `baseAsset` | string | Underlying asset symbol |
| `baseDecimalPlaces` | number | Decimal precision for position/order quantity |
| `maxLeverage` | number | Maximum leverage this pair supports. Varies per pair — read live |
| `category` | string | e.g. `CRYPTO`, `STOCKS`, `COMMODITIES`, `FX`, `INDICES`. Read live for the current set |
| `minNotional` | string (decimal) | Minimum position size in quote currency (USDC) |
| `minMarginAmount` | string (decimal) | Minimum margin to open or add, in USDC |
| `minMarginIncrement` | string (decimal) | Smallest margin increment, e.g. `0.01` |
| `priceDecimalPlaces` | number | Maximum decimal places for any submitted price. One of two price precision rules — see "Price precision" under Orders |
| `priceSignificantFigures` | number | Maximum significant figures for any submitted non-whole price. One of two price precision rules — see "Price precision" under Orders |
| `valrTakerFeePercentage` | string (decimal) | Taker fee percentage charged by VALR |
| `thirdPartyTakerFeePercentage` | string (decimal) | Taker fee percentage passed through from a third-party liquidity source. Varies per pair — read live, do not assume crypto and non-crypto pairs follow a consistent pattern |
| `riskLimit` | string (decimal) | Maximum total margin, in USDC, permitted on this pair across a position's isolated margin. Enforced when increasing margin via `POST /v1/perps/positions/margin/increase` — the request is rejected if existing margin plus the added amount would exceed this value. Always fetch live rather than assuming a fixed number |
| `longName` | string | Human-readable asset name |
| `tags` | array of strings | Free-form tags, e.g. `["nasdaq","qqq"]` |

**Non-crypto pairs use the `xyz:` prefix** on both `pair` and `baseAsset`
(e.g. `xyz:AAPLUSDC`, `xyz:GOLDUSDC`). These have no spot equivalent on VALR.

**Never state a pair symbol, company/asset name, or count from memory.**
Copy every `pair` verbatim and read every name from `longName` in the live
response. Tickers mislead: `xyz:MUUSDC` is "Micron Technology", and the
real symbols for Arbitrum/Optimism are `ARBUSDC`/`OPUSDC`, not invented
variants like `ARBITUSDC`. Do not extrapolate by analogy either — neither
`xyz:GBPUSDC` nor `xyz:SPX500USDC` exists. If you are unsure a symbol was in
the response, say "see the full list" instead of guessing.

**This response is large and is often truncated by tool output limits.**
Never summarise "the rest" of a truncated response, and never state a total
or per-category count you haven't computed from the parsed array. Read the
full persisted output first.

**No maintenance margin data is exposed, and there is no pre-trade
liquidation estimator.** Unlike Perpetual Futures (`GET /v1/public/risklimit/{pair}`),
`/v1/perps/pairs` has no maintenance margin field. Never *estimate* a
liquidation distance from leverage (e.g. "liquidates at ~20% adverse
move"). The only liquidation figure is `liquidationPrice` on an already-open
position (`GET /v1/perps/positions`); once a position is open, you may
express the distance from that value. If asked before opening, say it is
calculated once the position exists.

`1/leverage` (e.g. 20% at 5x) is the **initial margin requirement** and is
fine to state, but it is **not** the liquidation distance. Liquidation
happens before that margin is exhausted, because a maintenance buffer and
fees erode it first.

### Market summary — `GET /v1/perps/market-summary`

Returns mark price, mid price, prior-day close, 24h volume, open interest,
and current funding rate.

```bash
python3 {baseDir}/scripts/valr_request.py GET "/v1/perps/market-summary?pairs=BTCUSDC,xyz:GOLDUSDC"
```

**Query parameters:**

| Parameter | Required | Description |
|---|---|---|
| `pairs` | No | Comma-separated pair symbols, e.g. `BTCUSDC,xyz:GOLDUSDC`. Uppercased and split on `,`; blank entries dropped. Omit to return every pair. Max 100 symbols per request |

**Response:**

```json
[
  {
    "pair": "BTCUSDC",
    "markPrice": "76698",
    "midPrice": "76712.5",
    "previousDayClose": "76375.0",
    "volume": "3075964.96957",
    "openInterest": "50.2524",
    "fundingRate": "0.0004588169"
  }
]
```

| Field | Type | Description |
|---|---|---|
| `pair` | string | Pair symbol |
| `markPrice` | string (decimal) | Current mark price used for PnL and liquidation calculations |
| `midPrice` | string (decimal) | Midpoint of the order book. May be `null` for illiquid pairs |
| `previousDayClose` | string (decimal) | Close price approximately 24h ago |
| `volume` | string (decimal) | 24h traded volume |
| `openInterest` | string (decimal) | Total open position size across all accounts, in the base asset |
| `fundingRate` | string (decimal) | Current funding rate. Positive = longs pay shorts |

### Mark prices only — `GET /v1/perps/mark-prices`

A lighter-weight endpoint when you only need current mark prices.

```bash
python3 {baseDir}/scripts/valr_request.py GET "/v1/perps/mark-prices?pairs=BTCUSDC,xyz:GOLDUSDC"
```

Same `pairs` query parameter rules as Market Summary. Omit to return all
pairs.

**Response** is a flat object, not an array:

```json
{"BTCUSDC": "76698", "xyz:GOLDUSDC": "4330.2"}
```

### Order book — `GET /v1/perps/orderbook/{pair}`

Returns the top of the book for a single pair.

```bash
python3 {baseDir}/scripts/valr_request.py GET /v1/perps/orderbook/BTCUSDC
```

**Response:**

```json
{
  "pair": "BTCUSDC",
  "updatedAt": 1789641753890,
  "bids": [["76712.0", "0.3", 1], ["76710.0", "0.00026", 1]],
  "asks": [["76713.0", "0.01641", 1], ["76724.0", "0.00026", 1]]
}
```

| Field | Type | Description |
|---|---|---|
| `pair` | string | Pair symbol |
| `updatedAt` | number | Unix epoch milliseconds — book snapshot time |
| `bids` | array of 3-tuples | `[price, quantity, orderCount]`, best price first |
| `asks` | array of 3-tuples | `[price, quantity, orderCount]`, best price first |

**Each level is a 3-element array, not an object** — `[price, quantity,
orderCount]`. Depth is **up to** 5 levels per side — illiquid pairs may
return fewer. Do not assume exactly 5.

An unrecognised pair returns a `400`-style error rather than an empty book:

```json
{"code":-1,"message":"Invalid request: Currency pair not found or not enabled: NOTAPAIR"}
```

**Colon in the path:** `xyz:`-prefixed pairs work directly in the path
segment (e.g. `/v1/perps/orderbook/xyz:GOLDUSDC`) — no encoding needed when
passed through `valr_request.py`.

## Positions

### View open positions — `GET /v1/perps/positions`

Returns your open Simple Perps positions.

```bash
python3 {baseDir}/scripts/valr_request.py GET /v1/perps/positions
```

**Do not pass `--subaccount-id`** — see Account Requirements above.

**Query parameters** (optional):

| Parameter | Description |
|---|---|
| `pair` | Filter to a single pair, e.g. `BTCUSDC`. An unrecognised pair returns `[]`, not an error |

**Response:**

```json
[
  {
    "pair": "BTCUSDC",
    "side": "BUY",
    "quantity": "0.0003",
    "entryPrice": "81187",
    "markPrice": "81083",
    "unrealisedPnl": "-0.0312",
    "leverage": 5,
    "marginUsed": "9.893162",
    "liquidationPrice": "48714.727426",
    "totalFunding": "0.034243",
    "updatedAt": 1788530408933
  }
]
```

| Field | Type | Description |
|---|---|---|
| `pair` | string | Pair symbol |
| `side` | string | `BUY` (long) or `SELL` (short) — uppercase, unlike Perpetual Futures' lowercase `buy`/`sell` |
| `quantity` | string (decimal) | Current position size, base asset |
| `entryPrice` | string (decimal) | Average entry price, rounded to the pair's `priceDecimalPlaces`. `GET /v1/perps/positions/history` returns the same figure at full precision — prefer this endpoint's value for anything display-only, and the history endpoint's value for calculations |
| `markPrice` | string (decimal) | Current mark price |
| `unrealisedPnl` | string (decimal) | Unrealised profit/loss at current mark price |
| `leverage` | number | Leverage in use for this position |
| `marginUsed` | string (decimal) | Isolated margin currently backing this position, in USDC |
| `liquidationPrice` | string (decimal) | Price at which this position would be liquidated |
| `totalFunding` | string (decimal) | Cumulative funding paid/received on this position. **Do not assume a sign convention for this field** — treat `GET /v1/perps/funding-history` as the authoritative signed record for funding direction instead |
| `updatedAt` | number | Unix epoch milliseconds — last update |

No open positions returns `[]`.

### Reduce or close a position — `POST /v1/perps/positions/reduce`

Reduces an open position by a specified quantity, or closes it in full when
`quantity` is omitted.

```bash
python3 {baseDir}/scripts/valr_request.py POST /v1/perps/positions/reduce \
  --body '{"pair":"BTCUSDC","quantity":"0.00013"}'
```

**Request body:**

| Field | Type | Required | Description |
|---|---|---|---|
| `pair` | string | Yes | Pair symbol |
| `quantity` | string (decimal) | No | Base-asset quantity to reduce by. Omit to close the entire position |

**Response (partial reduce):**

```json
{
  "reducedQuantity": "0.00013",
  "averagePrice": "86500",
  "amountWithdrawn": "15.274146",
  "position": {
    "pair": "BTCUSDC",
    "side": "SELL",
    "quantity": "0.00004",
    "entryPrice": "86499",
    "markPrice": "86499",
    "unrealisedPnl": "0",
    "leverage": 5,
    "marginUsed": "4.699778",
    "liquidationPrice": "201475.012346",
    "totalFunding": "0",
    "updatedAt": 1790001176081
  }
}
```

**Response (full close):** identical shape, with `position: null`.

| Field | Type | Description |
|---|---|---|
| `reducedQuantity` | string (decimal) | Quantity actually reduced |
| `averagePrice` | string (decimal) | Average execution price for this reduce |
| `amountWithdrawn` | string (decimal) | Margin released back to the main account's spot USDC balance |
| `position` | object or null | The position after the reduce, or `null` if it was fully closed |

**The pair's `minNotional` applies to a partial reduce's closed portion, not
the remaining position.** Reducing to a remainder below `minNotional` is
fine — reducing *by* an amount whose own notional value is below `minNotional`
is rejected with `-8`, even when both the position and the remainder are
comfortably above the minimum. Closing a position in full (`quantity`
omitted) is not subject to this check regardless of size. Reducing by more
than the current position size is rejected with a distinct `-1` message
rather than silently capping at the available quantity — see Error
Reference.

**Closing a position in full automatically cancels any resting TP/SL orders
attached to it.** After a full close, `GET /v1/perps/orders` returns `[]`
for that pair without a separate cancel call being needed — do not call
`tp-sl/cancel` on orders that were attached to a position you just fully
closed, since there is nothing left to cancel.

### Increase position margin — `POST /v1/perps/positions/margin/increase`

Adds isolated margin to an open position, reducing its leverage and moving
its liquidation price further from the mark price.

```bash
python3 {baseDir}/scripts/valr_request.py POST /v1/perps/positions/margin/increase \
  --body '{"pair":"BTCUSDC","amount":"17"}'
```

**Request body:**

| Field | Type | Required | Description |
|---|---|---|---|
| `pair` | string | Yes | Pair symbol |
| `amount` | string (decimal) | Yes | Margin to add, in USDC. Subject to the pair's `minMarginAmount`, same as opening a position |
| `payCurrencySymbol` | string | No | Currency to fund from. Defaults to `USDC`; other currencies are converted — see "Funding margin from a non-USDC currency" under Orders below |

**Response:**

```json
{
  "amountAdded": "17",
  "position": {
    "pair": "BTCUSDC",
    "side": "SELL",
    "quantity": "0.00017",
    "entryPrice": "86499",
    "markPrice": "86499",
    "unrealisedPnl": "0",
    "leverage": 5,
    "marginUsed": "19.985298",
    "liquidationPrice": "201540.32244",
    "totalFunding": "0",
    "updatedAt": 1790001086185
  }
}
```

**`riskLimit` is enforced here precisely**: the request is rejected with
`-13` if the position's total margin (existing `marginUsed` plus `amount`)
would exceed the pair's `riskLimit` from `GET /v1/perps/pairs`. There is no
partial fill — the entire `amount` is rejected if it would breach the cap,
even by a small margin. There is no corresponding "decrease margin"
endpoint; to reduce margin held against a position, use
`POST /v1/perps/positions/reduce` instead.

## Orders

### Place an order (open or increase) — `POST /v1/perps/orders/simple`

Opens a new position, or increases an existing one on the same pair and
side. This is the only way to enter a Simple Perps position — there is no
separate limit-order endpoint.

**Submitting the opposite side while a position is open is rejected**, not
silently reduced or flipped. The message names both sides:

```json
{"code":-1,"message":"Invalid request: SELL order would have reduced an existing BUY position."}
```

A `BUY` against an open `SELL` is rejected the same way, with the sides
reversed in the message.

Combined with `POST /v1/perps/positions/reduce` rejecting a quantity larger
than the current position (see below), there is no single call that reverses
a position's direction. To flip from long to short (or vice versa), fully
close the existing position first (`reduce` with `quantity` omitted), then
open a new position on the opposite side.

```bash
python3 {baseDir}/scripts/valr_request.py POST /v1/perps/orders/simple \
  --body '{"pair":"BTCUSDC","side":"SELL","amount":"3","leverage":5,"takeProfitPrice":"72000","stopLossPrice":"100000"}'
```

**Request body:**

| Field | Type | Required | Description |
|---|---|---|---|
| `pair` | string | Yes | Pair symbol |
| `side` | string | Yes | `BUY` or `SELL`, uppercase |
| `amount` | string (decimal) | Yes | Margin to commit, in USDC. Subject to the pair's `minMarginAmount`, and `minNotional` checked against `amount × leverage` |
| `leverage` | number | Required on open | Required when opening a new position; rejected with a specific error if omitted. On an increase, omit it, or pass the exact value already in use — passing a different value is rejected: `"Leverage 5x does not match the open position's 10x. Omit leverage to keep it."`. Leverage cannot be changed mid-position |
| `takeProfitPrice` | string (decimal) | No | Only valid on open. Must be on the correct side of the current mark price — see below |
| `stopLossPrice` | string (decimal) | No | Only valid on open. Must be on the correct side of the current mark price — see below |
| `payCurrencySymbol` | string | No | Currency to fund the margin from. Defaults to `USDC`; other currencies are converted — see below |

**Funding margin from a non-USDC currency:** setting `payCurrencySymbol` to
anything other than `USDC` selects the funding asset. Enter `amount` in USDC
in either case. The conversion uses VALR's Simple Sell mechanism and is
charged that pair's `simplePercentage` fee (see
`{baseDir}/references/fees.md`), so less than the requested `amount` reaches
the position as margin. Both legs appear in
`GET /v1/account/transactionhistory` as a `SIMPLE_SELL` followed by a
`SIMPLE_FUTURES_MARGIN_TRANSFER`; the perps endpoints do not surface the
conversion cost. To avoid the conversion fee entirely, hold USDC and omit
`payCurrencySymbol`.

**`takeProfitPrice`/`stopLossPrice` side rules:** for a `BUY` (long),
`takeProfitPrice` must be above the current mark price and `stopLossPrice`
below it. For a `SELL` (short), the reverse. Violating this is rejected with
a `-1` error that echoes the live mark price used for the check.

**Price precision.** Every submitted price (`takeProfitPrice`,
`stopLossPrice`, and `triggerPrice` on `tp-sl/modify`) must satisfy both
rules, using the pair's values from `GET /v1/perps/pairs`:

1. At most `priceSignificantFigures` significant figures. Whole numbers are
   exempt. Leading zeros don't count; zeros between digits or after the
   decimal point do (`0.01234` has 4, `1.01234` has 6).
2. At most `priceDecimalPlaces` decimal places.

The usable decimals therefore shrink as the price gains integer digits. For
`BTCUSDC` (`priceDecimalPlaces: 1`) at a price around `70000`, no decimals
are allowed: `69975` is accepted, `69975.2` is rejected. Compute a price
that satisfies both rules before submitting — a violation is rejected with
`-1` `"Invalid price tick on takeProfitPrice"` (or `stopLossPrice`), which
names the field but not the rule broken.

**A stop-loss beyond the liquidation price is accepted, but the position is
liquidated before it can trigger.** Validation checks only the side of the
mark price, not `liquidationPrice`. A long's stop-loss below its
`liquidationPrice`, or a short's above it, is accepted here and by
`tp-sl/add` and `tp-sl/modify`. Before setting or modifying a stop-loss on
an open position, read `liquidationPrice` from `GET /v1/perps/positions`,
and if the trigger is beyond it, tell the user **before** submitting. When
opening with `stopLossPrice`, `liquidationPrice` only exists once the
position does — compare it with the stop-loss in the response and warn if
it is beyond. Adding margin moves `liquidationPrice` further away, but only
up to the pair's `riskLimit` (see Increase position margin).

**Response (opening a new position):**

```json
{
  "side": "SELL",
  "quantity": "0.00017",
  "averagePrice": "86499",
  "amountToReturn": "0",
  "position": {
    "pair": "BTCUSDC",
    "side": "SELL",
    "quantity": "0.00017",
    "entryPrice": "86499",
    "markPrice": "86499",
    "unrealisedPnl": "0",
    "leverage": 5,
    "marginUsed": "2.985126",
    "liquidationPrice": "102774.878722",
    "totalFunding": "0",
    "updatedAt": 1790000127913
  }
}
```

| Field | Type | Description |
|---|---|---|
| `side` | string | The side that was executed |
| `quantity` | string (decimal) | Base-asset quantity filled |
| `averagePrice` | string (decimal) | Average execution price |
| `amountToReturn` | string (decimal) | Margin the position didn't need (slippage or a favourable fill). Often `0`. Credited back to USDC `available` after this response returns, so a balance read straight after the order is briefly lower by this amount |
| `position` | object | The resulting position. See `GET /v1/perps/positions` for field descriptions |

**Increasing an existing position** returns the same shape; `entryPrice` on
the returned `position` becomes the size-weighted average of the prior and
new fills, not the new fill's price alone.

**Order history representation:** fills appear in
`GET /v1/perps/orders/history` with `orderType: "LIMIT"` and
`timeInForce: "IOC"`, not as a distinct "market order" type.

**This endpoint is rejected with `-14`** until `POST /v1/perps/terms/accept`
has been called at least once — see Terms Acceptance above. **It also
returns `503`** when the venue is read-only (see Account Requirements
above), and can return `-12` (see Insufficient liquidity below).

### View resting orders — `GET /v1/perps/orders`

Returns currently resting orders — this includes any armed take-profit and
stop-loss orders attached to open positions, not just pending limit orders.

```bash
python3 {baseDir}/scripts/valr_request.py GET /v1/perps/orders
```

**Do not pass `--subaccount-id`** — see Account Requirements above.

**Query parameters** (optional):

| Parameter | Description |
|---|---|
| `pair` | Filter to a single pair. An unrecognised pair returns `[]`, not an error |

**Response:**

```json
[
  {
    "orderId": 59305201433,
    "pair": "BTCUSDC",
    "side": "SELL",
    "orderType": "TAKE_PROFIT_MARKET",
    "limitPrice": "82800",
    "quantity": "0",
    "originalQuantity": "0",
    "triggerPrice": "90000",
    "timeInForce": null,
    "createdAt": 1788528337039
  }
]
```

| Field | Type | Description |
|---|---|---|
| `orderId` | number | Unique order identifier |
| `pair` | string | Pair symbol |
| `side` | string | `BUY` or `SELL` |
| `orderType` | string | e.g. `LIMIT`, `TAKE_PROFIT_MARKET`, `STOP_MARKET` |
| `limitPrice` | string (decimal) | Limit price for the order (may be `0` for market-triggered TP/SL until triggered) |
| `quantity` | string (decimal) | Remaining quantity to fill |
| `originalQuantity` | string (decimal) | Original order quantity |
| `triggerPrice` | string (decimal) or null | Trigger price for stop/take-profit orders; `null` for plain limit orders |
| `timeInForce` | string or null | e.g. `IOC`, `GTC`; `null` for trigger orders |
| `createdAt` | number | Unix epoch milliseconds |

**`side` faces the position it closes, not the position's own direction.** A
long position's take-profit and stop-loss both read `side: SELL`; a short
position's both read `side: BUY` — the exact mirror. Either way, `side`
describes the closing order, not the position it protects. Do not interpret
a resting order's `side` as the underlying position's direction —
cross-reference `pair` against `/v1/perps/positions` instead.

**`limitPrice` on a TP/SL order is an execution price limit set automatically
by the exchange**, distinct from `triggerPrice` — set above the trigger for
a closing `BUY`, below it for a closing `SELL` (the direction that favours
execution). Do not compute or estimate `limitPrice` yourself — always read
`triggerPrice` and `limitPrice` directly from the API response. Present
`triggerPrice` to the user as the trigger price they set; `limitPrice` is an
exchange execution guard, not a separate user-defined target.

An account with nothing resting returns `[]`.

### Attach take-profit / stop-loss — `POST /v1/perps/orders/tp-sl/add`

Adds a take-profit and/or stop-loss to an already-open position that
doesn't yet have one (or is missing one side).

```bash
python3 {baseDir}/scripts/valr_request.py POST /v1/perps/orders/tp-sl/add \
  --body '{"pair":"BTCUSDC","stopLossPrice":"100000"}'
```

**Request body:**

| Field | Type | Required | Description |
|---|---|---|---|
| `pair` | string | Yes | Pair symbol |
| `takeProfitPrice` | string (decimal) | At least one of these two | Same side and price precision rules as opening — see "Place an order" above |
| `stopLossPrice` | string (decimal) | At least one of these two | Same side and price precision rules as opening. Not checked against `liquidationPrice` — see "Place an order" above |

Providing neither is rejected with `-1`. **A single-sided call succeeds
alongside an existing order on the other side** — adding only
`stopLossPrice` when a take-profit is already resting does not disturb the
existing take-profit. A position can hold at most one resting take-profit
and one resting stop-loss at a time.

**Response:** `200 OK` with an empty body on success.

### Modify take-profit / stop-loss — `POST /v1/perps/orders/tp-sl/modify`

Changes the trigger price of a resting TP/SL order.

```bash
python3 {baseDir}/scripts/valr_request.py POST /v1/perps/orders/tp-sl/modify \
  --body '{"pair":"BTCUSDC","orderId":60665349609,"triggerPrice":"72000"}'
```

**Request body:**

| Field | Type | Required | Description |
|---|---|---|---|
| `pair` | string | Yes | Pair symbol |
| `orderId` | number | Yes | The resting order's ID, from `GET /v1/perps/orders` |
| `triggerPrice` | string (decimal) | Yes | The new trigger price. Subject to the price precision rules; for a stop-loss, not checked against `liquidationPrice` — see "Place an order" above |

**Response:**

```json
{"newOrderId": 60665377198}
```

**Modifying cancels the old order and places a new one** — the old
`orderId` shows `status: "CANCELED"` in `GET /v1/perps/orders/history`, and
the returned `newOrderId` is a distinct order with its own recalculated
`limitPrice`. Track the position going forward using `newOrderId`, not the
one you submitted. An `orderId` that doesn't correspond to a currently
resting order is rejected with `-11`.

**`triggerPrice` must satisfy both price precision rules** (significant
figures and decimal places) — see "Price precision" under "Place an order".
A violation is rejected with `-1` `"Invalid price tick on stopLossPrice"`
(or `takeProfitPrice`).

### Cancel take-profit / stop-loss — `POST /v1/perps/orders/tp-sl/cancel`

Cancels a resting take-profit or stop-loss order.

```bash
python3 {baseDir}/scripts/valr_request.py POST /v1/perps/orders/tp-sl/cancel \
  --body '{"pair":"BTCUSDC","orderId":60665377198}'
```

**Request body:**

| Field | Type | Required | Description |
|---|---|---|---|
| `pair` | string | Yes | Pair symbol |
| `orderId` | number | Yes | The resting order's ID, from `GET /v1/perps/orders` |

**Response:** `200 OK` with an empty body on success.

Calling this endpoint with an `orderId` that does not exist or has already
been cancelled still returns `200 OK`. To confirm whether an order is
actively resting, query `GET /v1/perps/orders`.

## History

The four history endpoints below share query parameter conventions:

| Parameter | Required | Description |
|---|---|---|
| `pair` | No | Filter to a single pair |
| `startTime` | No | Epoch milliseconds. Defaults to seven days before `endTime` |
| `endTime` | No | Epoch milliseconds. Defaults to now |
| `skip` | No | Rows to skip. Default `0` |
| `limit` | No | Page size. Default and max `100` |

`startTime` must not be after `endTime` — violating this returns:

```json
{"code":-1,"message":"Invalid request: startTime must not be after endTime"}
```

An unrecognised `pair` filter returns an empty array rather than an error,
consistent with Positions and Resting Orders above.

### Closed position history — `GET /v1/perps/positions/history`

Returns closed and partially-reduced positions.

```bash
python3 {baseDir}/scripts/valr_request.py GET "/v1/perps/positions/history?pair=BTCUSDC&limit=20"
```

**Response:**

```json
[
  {
    "pair": "BTCUSDC",
    "side": "BUY",
    "leverage": 40,
    "openedQuantity": "0.00104",
    "closedQuantity": "0.00104",
    "entryPrice": "76592",
    "exitPrice": "76574",
    "entryNotional": "79.65568",
    "realisedPnl": "-0.01872",
    "totalFees": "0.159291",
    "totalFunding": "0",
    "status": "CLOSED",
    "closeReason": "MANUAL",
    "openedAt": 1789559290875,
    "closedAt": 1789559324629,
    "updatedAt": 1789559327621
  }
]
```

| Field | Type | Description |
|---|---|---|
| `pair` | string | Pair symbol |
| `side` | string | `BUY` or `SELL` |
| `leverage` | number | Leverage used for this position |
| `openedQuantity` | string (decimal) | **Cumulative** quantity opened over the position's life — not current size |
| `closedQuantity` | string (decimal) | Cumulative quantity closed |
| `entryPrice` | string (decimal) | Average entry price |
| `exitPrice` | string (decimal) | Average exit price |
| `entryNotional` | string (decimal) | Entry value **in quote currency (USDC)** — unlike every `quantity` field above, which is base-asset |
| `realisedPnl` | string (decimal) | **Gross** realised PnL — subtract `totalFees` and `totalFunding` for the net figure |
| `totalFees` | string (decimal) | Total trading fees across the position's life |
| `totalFunding` | string (decimal) | Total funding paid/received |
| `status` | string | e.g. `CLOSED` |
| `closeReason` | string | e.g. `MANUAL`, `LIQUIDATION` |
| `openedAt` / `closedAt` / `updatedAt` | number | Unix epoch milliseconds |

**`openedQuantity` and `closedQuantity` are cumulative, not the current
size.** Current position size (while still open) is reported directly by
`/v1/perps/positions` — do not derive it from this endpoint.

### Order history — `GET /v1/perps/orders/history`

Returns order status transitions over the time window.

```bash
python3 {baseDir}/scripts/valr_request.py GET "/v1/perps/orders/history?pair=BTCUSDC&limit=20"
```

**Response** — one row per status transition (placed, filled, cancelled,
etc.), newest first:

```json
[
  {
    "orderId": 59305201432,
    "pair": "BTCUSDC",
    "side": "BUY",
    "orderType": "LIMIT",
    "status": "FILLED",
    "limitPrice": "81927",
    "quantity": "0",
    "originalQuantity": "0.0003",
    "triggerPrice": null,
    "timeInForce": "IOC",
    "createdAt": 1788528337039,
    "statusAt": 1788528337039
  }
]
```

| Field | Type | Description |
|---|---|---|
| `orderId` | number | Order identifier |
| `pair` | string | Pair symbol |
| `side` | string | `BUY` or `SELL` |
| `orderType` | string | e.g. `LIMIT`, `TAKE_PROFIT_MARKET`, `STOP_MARKET` |
| `status` | string | See status values below |
| `limitPrice` | string (decimal) | Limit price at this transition |
| `quantity` | string (decimal) | Remaining quantity at this transition |
| `originalQuantity` | string (decimal) | Original order quantity |
| `triggerPrice` | string (decimal) or null | Trigger price for stop/take-profit orders |
| `timeInForce` | string or null | e.g. `IOC`, `GTC` |
| `createdAt` | number | Unix epoch milliseconds — order creation time (constant across all rows for the same order) |
| `statusAt` | number | Unix epoch milliseconds — when this specific status was reached |

**One order produces multiple rows** — one per status transition. **Group by
`orderId`** to reconstruct a single order's lifecycle. `status` values
include: `OPEN`, `FILLED`, `CANCELED`, `TRIGGERED`, `ORACLE_REJECTED`,
`REDUCE_ONLY_CANCELED` (cancelled because the position it would have reduced
no longer exists), `SIBLING_FILLED_CANCELED` (cancelled because its paired
TP or SL filled first).

### Trade (fill) history — `GET /v1/perps/trade-history`

Returns individual fills.

```bash
python3 {baseDir}/scripts/valr_request.py GET "/v1/perps/trade-history?pair=BTCUSDC&limit=20"
```

**Response:**

```json
[
  {
    "orderId": 59305201432,
    "pair": "BTCUSDC",
    "side": "BUY",
    "price": "81187",
    "quantity": "0.0003",
    "fee": "0.024355",
    "realisedPnl": "0",
    "isLiquidation": false,
    "filledAt": 1788528337039
  }
]
```

| Field | Type | Description |
|---|---|---|
| `orderId` | number | The order this fill belongs to |
| `pair` | string | Pair symbol |
| `side` | string | `BUY` or `SELL` |
| `price` | string (decimal) | Fill price |
| `quantity` | string (decimal) | Fill quantity, base asset |
| `fee` | string (decimal) | Fee charged on this fill |
| `realisedPnl` | string (decimal) | **Gross** realised PnL on this fill — subtract fees and funding for net. `0` for fills that open or increase a position |
| `isLiquidation` | boolean | `true` if this fill was a forced liquidation |
| `filledAt` | number | Unix epoch milliseconds |

**Group by `orderId`** to aggregate multiple partial fills of a single order.

### Funding history — `GET /v1/perps/funding-history`

Returns funding charged or received on your positions. **Funding settles
hourly**, matching Perpetual Futures.

```bash
python3 {baseDir}/scripts/valr_request.py GET "/v1/perps/funding-history?pair=BTCUSDC&limit=20"
```

**Response:**

```json
[
  {
    "pair": "BTCUSDC",
    "fundingRate": "0.0000125",
    "fundingAmount": "-0.000298",
    "paidAt": 1788764400198
  }
]
```

| Field | Type | Description |
|---|---|---|
| `pair` | string | Pair symbol |
| `fundingRate` | string (decimal) | The funding rate applied at this settlement |
| `fundingAmount` | string (decimal) | Amount paid or received. **Positive = received, negative = paid** |
| `paidAt` | number | Unix epoch milliseconds |

Same sign convention as Perpetual Futures: the sign of `fundingAmount` is the
definitive indicator of direction — do not derive it from `fundingRate`
alone.

### Margin movements — `GET /v1/account/transactionhistory`

Margin moving between the main account's USDC balance and a position is not
in any of the perps history endpoints. It is recorded in the account ledger
(see `{baseDir}/references/history.md`) under transaction type
`SIMPLE_FUTURES_MARGIN_TRANSFER`:

```bash
python3 {baseDir}/scripts/valr_request.py GET "/v1/account/transactionhistory?transactionTypes=SIMPLE_FUTURES_MARGIN_TRANSFER"
```

`additionalInfo.additional` is a JSON-encoded string; parse it to read the
`subType`:

| `subType` | Direction | Meaning |
|---|---|---|
| `OPEN_TRADE` | Debit | The full `amount` committed by `POST /v1/perps/orders/simple`, whether it opens a position or increases one |
| `EXCESS_MOVED` | Credit | The order's `amountToReturn`, credited back after the order response returns. Only appears when `amountToReturn` is non-zero |
| `TOP_UP` | Debit | Margin added by `POST /v1/perps/positions/margin/increase` |
| `CLOSE_TRADE` | Credit | The `amountWithdrawn` from `POST /v1/perps/positions/reduce`, for both partial reduces and full closes |

Amounts are in USDC. Do not assume this is the complete set of `subType`
values — treat an unrecognised one as a margin movement of unknown cause.

## Insufficient liquidity (-12)

`POST /v1/perps/orders/simple` and `POST /v1/perps/positions/reduce` can
return:

```json
{"code":-12,"message":"Insufficient liquidity for order"}
```

This indicates the order could not be executed under current market conditions.
When this occurs, check `GET /v1/perps/orders/history` for a more specific
rejection status on the order (e.g. `ORACLE_REJECTED`).

A `-12` error does not mean the request was malformed. If retrying, check
`GET /v1/perps/positions` first to confirm whether any position was opened or
changed before submitting another order. Never blind-retry order placement.

## Error Reference

| Code | Meaning |
|---|---|
| `-11268` | Missing `X-VALR-API-KEY` header — every `/v1/perps/*` endpoint requires authentication |
| `-14` | Terms and conditions not yet accepted — see Terms Acceptance. Checked before field-level validation, so it takes priority over other errors a request might also have |
| `-1` | Generic validation error — invalid pair, `startTime` after `endTime`, leverage out of range, leverage mismatch on an increase, wrong-side TP/SL, opposite-side order against an open position, missing required field, oversized reduce quantity, minimum margin amount not met, invalid price tick, etc. Check `message` for detail |
| `-2` | Insufficient balance — the spot balance in the funding currency is too low to cover the requested margin |
| `-3` | Position not found — `reduce` or `margin/increase` called with no open position on the given pair |
| `-8` | Amount or notional below minimum — on order placement, `amount × leverage` is below `minNotional`; on a partial `reduce`, the *closed portion's* notional is below `minNotional` (the remaining position is not subject to this check, and a full close is exempt entirely) |
| `-11` | Order not found — `tp-sl/modify` called with an `orderId` that isn't currently resting |
| `-12` | Insufficient liquidity for order — see "Insufficient liquidity (-12)" above before retrying |
| `-13` | Risk limit exceeded — `margin/increase` would push the position's total margin over the pair's `riskLimit` from `GET /v1/perps/pairs`. Rejected in full, not partially filled up to the cap |
| `503` | Venue is read-only — check `GET /v1/perps/status` |
