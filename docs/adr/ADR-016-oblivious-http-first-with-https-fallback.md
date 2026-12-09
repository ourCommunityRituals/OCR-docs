# ADR-016: Anonymous calls use Oblivious HTTP when it works, and fall back to HTTPS without the visitor noticing

> **Needs human review: amends `docs/adr/ADR-016` after a CCR assessment (9 Dec 2026).**
>
> What the amendment changes, for the reviewer to check each against the code it names:
>
> 1. Decision 2 no longer lists check-in or the QR scan as covered. Check-in reads and sets the `ose_anon` cookie and has no replay protection (`workers/oursharedevents/src/handlers/forms.ts` lines 449-482, `total_count = total_count + 1`), and `/q` is a first page load. Phase 1 covers only the map and events reads. The vote call stays on HTTPS too: its pass is minted at `/q` over plain HTTPS from the `ose_anon` cookie and carries a per-voter key `k` (`lib/vote-pass.ts`), so a vote over OHTTP would still be matchable to the IP seen at `/q`, by the same operator that runs the gateway.
> 2. Decision 3 now applies to writes only once a route moves onto OHTTP. No write is in phase 1. A check-in, register or vote key needs a credential issued over OHTTP itself and, for check-in and register, a dedupe store that does not exist; both belong to the later ADR.
> 3. Decision 6 now says plainly what the limiters do with no IP: the edge limiter applies no limit, and the read limiter, with no `CF-Connecting-IP`, falls back to a client-set `X-Forwarded-For` or one shared bucket (`lib/edge-rate-limit.ts` lines 97-104, `lib/public-read-limit.ts` lines 85-88). Every file that reads the IP header is listed as drift in Context. No OHTTP route turns on until a limiter design is written down.
> 4. Context states OSE invariant 3 in its own words and flags the gap: `AGENTS.md` says no `CF-IP*` header is read, and the IP header is read in seven files (listed in Context), as a rate-limit key that is never stored. The OSE wording is a drift item for OSE, not changed here.
> 5. The register is described as existing (brain PR 225), and counters now cite brain invariant #7.
>
> Claims in the original proposal (3 Dec 2026) are unchanged: Matt's ask and reading (`cmsg_01Mckjt4gq4cVKYEJcWE1uym8wSqdF8hzEGGXYrBZZdXRe`, `cmsg_01Mckjt4gq4cVKYEJcWE1uym8rwgYwPiCLMwEqrGcBHSvW`), the relay exception and Fastly as operator (`cmsg_01Mckjt4gq4cVKYEJcWE1uym8EeE4zMSHAwgZveDyAygRb`, confirmed `cmsg_01Mckjt4gq4cVKYEJcWE1uymBStcfkZhGutpHyau5peHMM`), and the iPhone Safari requirement (`cmsg_01Mckjt4gq4cVKYEJcWE1uymS8Hkn1krPUkn6cTU7MgeZB`). Cite this record as `OCR-docs ADR-016`: OSE has its own ADR-016 (api-v2 contract).

**Status:** Proposed
**Date:** 2026-12-03
**Deciders:** Matt (the ask, the reading, the relay exception and Fastly as operator, all 3 Dec 2026, message ids above)
**Scope:** Fleet-wide (OSE first; OSM and any other anonymous surface follow)
**Enforced-by:** none - proposed; nothing is built. Enforcement is named under Implementation Notes and added with the OSE code.

## Context

OSE's anonymous side promises "place, not person": it never reads request geo or IP for what it stores, and no `CF-IP*` header is read (OSE `AGENTS.md` invariant 3, in its own words), and it keeps no invocation logs (`invocation_logs = false` in `workers/oursharedevents/wrangler.toml`). That is a promise about what OSE does with the IP. The IP still reaches OSE's edge, and today the read and edge limiters do read `CF-Connecting-IP` as a rate-limit key (never stored), which the wording of invariant 3 does not allow for. That gap is OSE drift to fix in OSE, and decision 6 depends on it. The header is read in seven files: `lib/edge-rate-limit.ts`, `lib/public-read-limit.ts`, `lib/rate-limit.ts` (with an `X-Forwarded-For` fallback, used by many routes and by the sponsor-impression beacon), `handlers/forms.ts`, `handlers/pages.ts`, `handlers/shared-report-read.ts` and `router.ts` (method: `grep -rlE "CF-Connecting-IP|X-Forwarded-For" workers/oursharedevents/src`).

Oblivious HTTP (RFC 9458) splits a request in two. The browser encrypts the request to a **gateway** key and sends it through a **relay**. The relay sees the visitor's IP but not the request. The gateway sees the request but not the IP. The split holds only if the relay and the gateway are run by different operators who do not share logs.

What exists today (looked up 3 Dec 2026):

- Cloudflare announced a self-serve OHTTP gateway in October 2026, as a closed beta and a paid add-on to a zone ([Cloudflare blog](https://blog.cloudflare.com/announcing-cloudflare-ohttp-gateway/)); OSE does not have access yet and the price is not published, and Cloudflare also runs a relay product ([docs](https://developers.cloudflare.com/ohttp-relay)).
- Fastly runs an OHTTP relay as a product ([docs](https://docs.fastly.com/products/oblivious-http-relay)); it is the relay behind Firefox and Chrome features that use OHTTP.
- Browsers do not expose OHTTP to web pages. A page needs a small script that does the encryption (HPKE, through WebCrypto) and sends the result with `fetch`.

OSE runs on Cloudflare, so Cloudflare is the natural gateway, and the relay must be someone else. Matt chose Fastly (3 Dec 2026).

## Decision

1. **Most private first, every time, on every network.** OHTTP is the default. The shim does not remember a fallback: each page load, and each change of network the browser reports, starts again from the top, so a visitor who moves from a network that blocks the relay to one that allows it is back on OHTTP at once. Each anonymous call tries, in order: (a) OHTTP through the chosen relay to the OHTTP gateway in front of OSE; (b) plain HTTPS to OSE, with the post-quantum key agreement Cloudflare says it offers on TLS 1.3 (to be confirmed with a TLS check on staging before it is claimed publicly). If a more private option becomes available later, it goes above (a) by a new ADR.
2. **What OHTTP covers.** The calls a page makes after it loads. Phase 1 is the map and events reads only, because they carry no cookie and no identifier at all. Vote, check-in and register stay on HTTPS (decision 6) until a credential issued over OHTTP exists: the vote pass is minted at `/q` over HTTPS and carries a stable per-voter key, so a vote over OHTTP would still be linkable to the IP seen at `/q`. The QR scan is not covered: `/q` is a first page load. **Phase 1 buys little visitor protection, and this ADR says so.** No page calls the map API; the events list is fetched only by the display, poster and shared-report pages, while the attendee `/events` page is rendered on the server (`router.ts` near line 3800, and `grep -rn "/api/v2/events" workers/oursharedevents/src/templates`). Phase 1 proves the path (shim, pinned key, relay, fallback counters, both browsers) so the attendee calls can follow once a credential issued over OHTTP exists. Until that credential has its own ADR, buying the gateway add-on and the relay agreement protects almost no attendee traffic. A browser's own page load cannot go through OHTTP, so the first load of a page (including the page a QR code opens) is always plain HTTPS to OSE. OHTTP therefore stops what a visitor does on the page (which events, which cells of the map) from arriving at OSE alongside their IP. It does not hide from the edge that some IP opened the page, and because the edge and the gateway are the same operator, this ADR does not claim the two can never be matched up. Encapsulated requests and responses are padded to fixed size buckets so their sizes say less about what they are. A service worker could route later page loads too; that is left for a follow-up because it cannot help a first visit.
3. **Seamless means the visitor never waits on a failed relay.** The shim falls back to HTTPS when the browser lacks what OHTTP needs, when the relay does not answer within a short timeout, or when the relay or gateway returns an error. Reads fall back freely. A write (none in phase 1) falls back to HTTPS only on a failure before anything was sent, such as no browser support; a rejected `fetch` does not prove the request was not delivered. Once a write may have been sent, nothing retries it automatically: the visitor is asked to try again, and that retry goes over OHTTP with the same action key, so the gateway returns the recorded result instead of repeating the write. The vote call carries a pass whose per-voter key is stable for one cookie at one event (`lib/vote-pass.ts`), which is the identifier decision 6 rules out. A route that needs a client-made idempotency key (check-in, register) needs a dedupe store that does not exist today, and is designed in the later ADR that covers those routes; such a key is random per action, never stored with `ose_anon`, and a repeated key never repeats the write.
4. **Never silent.** Every fallback is counted in aggregate by reason (no support, timeout, relay error, gateway error), never with an IP, an id or an event, and every published count follows the under-5 floor. The share of calls on each path is a health signal the Wall watches. A sustained rise in fallbacks is an alert, because a network that blocks the relay can force every visitor onto HTTPS.
5. **The key comes from OSE, not the relay.** The gateway's key configuration is served by OSE from its own origin, inside the page or a same-origin file, and pinned by its key id. The shim never accepts a key configuration from the relay or from a third host. Rotating the key is a normal OSE deploy.
6. **Rate limits and bot checks do not depend on the IP for OHTTP calls.** Behind the gateway, OSE no longer sees the visitor's IP, which is the point. OSE's current read and edge limits key on the IP, so under today's code a call through the gateway has no usable IP: the edge limiter applies no limit when there is no address (`lib/edge-rate-limit.ts` lines 97-104), and the read limiter, with no `CF-Connecting-IP`, takes a client-set `X-Forwarded-For`, then one shared `unknown` bucket (`lib/public-read-limit.ts` lines 85-88), so the result is no limit, a limit a caller can step around, or one limit for everyone. The existing `bucketKey` hook in `public-read-limit.ts` (OSE-1421) is the place a credential-keyed bucket would plug in, once a credential issued over OHTTP exists. The replacements are weaker than a per-person limit and must be named as such: the relay's own per-client limit (a contract term OSE cannot check itself) and per-route and per-event budgets (which let an attacker use up a budget for everyone). No OHTTP route turns on until its limiter design is written down and born-red tested, and until then the flag in decision 8 stays off. Plain HTTPS calls keep today's limits. Calls on the OHTTP path carry no identifier that was first issued over a plain HTTPS response: no call on the OHTTP path sends the `ose_anon` token. The cookie is HttpOnly, so the shim cannot read it anyway, and a cookie set over plain HTTPS would tie the call back to the IP. A route that needs `ose_anon` today stays on HTTPS until a later ADR chooses a credential issued over OHTTP itself. Bot checks (Turnstile, dark today) stay on the HTTPS path only until a privacy-preserving token (Privacy Pass) is chosen by a later ADR.
7. **No new data edge.** The relay carries encrypted requests it cannot read and holds no OCR data. It is an outside operator, not a product, so it is not a row in `data-edges.yaml`. It is instead a named outside host. A small register of outside operators, `ocr-docs-brain/outside-hosts.yaml`, was added in brain PR 225, with Cloudflare and Fastly as its first rows (Stripe followed in PR 228): what each sees, the agreement, and Matt's ruling. It doubles as the processor list the GDPR standard needs.
8. **Off by default until proven.** The shim ships behind a flag that is off on production and on staging until the staging chain shows both paths green: born-red tests for each fallback reason, for the pinned key, and for the limits in decision 6, each run in Chromium and in WebKit (Safari's engine) with iPhone settings, so iPhone Safari is proven on staging, not assumed (Matt, 3 Dec 2026, `cmsg_01Mckjt4gq4cVKYEJcWE1uymS8Hkn1krPUkn6cTU7MgeZB`). It must not change any existing staging test while off.

## Alternatives Considered

### Alternative A: HTTPS only, and promise not to look

Keep today's posture: OSE sees the IP and does not store or read it.

**Rejected because:** Matt asked for the most private protocol now, and a promise not to look is weaker than not being able to look. It stays as the fallback.

### Alternative B: Cloudflare runs both relay and gateway

One vendor, one contract, simplest to run.

**Rejected because:** the same operator would see both the IP and the request, so the split does not hold.

### Alternative C: OCR runs its own relay on another cloud

**Rejected because:** OCR would then see both halves through two machines it controls. The relay has to be someone OCR cannot compel to share logs.

### Alternative D: Route the whole page through a service worker

**Deferred, not rejected:** it helps only from the second visit on, and adds a moving part to every page. Revisit after decision 2 is live.

## Consequences

### Positive

- For the calls that go over OHTTP (phase 1: the map and events reads), the request and the IP no longer arrive together at OSE, so the OSE Worker stores, logs and sees neither pairing in normal running (Cloudflare's edge and gateway are one operator, see Negative).
- The fallback keeps every visitor working on any browser and any network. A write in the rare case where its first try may have reached the gateway asks the visitor to try again instead of switching paths.
- A measured protocol mix tells the team how often visitors get the most private path. Nothing about it is said publicly before the privacy finish line.

### Negative

- A new outside operator (Fastly) who sees visitors' IPs, under contract. Matt allowed this as the one named exception to the 27 Nov rule.
- Cost: relays are sold through business agreements; the price is unknown until asked.
- Rate limiting and bot checks get harder on the OHTTP path and lean on the relay's limits.
- OHTTP protects the transport IP of calls that succeed over it. It does not protect against a willing or compelled operator of OSE's edge, which serves the shim and could change it or force errors to push calls onto HTTPS; the fallback counters in decision 4 make a forced downgrade visible, not impossible.
- The protection is weaker than a full split while Cloudflare serves both the page and the gateway. A gateway run by a third operator would close that, at the cost of another outside party.
- Extra latency on the OHTTP path (one more hop).

### Neutral

- First page loads are unchanged.
- Named-side products (OW) can adopt the same shim later; their visitors have already given a name, so the gain there is smaller.

## Implementation Notes

- **Spend gate (Matt, 9 Dec 2026, decision card `cmsg_01Mckjt4gq4cVKYEJcWE1uymCNejVFuGvuAcrj5HdVnW78`, option "Wait: credential ADR first"):** no money goes to Cloudflare's gateway add-on or to a Fastly agreement until a later ADR for a credential issued over OHTTP is accepted and a limiter design for the OHTTP path is written down. The Fastly inquiry sent 4 Dec stays open, since asking costs nothing. The steps below run in that order after the gate.
- Order: this ADR, then access to Cloudflare's gateway (closed beta, paid add-on, price to confirm), then the outside-hosts register (done, PR 225), then a data processing agreement with Fastly (price, per-client limits, no logs kept beyond what running the relay needs, no log sharing with Cloudflare), then OSE code (shim, gateway route, limits, counters) behind a flag, with born-red tests at both layers.
- Affected repos: ourSharedEvents first; ourSharedMagnets and the hub's shared client code later.
- Brain invariants touched: #1 (anonymous id) and #7 (the under-5 floor on the published fallback counts). A new invariant may be proposed once built ("an anonymous call never carries the visitor's IP to the gateway's operator").
- The threat review (collusion, forced downgrade, key pinning, limits) is held privately by the security lead and does not go in this repo.

## References

- RFC 9458, Oblivious HTTP
- OSE AGENTS.md invariants 3 and 4; `lib/public-read-limit.ts`, `lib/edge-rate-limit.ts`, `lib/turnstile.ts`
- ADR-012 (secrets by trust zone) for the gateway key
- Matt's 27 Nov 2026 outside-host rule (from the MapLibre decision)

## Revisit Criteria

- A browser exposes OHTTP natively to web pages: drop the shim.
- A relay operator merges with, or starts sharing logs with, the gateway's operator: switch relays or switch off.
- Fallbacks stay above an agreed share for a month: re-examine whether OHTTP is worth its cost.
