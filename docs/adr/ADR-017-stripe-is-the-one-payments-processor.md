# ADR-017: Stripe is the one payments processor for every OCR product, and only the paying side ever pays

> **Needs human review: edits `docs/adr/` (adds ADR-017 and one row in `docs/adr/README.md`).**
>
> Claims this PR adds, for the reviewer to check each against its evidence:
>
> 1. Matt chose Stripe as the one payments tool for the whole OCR line on 4 Dec 2026, by decision card `cmsg_01Mckjt4gq4cVKYEJcWE1uymACvViEjphgUNhST5a7fom6` (option "Yes, Stripe everywhere"), asked in thread `cmsg_01Mckjt4gq4cVKYEJcWE1uymHzkh5ySg1eTUVBRPrFGVeU`.
> 2. OSE already uses Stripe Payment Links plus Wave invoices for sponsors (OSE-743): ourSharedEvents `workers/oursharedevents/docs/ops/stripe-setup-guide.md` and `sponsor-payment-runbook.md`.
> 3. Stripe is **not** a merchant of record. OurCommunityRituals LLC is the seller and owns any sales tax. The OSE setup guide's line "Stripe is the merchant-of-record path" (section 1) is drift, to be fixed in an OSE PR. (Decision 7.)
> 4. Subscription billing code, when it is built, lives in ourAirwaves, which owns the business account and the "owner (billing)" role (`docs/proposals/PROPOSAL_ourAirwaves-self-serve.md`, line 35). (Decision 4.)
> 5. No new data edge: Stripe is an outside operator, not an OCR product. (Decision 8.)
> 6. Matt, 4 Dec 2026: he does not want attendees paying through OCR, but event managers may run paying events, such as a local MMA night or a band (`cmsg_01Mckjt4gq4cVKYEJcWE1uym4QujXwer5zxCafjJq1FSZq`, then "perfect", `cmsg_01Mckjt4gq4cVKYEJcWE1uymRS3V4HKHPBDbfH92zVrYeq`). Recorded as organizer-owned ticketing, link out only. OSE already shows an event's own price as display only (`workers/oursharedevents/src/lib/event-price.ts`) and has a `tickets` link type (`src/lib/what-url-types.ts`, line 21). (Decision 3.)

**Status:** Proposed
**Date:** 2026-12-04
**Deciders:** Matt (Stripe for the whole line, decision card above, 4 Dec 2026)
**Scope:** Fleet-wide
**Enforced-by:** none - proposed; no new code. The existing OSE guards for the sponsor path are named under Implementation Notes.

## Context

Matt asked which tool in the "Sell and get paid" connector list fits OCR's infrastructure, and whether payments should be one shared solution (4 Dec 2026). The list held Stripe, Paddle, Shopify, PayPal, Mercado Pago, Adyen, Chargebee, GoCardless, Kustom, Lexware, Lightspeed, Mollie, PrestaShop, Ramp, Sevdesk, Wave, Wix, WooCommerce, Xero and Zoho Books.

What already exists:

- **OSE (OSE-743).** Sponsors pay by Stripe Payment Links made in the Stripe dashboard. Wave issues the invoice. No processor code is in OSE `src/` (brain invariant 6, inert monetization, enforced by `tests/e2e/0-architecture/monetization-inert.invariant.spec.ts`). Money buys frequency-share and report depth only, never size, slot, position or local status (brain invariant 25). Each link carries `brand_id` metadata, the only field that binds money to a tenant (brain invariant 9). Guard: `workers/oursharedevents/tests/ops/payment-links-guard.spec.ts`.
- **ourAirwaves.** The self-serve proposal gives each business one account, with an owner role that holds billing, and lists the billing provider as an open decision (ourAirwaves `CLAUDE.md`, Open decisions).
- **Product rules.** Anonymous attendees never have an account and never pay (OA proposal D7). Pricing is flat monthly, never per scan. Tiers never gate security, privacy or the under-5 floor. No public page makes a visitor's browser contact an outside host, except the Fastly OHTTP relay (Matt's 3 Dec 2026 ruling, recorded in ADR-016, which is still Proposed).

## Decision

1. **Stripe is the one payments processor** for every OCR product. A second processor needs a new ADR.
2. **Only the paying side pays:** hosts, sponsors, anchors, enterprise clients, franchise operators and consulting clients. Anonymous attendees never pay and never see a payment page. Named profiles on ourWKRP pay only through ourAirwaves (D7).
3. **Paying events: organizer-owned ticketing, link out only.** An event manager may run a paying event (a local MMA night, a band). The organizer sells tickets through their own account or ticketing tool. The event page shows the price as display only and links out to the organizer's page. OCR takes no cut, holds no ticket money, and never sees who bought a ticket. Handling ticket money for organizers (for example with Stripe Connect) would make OCR a marketplace; it is an open question for the lawyer, not a plan, and needs a new ADR.
4. **Where the code lives.** Subscription billing (the flat monthly plans) is built in **ourAirwaves**, because it owns the business account. Products learn a brand's paid limits from ourAirwaves through the decided edges E11 and E12, never from Stripe directly. No billing code goes into the spine repo (ourCommunityRituals), which holds the shared design system. This ADR in OCR-docs is the shared rule.
5. **Hosted pages only.** Money is collected on Stripe-hosted pages (Payment Links, Checkout, the customer portal, hosted invoices). No Stripe script loads on any OCR page, so no visitor's browser contacts Stripe from our pages, and card data never enters OCR systems (PCI SAQ-A).
6. **Per product, today:**

   | Product | Who pays, for what | How |
   |---|---|---|
   | ourSharedEvents | Sponsors, for rotation frequency and report depth | Payment Links + Wave invoice (OSE-743); inert in `src/`. Paying events link out to the organizer's own ticketing (decision 3) |
   | ourAirwaves | Businesses, flat monthly plans | Stripe subscriptions, when OA is hosted |
   | ourWKRP | Named profiles on a paid tier | Through ourAirwaves only |
   | ourSharedMagnets | Franchise and corridor operators | Stripe-paid invoices |
   | ourSharedPulse | Consulting clients | Stripe-paid invoices |
   | ourSharedGames | No one, for now | League fees between players and leagues would move money between third parties; not built without a lawyer's opinion |
   | ourSharedRecords | No one | None |
   | ourEventRings | No one | Never receives payment data |

7. **OCR LLC is the merchant of record.** With Stripe, OurCommunityRituals LLC is the seller. Sales tax and how a sale is described are OCR's, and go to the lawyer before the first live charge.
8. **No new data edge.** Stripe is an outside operator, not a product, so it is not a row in `data-edges.yaml`. It belongs in the outside-hosts register proposed in ADR-016 decision 7, with what it sees (the paying customer's billing details, never attendee data).
9. **Bookkeeping and spending are separate.** Wave keeps the books for now (OSE runbook); the finance seat may move to another ledger without changing this ADR. Company card spending (for example Ramp) is a separate decision.

## Alternatives Considered

### Alternative A: Paddle

Paddle is a merchant of record: it sells to the customer itself and collects and pays sales tax.

**Rejected because:** it costs more per sale (about 5% + 50¢, against Stripe's 2.9% + 30¢ on US cards), it accepts software sales only, so sponsor placements at local events may not qualify, and OSE has already built its sponsor path on Stripe. It stays the runner-up if sales tax across many places becomes the main burden.

### Alternative B: A store platform (Shopify, Wix, WooCommerce, PrestaShop, Lightspeed)

**Rejected because:** these sell products from a store. OCR sells flat monthly plans and sponsorships, and each would add another outside company that sees customer data.

### Alternative C: A regional or enterprise processor (Mercado Pago, Mollie, Kustom, GoCardless, Adyen)

**Rejected because:** they are built mainly for Latin America or Europe, or for large companies with volume minimums. OCR's first customers are in the Chicago area.

### Alternative D: A billing layer on top (Chargebee)

**Rejected because:** Stripe's own subscriptions cover flat monthly plans. Revisit only if billing rules outgrow them.

### Alternative E: One processor per product

**Rejected because:** each product would carry its own keys, rules and reconciliation, and a business that is both a sponsor and a host would get two bills.

## Consequences

### Positive

- One processor, one set of keys and one reconciliation for the whole line.
- The sponsor path already written for OSE carries over unchanged.
- Hosted pages keep card data and payment scripts off every OCR page.

### Negative

- OCR owns sales tax as the seller (decision 7). That needs a lawyer or accountant before the first live charge.
- ourAirwaves must be hosted before businesses can subscribe themselves; until then, plans are sold by invoice.

### Neutral

- Stripe's Claude connector is a separate thing: it would let Claude read Stripe for the finance seat. Connecting it is not part of this ADR.

## Implementation Notes

- Affected repos: ourSharedEvents (no change beyond fixing the merchant-of-record line in `stripe-setup-guide.md`), ourAirwaves (billing, when built).
- Existing guards: OSE `tests/e2e/0-architecture/monetization-inert.invariant.spec.ts`, `workers/oursharedevents/tests/ops/payment-links-guard.spec.ts`.
- Nothing is signed up for, connected or configured by this ADR.

## References

- OSE-743 (sponsor payment, P0); OSE `docs/positioning/PRICING-PLAN.md`
- `docs/proposals/PROPOSAL_ourAirwaves-self-serve.md` (D1, D6, D7)
- ADR-016 (outside hosts; outside-hosts register)
- Fee figures: [Flavio Copes, Stripe vs Paddle](https://flaviocopes.com/payment-providers/stripe-vs-paddle/), [Freemius, Paddle vs Stripe](https://freemius.com/blog/paddle-vs-stripe/), read 4 Dec 2026

## Revisit Criteria

- If OCR sells into many tax jurisdictions and sales tax becomes the main cost, compare Paddle again.
- If OCR ever collects money on behalf of others (league fees, ticketing for hosts), that is a marketplace and needs a new ADR and a lawyer's opinion first.
