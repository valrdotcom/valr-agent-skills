# Brokerage

Source: [VALR API docs](https://docs.valr.com/), **Brokerage Instructions** and
**Perps Brokerage**. Both are authenticated and use `valr_request.py`.

## Spot brokerage instructions

Spot brokerage places a Simple Buy/Sell order or a two-leg swap, then transfers
the brokerage fee to a separate account. Quoting and placement require **Trade**
and **Internal Transfer** permissions.

| Task | Request |
|---|---|
| Estimate a trade and its fees | `POST /v2/brokerage/quote` |
| Place the trade | `POST /v2/brokerage` |
| List instructions | `GET /v2/brokerage/history?skip=0&limit=100` |
| Look up an instruction by the trade's order ID | `GET /v2/brokerage/history/{orderId}` |

The quote and placement use the same body shape:

```json
{"payAmount":"100","payCurrency":"ZAR","receiveCurrency":"XRP","feeRate":"0.01","feeCurrency":"XRP","feeAccountId":0,"customerOrderId":"brokerage-order-01"}
```

- `payAmount` includes both trading and brokerage fees. `feeRate` is a fraction;
  `0.01` is 1%. `feeCurrency` must match `payCurrency` or `receiveCurrency`. A
  pay-currency fee is taken before execution; a receive-currency fee is taken
  from the proceeds.
- `feeAccountId` is optional and defaults to `0` (the broker's primary account).
  The fee account must differ from the trading account. `customerOrderId` is
  optional and supports up to 50 alphanumeric characters.
- A primary key can use `--subaccount-id` to target the trading subaccount. For
  history across accounts, use the primary account without impersonation and
  pass `includeSubAccounts=true` (capital `A`).
- The quote is indicative. After placement, use the returned `orderId` to check
  execution and fee settlement. Reconcile `status`, `feeAmount`, `transferId`,
  and the trading fees of each applicable leg separately.

## Perps Brokerage (partner subaccounts)

Use this section only for a partner's brokered Simple Perps on behalf of an
end user. Target the registered customer subaccount; when using a primary key,
pass `--subaccount-id` for that customer. For direct Simple Perps on the
primary account, see [Simple Perps](perps.md).

| Task | Request |
|---|---|
| Register a subaccount or update its fee terms | `PUT /v1/perps/brokerage/registration` |
| Read registration | `GET /v1/perps/brokerage/registration` |
| Deregister the subaccount | `DELETE /v1/perps/brokerage/registration` |
| List instructions, newest first | `GET /v1/perps/brokerage/instructions` |
| Look up one instruction | `GET /v1/perps/brokerage/instructions/{instructionId}` |
| Open or increase a position | `POST /v1/perps/brokerage/orders` |
| Reduce or close a position | `POST /v1/perps/brokerage/positions/reduce` |

### Registration and fees

Send `{"feeRate":"0.001","feeAccountId":0}` to register. The fee rate must
be positive, at most `0.001` (0.1%), and use at most six decimal places.
`feeAccountId` is an integer; `0` means the broker's primary account.
Any other ID must belong to the broker and differ from the trading subaccount.
The fee is based on filled notional. A successful registration lookup with an
empty body means the subaccount is unregistered.

### Trade and reconcile

1. Verify the customer account and registration. Look up the pair and current
   limits via `GET /v1/perps/pairs` in the broker's primary-account scope.
2. To open, send a body such as
   `{"pair":"BTCUSDC","side":"BUY","amount":"20","leverage":5,"payCurrencySymbol":"USDC"}`.
   `BUY` opens a long; `SELL` opens a short. On an increase, omit `leverage`,
   `takeProfitPrice`, and `stopLossPrice`. On an open, TP/SL prices are optional
   decimal strings and apply to the entire position. `amount` is always in USDC
   even if `payCurrencySymbol` selects another funding asset.
3. To reduce, send `{"pair":"BTCUSDC","quantity":"0.0001"}`. `quantity` is in
   the base asset. Omit it only for a full close.
4. Reconcile the returned `instructionId` and `feeCharged` with the instruction
   record. The list accepts `pair`, epoch-millisecond `startTime` and `endTime`,
   and `limit` (up to 100). A primary account can query across its subaccounts
   with `includeSubaccounts=true` (lowercase `a`).

Treat a missing response after submission as an unknown outcome. Check
instructions before retrying a trade or reduction.
