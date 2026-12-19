# Fiat Wallet

Source: [VALR API docs](https://docs.valr.com/), **Wallets → Fiat**. Use
`valr_request.py` for these authenticated requests.

## Bank accounts and deposit references

| Task | Request |
|---|---|
| List supported banks for a fiat currency | `GET /v1/wallet/fiat/{currencyCode}/banks` |
| List linked bank accounts | `GET /v1/wallet/fiat/{currencyCode}/accounts` |
| Inspect a linked bank account | `GET /v1/wallet/fiat/{currencyCode}/accounts/{id}` |
| Link a bank account | `POST /v1/wallet/fiat/{currencyCode}/accounts` |
| Remove a linked bank account | `DELETE /v1/wallet/fiat/{currencyCode}/accounts/{id}` |
| Get the account's fiat deposit reference | `GET /v1/wallet/fiat/{currencyCode}/deposit/reference` |
| List assets eligible for auto-buy with that fiat currency | `GET /v1/wallet/fiat/{currencyCode}/auto-buy` |
| Get a reference that automatically buys an asset on deposit | `GET /v1/wallet/fiat/{currencyCode}/deposit/reference/{buyCurrencySymbol}` |

Linking requires the **Link Bank Account** permission. Send `bank` (the
identifier from the banks endpoint), `accountHolder`, `accountNumber`,
`branchCode`, `accountType`, and `country` (ISO 3166-1 alpha-2). Keep account
and branch numbers as strings to preserve leading zeros. For sensitive JSON,
use `--body-stdin` with a user-controlled source.

A regular deposit reference credits the fiat balance. An auto-buy reference
instructs VALR to buy `buyCurrencySymbol` with the deposited fiat. Fetch the
reference for the intended primary account or subaccount and the requested
deposit behavior.

## ZAR withdrawals

| Task | Request |
|---|---|
| Create a withdrawal to a linked bank account | `POST /v1/wallet/fiat/ZAR/withdraw` |
| List withdrawals | `GET /v1/wallet/fiat/ZAR/withdrawals?status=PAID&limit=50&offset=0` |
| Inspect a withdrawal | `GET /v1/wallet/fiat/ZAR/withdrawals/{id}` |

Creation requires **Withdraw** permission. Look up the linked bank account,
then submit `linkedBankAccountId` and a decimal-string `amount`.
Optional booleans `fast` and `allowBorrow` both default to `false`. Fast
withdrawals can carry higher fees. Borrowing may incur fees and interest and
requires an eligible margin-enabled subaccount; use it only when explicitly
requested. Check the account, amount, destination, speed and borrowing choice
before submitting.

The list is newest first and paginated. Use `limit`, `offset` and the returned
`total`; omit `status` to list all statuses. `PAID` is complete, `PROCESSING`
is in transit, and `REVERSED` means the funds were returned. For `FAILED` or
`REVERSED`, report `failureReasonDescription`, `failureReasonAction`, and
`failureRetryable` when supplied. Detail can also include the charged fee and
the principal and fee returned. If submission times out, check the list before
considering another withdrawal.

## USD and EUR virtual accounts

Virtual accounts accept USD (SWIFT or wire) and EUR (SCT, SCT Instant, SWIFT
or TARGET). Deposits settle as USDC or EURC. The API key needs **Link Bank
Account** permission for these endpoints.

| Task | Request |
|---|---|
| Onboard a virtual account (no body) | `POST /v1/fiat/virtual-account/onboarding/{currency}` |
| Get account details | `GET /v1/fiat/virtual-account/details?currency=USD` |
| List virtual account transactions | `GET /v1/fiat/virtual-account/transactions?currency=USD` |

Onboarding requires profile information and a residential address for
individuals, or company details and a registered address for businesses.
The details lookup requires at least one of `currency` or `reference`.
Banking details can be null until provisioned. Once active, use the returned
`bankingDetails.paymentReference` exactly; a deposit with a wrong reference
credits the primary account. Deposits must come from a bank account in the
customer's name. Transaction history reports `status`, `amount`, `fee`,
`totalAmount`, and the external `transactionReference`.
