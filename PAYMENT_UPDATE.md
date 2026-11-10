# Daksora payment update

The same fixed 10% share now applies to resort bookings and approved travel packages.
The share is included in the discounted final price; it is not an extra fee.

| Plan on INR 7,000 | Paid online | Due directly to provider | Daksora share | Daksora settlement |
| --- | ---: | ---: | ---: | ---: |
| 10% advance | 700 | 6,300 | 700 | 0 |
| Full payment | 7,000 | 0 | 700 | 6,300 |

Amounts use Decimal with half-up rounding to paise. The provider share is final
amount minus the rounded platform share so the two shares always sum exactly.
No new statutory tax rate is invented. Existing package allowances remain estimates;
providers approve the actual final quote including applicable inclusions/fees.

## Customer flow

Booking form → summary → billing details → payment choice → Razorpay Checkout →
server verification → confirmation → PDF receipt. Billing includes name, email,
phone, address, city, state, PIN/postal code, country and optional GST number.
Billing and commercial terms become snapshots when an order is created.

Advance Paid confirms the booking and labels the 90% as Due at Resort or Due to
Provider. Paid in Full sets the customer/provider balance to zero. The website
and Flutter show payment history, gateway references, payment date and receipt
links. The original stay endpoints remain available.

## Shared backend

- `finance_service.py` owns calculations, order creation, verification, history,
  refund reconciliation and settlement recording.
- `PaymentAccount` belongs to exactly one existing Booking or PackageEnquiry.
  It stores the approved commercial snapshot; existing app and migration identities
  remain `resorts` and `Daksora_resort`.
- `PaymentOrder` locks the selected plan and billing snapshot. Retries reuse the
  same stored order. A paid booking cannot start another online payment.
- `PaymentTransaction` preserves individual provider payment IDs and attempts.
  An append-only PaymentEvent history records capture, refund and settlement changes.
- Signature checks use the stored order and server-only secret. A fresh provider
  fetch must confirm the expected captured INR amount. Browser flags never confirm
  a payment. Authenticated, HMAC-validated webhooks and explicit reconciliation
  recover interrupted browser sessions.
- Payment status and booking status remain separate. Ledger records are read-only
  in Django admin; finance actions are staff-only POSTs with CSRF protection.
- PartnerSettlement records the 90% payable for full payments. Actual external
  transfers are separate; staff records the completed transfer reference and date.
- Financial model relationships use PROTECT to retain payment history.

## Package and guide setup

The existing state routes, eight-stop itineraries, cost calculator, guide languages,
selected guiding days and quote requests are preserved. A provider user is assigned
on TravelPackage. The provider/staff approves a fixed quote with a real active guide
when guiding was requested. Sample guides cannot approve a payable guided package.
Once approved, the customer opens checkout from their package request. The original
planning estimate and itinerary remain available beside the approved amount.

## Cancellation compatibility

The current project policy remains: staff reviews cancellation; the online amount
is eligible for refund within 24 hours of payment. Advance refunds return the
captured 10%, full-payment refunds return the captured 100%. A direct provider
balance is never an online Daksora refund. A cancellation places unsettled partner
funds on hold. Completed refunds cancel the settlement and clear direct collection.

Refund creation is reserved before the gateway call. Unknown responses are not
retried as new refunds; existing refunds are fetched by ID or receipt. A pending
provider refund stays pending until processed. A previously recorded partner
settlement blocks automatic refund approval and needs finance reconciliation.

Historical booking amounts are preserved, not recalculated retroactively. Legacy
full-payment settlements start on hold to avoid paying a provider twice. Inventory
conflicts after a captured payment are retained as manual review transactions,
never silently discarded or marked confirmed. Such exceptions, external refunds
and historical payouts require operator reconciliation; there is no automatic
Razorpay Route payout integration in this source release.

## Endpoints

| Purpose | Path |
| --- | --- |
| Customer payment history | `/payments/` |
| Summary, billing, payment, receipt | `/payments/<id>/summary/`, `/billing/`, `/pay/`, `/receipt/` |
| Provider bookings and package quotes | `/manager/payments/` |
| Staff finance and settlement records | `/admin-finance/` |
| Gateway webhook | `/payments/razorpay/webhook/` |
| Authenticated mobile history | `GET /api/payments/?page=1` |
| Authenticated booking payment detail/actions | `GET/POST /api/payments/<id>/` |

POST actions on the payment API are billing, start, verify, reconcile and cancel.
Financial totals, identities and status fields supplied by clients are ignored.
Responses include INR decimal strings, direct-provider labels, transaction history
and short-lived signed checkout/receipt links. Checkout links should be refreshed
before opening them. Do not store them in analytics or logs.

Flutter keeps the existing external secure checkout approach. It adds payment
history, direct-provider balances, receipt links and provider-approved package
checkout. It never collects card data or decides whether payment succeeded.

## Apply this update

Follow `RUN_DAKSORA_POWERSHELL.txt`. Migration `0025_unified_daksora_payments` is
included. Preserve your current database, media and .env during an upgrade.
Read `TESTING.md` for the checks performed and limits. Run a real Razorpay Test Mode
transaction with your own keys before accepting live payments.

Integration references checked during implementation:
- https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps/
- https://razorpay.com/docs/webhooks/validate-test/
- https://razorpay.com/docs/api/refunds/create-normal/
