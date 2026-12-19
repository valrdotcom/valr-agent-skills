# Bundles

Source: [VALR API docs](https://docs.valr.com/), **Bundles**. These are
authenticated primary-market operations. For orders on a bundle's exchange
pair, use [Trading](trading.md).

| Task | Request |
|---|---|
| Get available bundles and current market details | `GET /v1/bundles/all` |
| Buy a bundle | `POST /v1/bundles/buy` |
| Sell a bundle | `POST /v1/bundles/sell` |
| List bundle transactions | `GET /v1/bundles/transactions?bundleSymbol=VALR3&skip=0&limit=100` |

Use each bundle's live `referenceCurrency` for both buy payment and sale
proceeds. The following bodies use VALR3 as an example:

```json
{"bundleSymbol":"VALR3","amount":"3","payCurrency":"USDT"}
```

```json
{"bundleSymbol":"VALR3","amount":"1","receiveCurrency":"USDT"}
```

Use the live `minInReference` and `maxInReference` limits. The documented sell
example sends `"amount":"1"` and reports a debit of `0.01 VALR3` and proceeds
of `0.97015723 USDT`. That example indicates a reference-currency amount,
rather than a count of bundle units. Check the actual `payAmount`,
`payCurrency`, `receiveAmount`, and `receiveCurrency` returned. If the user
specifies exact bundle units, confirm the API amount before submitting.
Check transaction history by bundle symbol before retrying a submission with
an unknown outcome.
