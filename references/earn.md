# Earn

Source: [VALR API docs](https://docs.valr.com/), **Earn**. These endpoints
require authentication; managing Earn positions requires **Trade** permission.

## Staking (Steady Returns) and DeFi Lending (On-Chain Earn)

Use `earnType=STAKE` for staking and `earnType=LEND` for DeFi Lending. Include
it explicitly in the query or JSON body. `LEND` here means supplying funds
to DeFi, separate from Variable Earn loan offers.

| Task | Method and path |
|---|---|
| Current rates and supported assets | `GET /v1/staking/rates?earnType=STAKE` |
| Current locked balances | `GET /v1/staking/balances?earnType=STAKE` |
| Balances across accounts | `GET /v1/staking/balances/all?earnType=STAKE` |
| Reward credits | `GET /v1/staking/rewards?currencySymbol=SOL&skip=0&limit=100&earnType=STAKE` |
| Lock/unlock history | `GET /v1/staking/history?currencySymbol=SOL&skip=0&limit=100&earnType=STAKE` |
| Lock funds | `POST /v1/staking/stake` |
| Unlock funds | `POST /v1/staking/un-stake` |

Both writes take `{"currencySymbol":"SOL","amount":"0.1","earnType":"STAKE"}`.
Fetch current rates and balances first and use the requested account and product.
Each lock adds to the existing amount. Unlocking returns funds to the available
balance and can be delayed by liquidity. Check history before retrying a write
with an unknown outcome.

## Lending (Variable Earn)

The loan auction matches lenders and borrowers hourly. A new offer does not
reduce available funds until a borrower uses it. An unlock can execute
immediately on unused funds; funds in use may have to wait for a later auction.
Report rates with their time basis: the offer's `hourlyRate` is an hourly
percentage, separate from staking APR.

| Task | Method and path |
|---|---|
| Supported assets and offer rate/amount limits (public) | `GET /v1/public/loans/info` |
| Current and estimated auction rates | `GET /v1/loans/rates` |
| Historical auction rates and utilisation | `GET /v1/loans/rates/history?currencySymbol=ZAR` |
| Average hourly rates | `GET /v1/loans/rates/history/average` |
| View open offers and used amounts | `GET /v1/loans/open` |
| View interest credited | `GET /v1/loans/credit-history?currencySymbol=USDC` |
| View offer updates | `GET /v1/loans/update-history?currencySymbol=USDC` |
| Create an offer | `POST /v1/loans` |
| Increase an offer by an additional amount | `PUT /v1/loans/increase` |
| Change an offer's minimum rate | `PUT /v1/loans/rate` |
| Request an unlock | `PUT /v1/loans/unlock` |
| Cancel a pending unlock | `DELETE /v1/loans/unlock` |

Average rates can include borrower rates with `includeBorrowRates=true` and
assets excluded from Simple Borrow (such as ZAR) with
`addBorrowExcludedCurrencies=true`.

| Write | Example JSON body |
|---|---|
| Create | `{"currencySymbol":"USDC","hourlyRate":"0.00001255","amount":"100"}` |
| Increase | `{"currencySymbol":"USDC","loanId":"12345","increaseLoanAmountBy":"20"}` |
| Change rate | `{"currencySymbol":"USDC","loanId":"12345","hourlyRate":"0.0000126"}` |
| Unlock | `{"currencySymbol":"USDC","loanId":"12345","unlockAmount":"50"}` |
| Cancel unlock | `{"currencySymbol":"USDC","loanId":"12345"}` |

Use the `loanId` from open loans. `increaseLoanAmountBy` is a delta, not the
new total. Borrower-side interest debits are covered under
[Margin → Borrowing](margin.md#borrowing).
