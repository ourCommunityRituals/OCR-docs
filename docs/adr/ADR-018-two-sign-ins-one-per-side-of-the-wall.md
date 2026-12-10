# ADR-018: Two sign-ins, one for each side of the wall, and one rule for what travels between apps

> **Needs human review: adds `docs/adr/ADR-018-two-sign-ins-one-per-side-of-the-wall.md` and one row in `docs/adr/README.md`.**
>
> Claims this PR adds, for the reviewer to check each against its evidence:
>
> 1. Matt asked for a single sign-on layer, then ruled the shape on 4 Dec 2026: "Same login for OSE centric apps and a different one for OW themed" (`cmsg_01Mckjt4gq4cVKYEJcWE1uym3vnQC82oeUgn2eXiVRpQvU`; earlier asks `cmsg_01Mckjt4gq4cVKYEJcWE1uymNhE7a1JQqVUNpDKHs1zYUw`, `cmsg_01Mckjt4gq4cVKYEJcWE1uym5DEGYebegGtDUFjqMgZ6GP`, `cmsg_01Mckjt4gq4cVKYEJcWE1uym9s6gqSASe3NAnQ7kCEPPke`, and on config and assets `cmsg_01Mckjt4gq4cVKYEJcWE1uymApXdxx7KVbFebiK441Kkw9`). Everything beyond that ruling is a **proposal**.
> 2. **This narrows a decided item.** OA's proposal D1 says "OA owns the business account and sign-in for both products" (yes on 2026-11-26, `docs/proposals/PROPOSAL_ourAirwaves-self-serve.md`, section 9). With two sign-ins, OA signs people in on the named side only, and reaches OSE for a brand through a brand-level pairing (Decision 6). The reviewer should confirm Matt means this.
> 3. **Drift found.** ourSharedEvents keys admin memberships by email: `workers/oursharedevents/migrations/0050_add_admin_brand_memberships.sql` (`PRIMARY KEY (email, brand_id)`), in the same database as the anonymous side's events. Decision 3 addresses it, and **Matt agreed to the opaque id** ("yes", `cmsg_01Mckjt4gq4cVKYEJcWE1uym5hPUyrCdyEdE5ibcGoRnFz`). (Read from the migration only.)
> 4. The hub carries **code and design** (`@ocr/ui`, `@ocr/tokens`, `@ocr/flags`, `@ocr/data-provider`, `@ocr/signals`, `@ocr/team`) pinned by exact SHA in `.ocr-hub-ref` (edge C1). It carries **no assets** and **no colour overrides** (a skin holds "nothing ... a colour, a link or a count": ourAirwaves `config/brands/example_brand.skin.md`, line 11). Looks and limits are **pushed by OA over the API** (E11, E12), not read at build time. Decision 9.
> 5. Two of the product placements differ from what was first suggested (ourSharedPulse and ourSharedRecords); see Decision 2 and Open question 2.
> 6. Decision 11: the OSE side gets its own self-serve console, so OA is not the front door for OSE-side clients. This narrows D1 further. Matt answered "accepted" to it (`cmsg_01Mckjt4gq4cVKYEJcWE1uym29vx95jeA8ZjZUgT18UuRE`); the rest of the ADR stays Proposed until he merges it.
> 7. No data edge is added in this PR (Decision 10).

**Status:** Proposed
**Date:** 2026-12-04
**Deciders:** Matt (shape ruled 4 Dec 2026; details to accept or change)
**Scope:** Fleet-wide
**Enforced-by:** none - proposed; no code. The checks that would enforce it are named under Implementation Notes.

## In one minute

- **There are two sign-ins, and they are never joined.** One for the OSE side (anonymous-by-construction apps). One for the OW side (named, plant-your-flag apps). Matt's reading (`cmsg_01Mckjt4gq4cVKYEJcWE1uymPQvka3uTnbqifHBdw8r1gF`): this is the architecture that conveys **one side is private and one is public**. OSE is the private side; OW is the public side, where people choose to be seen.
- **Anyone who does not choose an account has nothing to sign in to, ever.** Anonymous attendees (choices 1 and 2) are never asked, tracked or counted as users. No Google or Facebook buttons on any attendee page.
- **Keeping OSE private does cost something:** a person who works on both sides has two logins on purpose. That is the price of the wall. It is smaller than it sounds: passkeys make each one a tap, and the two sides meet only at the *brand*, never at the person.
- **The sign-in tells an app three things:** an opaque id (different on each side), the brand, the role. Never a name or an email.
- **OCR's owner and staff sign in outside both,** so a break-in at a customer sign-in can never make anyone a super admin.
- **Config, looks and code travel by their own roads, and people's data travels by none** (Decision 9).

## Context

Today each app signs people in its own way. ourSharedEvents (OSE) admins arrive through Cloudflare Access against an email allowlist, with roles in `admin_brand_memberships` keyed by email (OSE `AGENTS.md`; migration 0050). ourWKRP (OW) registers a person by name alone, then keeps a session cookie (OW `CLAUDE.md`, sections 1 and 2). ourAirwaves (OA) is decided to own the business account (D1) but is not hosted and calls no product. The other products have no sign-in.

Matt's question: since OCR is infrastructure, can a person sign in to whichever piece they need? His ruling: one login across the OSE-centric apps, a different one across the OW-themed apps.

The forces:

- **The three choices must stay intact.** (1) Not take part and not be tracked. (2) Click anonymously and keep a league or group, with no privacy given up. (3) Plant a flag. Accounts exist only for choice 3 and for people who run or fund things.
- **Invariants:** 1 (Anonymous ID), 8 (bounded PII), 9 (tenant isolation), 22 (no cross-product imports), 24 (auditability), 26 (explicit identity). `ocr-docs-brain/architectural-invariants.yaml`.
- **OSE's own cookie rule** (`ourSharedEvents/AGENTS.md`, Invariants rule 4, which it maps to brain invariant 1): no cookies on public surfaces, except the anonymous `ose_anon` token on `/q` and the forms routes and the edge's `cf_clearance`. This is a different numbering from the brain's; brain invariant 4 is NCR Data Accumulation and is not about cookies.
- **No outside scripts or visitor IPs to outside hosts** on public pages, except the Fastly relay (Matt's 3 Dec 2026 ruling, recorded in ADR-016, which is still Proposed; `outside-hosts.yaml`).
- **Payments are Stripe**, and only the paying side pays (ADR-017).
- **Tiers never gate security or privacy.**

## Decision

1. **Two sign-ins, one per side, never joined.**
   - **OSE side:** one login for the people who run or fund things in the anonymous-side apps. Its identity service has its **own database**, separate from OSE's anonymous `DB` and identified `FORMS_DB`. Open question 1 asks where it is hosted.
   - **OW side:** one login for the named apps. The login is OA's, which D1 already made the account home; OW profiles and OA business accounts are the same login on this side, told apart by role.
   - **No shared id, no shared table, no shared key, no query across the two.** A test fails if one appears (Implementation Notes).

2. **Which app sits on which side.**

   | App | Side | Who signs in, and how |
   |---|---|---|
   | ourSharedEvents (OSE) | OSE | Hosts, sponsors, anchors, admins, junior admins, read-only. Referees on the ladder for Anchor and up (Open question 5) |
   | ourSharedGames (OSG) | OSE | Same login; inherits OSE |
   | ourSharedMagnets (OSM) | OSE | Developers and franchise operators who need API tokens. Docs stay public. No person data beyond the role |
   | ourEventRings (OER) | neither | Staff only, through the owner's own access (Decision 5). No customer sign-in |
   | ourWKRP (OW) | OW | Flag-planters and DJs, by their own choice (invariant 26) |
   | ourAirwaves (OA) | OW | Business owners, editors and viewers; the billing home |
   | ourSharedPulse (OSP) | **none for now** | Human-delivered, tech-optional. Its CLAUDE.md says it "must never get a data link to the anonymous side", so it cannot share the OSE login. If it ever has accounts, they go on the OW side (Open question 2) |
   | ourSharedRecords (OSR) | **OW, when built** | Archive records are "named by consent" (its CLAUDE.md), which is the OW side's nature (Open question 2) |

   **Anonymous attendees are on neither side.** No account, no sign-in, no login prompt, no sign-in cookie on any public surface. The `ose_anon` token stays what invariant 1 says it is and is never a login.

3. **Each side signs in the same way.**
   - **Passkeys by default (WebAuthn), no passwords.** Recovery is a single-use link to the account's email plus printed recovery codes; an owner is asked to name a second person who can recover them.
   - **We own the login.** Each side's identity service is an OpenID Connect provider for its own apps, built on audited open-source libraries on Workers. No outside identity vendor in the path: one would be a new operator who sees every host's email and sign-in times, and needs a row in `outside-hosts.yaml` and Jon's clearance first.
   - **The sign-in page is on the identity service's own origin,** so no public page of any app sets or reads a sign-in cookie. An app's admin session lives on a **cookie-isolated admin host** of its own (a separate host name that serves the admin pages and the admin APIs together). Host-only cookies on that host never reach the public host, and the public host's `ose_anon` cookie (which is `Path=/` today) never reaches the admin host. A path-scoped cookie is not enough: OSE's admin APIs live under `/api/v2/admin/...`, not under one admin path, and a returning visitor's `ose_anon` would ride along to `/admin`. Moving OSE's admin onto its own host is a prerequisite step (Implementation Notes), and the test list includes the returning-visitor case (Open question 6).
   - **The token carries only:** an opaque id (one per person per side, never the email), the `brand_id`, and the role. This replaces the email key in OSE's memberships, in the build.
   - **Roles are one ladder, issued by the side's identity service and enforced by each app** (D6): super admin, admin, junior admin, read-only. An app may narrow a role and never widen it. Brand scope is checked inside the app on every by-id call (invariant 9). Delegated roles are an Anchor feature as Matt ruled; **passkeys, audit, owner protection and isolation are the same at every tier.** OA's owner, editor and viewer map to this ladder (Open question 3).

4. **Two role ladders, one per side. Everything in the OW ladder below is a proposal for Matt to confirm.**

   **OSE side (ruled by Matt, 3 Dec 2026):** super admin, admin, junior admin, read-only. These govern who may run a brand's events, sponsors and reports.

   **OW side, two separate axes:**
   - **What you may administer for a brand** (venue, label, anchor on OW or OA): the same four-step ladder, issued by the OW-side service. OA's owner, editor and viewer map onto it (Open question 3). Super admin stays OCR's alone.
   - **What you do in music** (your *designation*, proposed): **Contributor, Creator, DJ**. Designations are about playlists and sets, not about administering anything. A person can hold more than one. ourWKRP already keeps a primary `contributors.role` and a multi-role `contributor_roles` table (migrations 0003, 0004; `src/handlers/catalog.ts` line 444), and its live-set routes already check for a DJ (`src/handlers/dj.ts`, line 58). So this names and orders what the code half-has.

   | Designation | Proposed to be able to | Proposed not to be able to |
   |---|---|---|
   | **Contributor** (the base: anyone who plants a flag) | Keep a profile; add their own tracks and playlists or import their library; appear in the catalog under their own choices; be credited on a playlist when its owner invites them; export and erase their own data | Publish playlists as their own sets; edit anyone else's playlist; run a live set |
   | **Creator** (Contributor plus) | Publish playlists and a portfolio as their own; invite and credit contributors on their playlists; choose their own look through OA inside their tier's limits; remove a contributor from their own playlist | Run a live set page; touch another creator's playlist |
   | **DJ** (Creator plus) | Run the live-set page and printable QR poster; attach a set list to an event; opt in to be named on an OSE event page as its music presenter (the same opt-in presenter exception as invariant 1); use the DJ dashboard | Anything on the OSE side; see who attended |

   Designations nest by default (a DJ is also a Creator and a Contributor), so a DJ never needs three grants. Each is granted by the person's own act or by an admin of the brand they play for, and each can be given up at any time. A designation changes what an OW page offers; it never changes what OW or OA may see about the person.

   **Roles never reveal anything about anonymous activity.** A role is born only on its own side, from a named act on that side. No role is computed from, or shown beside, anything that happened anonymously: no "attended N events" badge, no event or count in the token's role claim, no link from a designation to an `ose_anon` value. A DJ is tied to an event only by their own opt-in naming, never by presence. The token's role claim holds the ladder step and the designation names and nothing else.

   **Today music is off** on staging and production (`MUSIC_ENABLED = "off"`, OW-224), so the Creator and DJ permissions are dormant until it is switched back on. The Contributor base and the admin ladder apply at launch to profiles, skins and sign-up.

5. **OCR's owner and staff stay outside both.** The super admin and staff keep Cloudflare Access with a hardware key and the allowlist. CI and agents use short-lived federated credentials (ADR-012), never a person's session. Neither customer sign-in has a path to the super admin role.

6. **A person who uses both sides stays unlinked.** The two sides meet only at the **brand**:
   - A person has **two accounts, two passkeys, two opaque ids.** Passkeys are bound to each side's origin, so a device does not join them.
   - **The OSE side never holds a name or an email from the OW side, and the reverse.** OA's reach into OSE is by a **brand pairing**, which crosses the wall at brand level and never joins identities: an admin of the brand on the OSE side approves "OA may set looks and limits for brand X", and OSE issues OA a brand-scoped service token. That token delivery runs **OSE to OA**, a direction no registered edge carries today (E11 is OA to OSE, and E13 reads configuration back only). So it needs its own new or explicitly extended edge before any code (Decision 10). OSE then sees a brand id, the token and an opaque OA actor id on each OA-originated write (E11); it never learns who the OA user is.
   - **Recovery email is the one honest risk.** If a person uses the same email on both sides, OCR as the operator could match them by hand. Code never does (no query across), access to both databases is limited and logged, and both sign-up screens say "use a different email if you want the two kept apart." Jon to rate this (Open question 7).
   - **The designed "Flag Pass" vote ticket is not a login and does not change this.** Per the Flag Pass design (its own edge, not yet registered and not in this PR; E15 in `data-edges.yaml` is an unrelated edge and keeps its identity), OW vouches for a named person and issues a one-time, blind-signed ticket that the phone carries to OSE, which counts it and never learns who. The sign-in layer in this ADR never carries it, no token here contains it, and neither side's sign-in is used to cast a vote. When it is built, its edge is registered on its own and reviewed against this wall.
   - **Moving from anonymous to flag-planter is a hand-off, not a mode switch.** A plain link from an OSE page to OW's own origin, carrying no `ose_anon` value, no visit or event id, no referrer (`Referrer-Policy: no-referrer`), and no identifying query string. OW starts a new empty identity born from the person's own act (invariant 26). Nothing they did anonymously is ever attached to it. Alternative E explains why not an in-page switch.

7. **Stripe sits on the OW side with OA, the billing home (ADR-017).** OA creates one Stripe customer per paying account (the owner's billing name and email, which Stripe needs), labelled with the opaque account id and brand id. Stripe webhooks go to OA only; OA turns a paid plan into tier limits and pushes them to products over E11 and E12. No product holds a Stripe id or a payer's name. Stripe's hosted pages open from an OA link; no Stripe script runs on any OCR page. Nothing about an attendee goes to Stripe. Today OSE sponsors pay by Stripe Payment Links with `brand_id` metadata (OSE-743); that stays until OA is hosted, so an OSE-only host is never forced onto the OW side to pay (Open question 4).

8. **Company sign-in for Enterprise comes later,** behind each side's identity service: the client's OIDC or SAML provider signs people in, and the service still issues the same tokens to the apps. If a vendor is used only to speak SAML, it is a new operator (Jon clears it). Not built now.

9. **What travels between the apps: three roads, one rule.**

   | Road | What goes | How | Pinned how |
   |---|---|---|---|
   | **Code and design elements** | Tokens, stylesheet, partials, flags, helpers, the messaging package | The hub's versioned packages | Exact hub SHA in `.ocr-hub-ref`; CI refuses a pin not on hub `main` (edge C1) |
   | **Config** | A brand's looks (skin `.md`), tier limits | OA writes to OSE and OW over their APIs with a brand-scoped service token; each product checks, stores and refuses what breaks its rails (E11, E12; read back by E13, E14) | The brand file and its check live in ourAirwaves `config/` and run on every PR. A run-time push, not a build-time read |
   | **Assets** (logos, images) | Not carried today | A new road, proposed in Open question 8: a brand's asset is checked by each product (type, size, safe-image rule) and served from that product's own storage | Content hash, so a change is visible and can be rolled back |

   **The one rule:** only looks, limits and code cross. **People's data never crosses these three roads.** Anything about people that does leave a product (a count, a SharedReport, or the consented signals the existing OER boundary registers, such as per-curation and per-consent ids in `docs/architecture/OCR_ARCHITECTURE_oerAggregationBoundary.md`) travels only along a link listed in `data-edges.yaml`. This ADR does not change those registered exports. The sign-in passes only an opaque id, a brand and a role.

10. **Edges to add before any code** (OA `CLAUDE.md` rule). The inventory is every identity flow, with direction and permitted fields, not only key reads: (a) inside the OSE side, apps read that side's public signing keys; (b) inside the OW side, apps read OA's public signing keys; (c) OA to OW at sign-in, an opaque id, a brand id and role names, nothing else (E12 today carries looks and limits only, so this is a new edge or an extension of it); (d) brand pairing, **OSE to OA** (a different direction from E11), delivering one brand-scoped service token, a new edge or an explicit extension, kept separate from (f); (f) OA-originated writes to OSE over E11, which carry looks, limits and an opaque OA actor id; (e) export and erasure requests fanning out inside a side, id and request type only, no profile data. Flows (a), (b), (c) and (e) stay inside a side. Only (d) and (f) cross the wall, **at brand level**, and neither joins identities. They are written in a follow-up PR once Matt accepts this ADR, not here.

11. **The OSE side gets its own self-serve console; OA is not the front door for OSE-side clients.** (Matt asked the question, `cmsg_01Mckjt4gq4cVKYEJcWE1uym5hPUyrCdyEdE5ibcGoRnFz`, and answered "accepted" to this decision on 4 Dec 2026, `cmsg_01Mckjt4gq4cVKYEJcWE1uym29vx95jeA8ZjZUgT18UuRE`.) Because OA is on the OW side, an OSE-side Anchor or Enterprise client cannot self-serve through it without crossing the wall. So the OSE side needs its own console: its looks (the "Page layouts" card in OSE admin and the skin `.md` format are the seed; OSE customization is by a solution engineer through Bruno today), its tier and limits, its team and roles on the ladder, and its payments. It is **not a second product**; it is the OSE admin growing a brand console.
    - **Shared by code, never by data.** The console reuses the hub's design system and shared components (road 1) and the same skin format and checks, so OSE-side and OW-side consoles look and behave alike. Each reads and writes only its own side's data.
    - **No billing code in the OSE worker (brain invariant 6, inert monetization; ADR-017 Decision 4).** The OSE console shows a brand's plan and links to Stripe-hosted pages (Payment Links, as OSE-743 does today). It holds no Stripe customer, no Stripe id and no billing logic. Until a billing service exists, paid limits on the OSE side are set by the platform, as `brand_addons` is today. If OSE-side subscriptions are ever wanted, that is a **separate billing service outside the OSE worker**, with its own ADR and an explicit look at invariant 6; this ADR does not decide it. Decision 7 stays as written: Stripe customers and webhooks live in OA only.
    - **One source of truth per brand, and it is never OSE for a paired brand.** An OSE-only brand is configured in the OSE console alone; no cross-side edge is involved. A brand that wants both sides from one place pairs them (Decision 6) and **OA is then the source** for tier limits and looks, delivered over E11 and E12 as already decided. A brand that would rather keep OSE as its source simply does not pair. This avoids needing any OSE-to-OA configuration path, which no registered edge carries. D1 narrows: OA is the front door for the OW side and for paired brands, not for every OSE client.
    - **Not covered:** a full white-label deployment with a client's own domain (OA's fork path). Where that lives is an open question (Open question 12).
    - **Two separate applications, by Matt's choice (4 Dec 2026, `cmsg_01Mckjt4gq4cVKYEJcWE1uym6KrK7JTwsxw4N9i5EGqW3c`).** Self-service customization at Anchor and Enterprise level happens inside each side's own application. There is **no neutral shell** and no single "one application" that fronts both sides. Matt's reasoning (as he put it): the wall is better kept as separate applications, a conservative approach, rather than joining them for convenience and jeopardizing privacy. ADR-009's composition plane stays as it is for the hybrid deployment profiles; this ADR adds no new composition layer for sign-in or the consoles.
    - **OA stays whole and OW-side.** OSE-side clients use their own OSE console; a client on both sides uses both, linked only by the brand pairing (Decision 6). They look alike because both are built from the same hub packages (road 1), never because they share a runtime, a navigation bar or a session.
    - **Hybrid deployments (ADR-009) do not take a combined login.** A hybrid client's OSE half and OW half are two applications composed at deployment (one domain or brand, two backends). A person signs in to whichever half the page belongs to, with that side's login, and never to both at once. A hybrid client's admin who runs events and also manages OW profiles has two accounts and two passkeys, linked only by the brand pairing (Decision 6). Visitors need neither: an anonymous visitor uses the OSE half with no login, and reaches the OW half only by the hand-off link (Decision 6) if they choose to plant a flag.
    - **Why not make OA reach the OSE side with a client's OSE-side login?** It would put OSE-side identity inside an OW-side app and rebuild the join Decision 1 exists to prevent.

12. **Requirements before build (security, 8 Dec 2026).** Each requirement is a rule, and each one gets a test that is **seen failing first** before the code it guards is merged. Jon's clearance to build (Review status) depends on these being in the text and on those tests existing. The same list applies to both sides' identity services unless a line names one side.

    | # | Requirement | Test, seen failing first |
    |---|---|---|
    | R1 | **Lifetimes.** Access token 10 minutes or less. Refresh tokens rotate on use; a reused one ends that session. A server-side session list that the person and an admin can end. One "tokens valid after" time per opaque id, checked on every request with a cache of at most 60 seconds; a role change, erasure, owner recovery or a lost passkey sets it, and it covers tokens, refresh tokens and sessions. After erasure the entry outlives the access lifetime, so an erased id cannot be revived. It holds only the opaque id and a time. | A demoted role is refused after the stamp; a reused refresh token ends the family; an ended session is refused; an erased id stays refused after the access lifetime |
    | R2 | **Pinned checks.** An app pins one signing algorithm, the issuer, and its own exact audience. It refuses unsigned tokens and any key-confusion. It loads only its own side's keys, from a pinned address, and ignores any key address or key embedded in a token header. Signing secrets and their custody are separate per side. Keys carry a `kid` and rotate with an overlap. Tokens carry `exp`, `nbf` and a unique id. | Wrong audience, wrong issuer, altered algorithm, expired and not-yet-valid tokens refused; both keys verify during an overlap; an OSE-side token is refused on the OW side and the reverse, including one with a forged matching audience |
    | R3 | **Sign-in flow.** Authorization code with PKCE only, no implicit flow. Redirect addresses match exactly, with no wildcard or prefix, against a reviewed file. `state` and `nonce` are checked. | A near-miss redirect refused; a missing `state` refused; a missing `nonce` refused |
    | R4 | **Session cookie.** The browser holds an opaque session id only, never the token. It is Secure, HttpOnly, host-only (no `Domain`), `Path=/`, `__Host-` style, SameSite Strict, never in script-readable storage and never in a URL. It lives on the app's own isolated admin host; a public host never sets or reads it, and on a hybrid deployment it stays host-only so it never reaches the other half. Strict is used only where the identity service and the app share one registrable domain; otherwise the callback lands on a same-site step first, or the cookie is Lax with the reason written here. Every non-read request passes the same same-origin and JSON-only guard OSE admin uses. | Attributes asserted; the returning-visitor `ose_anon` case never reaches the admin host; no sign-in cookie on any public route |
    | R5 | **Recovery.** Recovery links and challenges are stored hashed, single use, 15 minutes or less. Printed offline backup codes are a separate thing: shown once at enrollment, stored hashed, single use, no time limit, replaced as a set (making a new set revokes every older code), with at least 80 bits of randomness per code or a slow salted hash, so a leaked hash cannot be brute-forced offline; R6's failure limit applies to them; and using one on an owner or admin account triggers the same delay and notice. Recovering an owner or admin account waits a set delay with a notice to every address and passkey on file. A named second recovery person is bound by a written rule, never by chat. A recovery request for a known and an unknown address reads the same. | A used code refused; an expired link refused but an unused backup code still works months later; a new set revokes the old; a code has at least 80 bits or a slow salted hash; failed backup-code tries spend the R6 limit; an owner recovery notifies and waits; known and unknown address answers identical |
    | R6 | **Failure limits.** Sign-in and recovery count failures, not successes, in one atomic statement, keyed on the account id and a coarse address bucket (IPv6 by /64), and never fail open. | A burst of failed attempts stops at the limit exactly; successful sign-ins do not spend it; the limiter failing closed when its store is down |
    | R7 | **Brand pairing token.** One brand only, hashed at rest, rotated on a schedule and on revoke, audited on every use, rate limited. OSE refuses any limit above what the platform granted that brand, whoever asks. This check is part of OSE's own test list and of the E11 edge text, not only OA's. | A token for brand A cannot write brand B; a limit write above the granted tier refused; a revoked token refused at once |
    | R8 | **Per-side hashes and recovery email.** Duplicate checks use a keyed hash with a different secret on each side. The recovery email is encrypted per side, never shown, never a lookup key across sides. Sign-up offers an alias option and says why. | No query or table joins the two sides on an address; the two sides' hashes of one address differ |
    | R9 | **Token contents and logs.** A decoded token holds only an opaque id, a brand id, a role and the designation names, plus the standard validation fields (`iss`, `aud`, `iat`, `nbf`, `exp`, `jti`). No email, name, event, count or tier. No token or session id appears in any log. The opaque id appears in no diagnostic log; it appears only in the append-only audit record (invariant 24), which holds the id, role and time and nothing else of the three. | A decoded token in CI holds exactly those claims; a scan of diagnostic logs finds no token, session id or opaque id; the audit record holds the opaque id and no token or session id |
    | R10 | **One brand per token.** Switching brand means a new token from the identity service, never a client choice, and there is no brand-list claim. An app refuses a session or token whose brand is not the request's brand, on every by-id call. This lands before a second brand is on OW. | A brand A session or token on a brand B request refused |
    | R11 | **Passkey settings.** User verification required; no attestation collected; at least two passkeys encouraged; no SMS fallback. | Registration without user verification refused |
    | R12 | **Existing name-only OW profiles.** A name never claims a profile. The claim is an upgrade in place: someone holding a live session on that profile adds a passkey, and the opaque id stays the same. A legacy profile with no live session and no other proof stays unclaimed, holds no designation or brand role, and may be claimed only through an admin-checked path with out-of-band proof. New profiles start with a passkey. The screen says "claimed", never "verified", and a claim confers nothing by itself. Erasure keeps working for legacy profiles. A contested name has a report path. | A second browser with no session cannot claim; a claim by name alone is refused; a legacy profile cannot gain a role or designation |
    | R13 | **Service credentials between apps.** One credential per edge, scoped to that edge, two live during a scheduled rotation only, rotated on a schedule and on any suspected leak (a suspected-leaked credential is revoked first and refused at once, with no overlap; see the secrets standard), each use audited by credential id and never by the secret, stored in the secret store only, compared in constant time. | An old credential works during a scheduled overlap and fails after; a credential revoked as suspected-leaked is refused on the next request; a use writes an audit row without the secret |
    | R14 | **Staff and the sign-in page.** Staff stay on Cloudflare Access with a hardware key and the allowlist (Decision 5). The sign-in page does not use Oblivious HTTP, and `ose_anon` never reaches the identity origin. | A request to the identity origin carrying `ose_anon` is not read |

    **Contract and fixtures.** The token's claims, lifetimes, algorithms and audience names are written once, as an OCR-docs standard with shared test fixtures (including a forged-audience fixture and an extra-claim fixture), so both sides' tests check the same wall. The standard is its own change, not part of this one.

## Alternatives Considered

### Alternative A: One account for everyone, including attendees

**Rejected because:** it ends choices 1 and 2, contradicts invariant 1, and makes the anonymous side a tracking surface.

### Alternative B: Social login (Google, Facebook, Apple) on attendee pages

**Rejected because:** it loads outside scripts on public pages and tells an outside company who visited which event (ADR-016, `outside-hosts.yaml`). Not allowed on attendee surfaces at any tier.

### Alternative C: One sign-in for every business and named user across both sides (this ADR's first draft; OA's D1 as written)

A single OA identity issues a different opaque id to each product, so no product can join them.

**Rejected by Matt's ruling, and for a real reason:** with one identity service holding both, the *operator* could join the sides by design, and one break-in reaches both. Pairwise ids stop the products from joining; they do not stop the one service that issued them. Two services remove that join.

### Alternative D: Buy an identity service (Auth0, Clerk, WorkOS, Stytch or similar)

I did not compare prices or terms; that is Jon's and Gendry's work if Matt wants it.

**Rejected for now because:** it is a new operator that sees every host's email and sign-in history, "own the login" is the direction, and a vendor's hosted login page is an outside script on a page we serve. It stays the fallback for enterprise SAML only (Decision 8).

### Alternative E: An in-page switch between anonymous and named

A toggle on the OSE page flips the visitor to signed-in without leaving it.

**Rejected as the default because:**
- **Same-browser correlation.** If an `ose_anon` token and a profile session share a page's storage or requests, one request can carry both and a bug can join them.
- **Calling OW from an anonymous page** sends OW the visitor's IP and timing, an outside-host contact from a public page, and a request-time match with OSE's logs could link them.
- **Back-linking.** A switch invites "attach my earlier anonymous activity", which would turn choice 2 into past tracking.
- **Shared devices.** A named session left in one page can be used by the next anonymous visitor.
- **Test cost.** The wall would rest on every page remembering not to mix two credentials; a hand-off rests on the browser's origin boundary.

The hand-off keeps an in-app *feel* (same tab, same look under ADR-014, a "back to the event" link with no identifying data). A switch is allowed later only if the two identities use different origins and storage, no request ever carries both credentials, it cannot attach past anonymous activity, and a test fails if a request does.

### Alternative F: Cloudflare Access for customers too

**Rejected because:** it identifies people by email inside the product, ties customer roles to a staff tool, and would put customer and owner sign-in in one place, against Decision 5. It stays for staff.

## Consequences

### Positive

- **The separation is itself a privacy property.** Two separate applications, two sign-ins and no shared shell leave no place where one running program holds both sides at once. This can later be said plainly in the pitch ("two applications, never joined"), but not publicly before the privacy finish line is met.
- The anonymous side can honestly say it never learns who an admin is. Today it cannot (claim 3).
- No one service can join the two sides' **identities**, and a break-in at one sign-in service reaches only that side's accounts. **Configuration authority is different:** a paired brand's OA service token can change that brand's looks and limits on the OSE side, so compromising OA can affect a paired OSE brand without touching any OSE-side account. That cross-side blast radius is accepted, limited to looks and limits (no person data, no roles, no sign-in), and the pairing token is revocable by the OSE-side admin at any time.
- A host with several OSE-side apps signs in once; a flag-planter signs in once across OA and OW.
- No outside identity vendor and no new outside host is needed for the first version.

### Negative

- **Two sign-in services to build, secure and run.** This is the most security-sensitive code in the line, and each needs passkey flow, recovery, token signing, key rotation and session review.
- **A person on both sides has two logins by design.**
- If a side's identity service is down, admins on that side cannot sign in. Public pages and the anonymous flows do not depend on it. Staff have break-glass (Decision 5).
- OA's decided D1 is narrowed, and OA's own account design needs an update.
- Migrating OSE from email-keyed memberships needs its own story and a rollback.

### Neutral

- Support cannot look a person up by the opaque id across sides; it goes through each side's own screen.
- Passkey recovery is written but untested with real hosts.

## Threat model (summary; the full private worksheet stays in `ocr-security`, not here)

**STRIDE**

| | Risk | Answer |
|---|---|---|
| Spoofing | Phishing, stolen passwords | Passkeys, no passwords; recovery link single-use and short-lived |
| Tampering | A forged or altered token | Signed, short-lived, audience bound to one app, keys rotated, each app checks its side's public keys |
| Repudiation | An admin denies an action | Append-only audit with opaque id, role, time (invariant 24) |
| Information disclosure | Email or name in a token or log | No email in any token; logs never hold tokens |
| Denial of service | Sign-in down or flooded | Public and anonymous paths do not use it; rate limits; staff break-glass outside it |
| Elevation of privilege | A role widened or another brand reached | Apps only narrow; brand scope on every by-id call; super admin outside both sides |

**LINDDUN**

| | Risk | Answer |
|---|---|---|
| Linking | Same person recognised across the sides | Two services, two databases, two ids, no cross-side query; the sides meet only at the brand. Residual: same recovery email (Decision 6) |
| Identifying | An admin read from a public page | No admin name or id on public pages |
| Non-repudiation | A person cannot deny a public act | Applies only to named flag-planters by their choice, told to them (invariant 26) |
| Detecting | Someone learns a person has an account | Same answer for known and unknown emails at sign-in and recovery |
| Data disclosure | Recovery email breached | Stored minimal and encrypted; erasure removes it |
| Unawareness | A person does not know what is linked | Plain screens say what each side holds; the account page lists apps and roles |
| Non-compliance | 18+, GDPR access and erasure | Erasure and export per side, fanning out to that side's apps; 18+ at creation |

**Not covered here:** anonymous attendees (no account, so only invariant 1 and OSE's cookie rule apply), and Jon's own review (below).

## Implementation Notes

No code in this PR. Proposed order, each step its own story with tests watched failing first:

1. Accept this ADR, add the edges (Decision 10: in-side flows, plus the brand-level pairing that crosses sides), and update OA's account design for the narrowed D1.
2. OW-side sign-in in OA, with OW accepting its tokens, after the token contract and fixtures (Decision 12) and with the claim path for existing profiles (R12). Matt, 8 Dec 2026: OW first, OSE-side sign-in after (step 3).
3. Move OSE's admin pages and admin APIs onto a cookie-isolated admin host. OSE-side identity service with passkeys and recovery, behind a staging flag; Jon reviews before anything uses it. Then OSE admin accepts its tokens next to Cloudflare Access; migrate memberships from email to opaque id; remove the email key.
4. Brand pairing (OSE admin approves OA for a brand), then Stripe customers and webhooks in OA only, then limits over E11 and E12.
5. Enterprise OIDC or SAML, last.

Checks that would enforce it, none of which exist yet: no public route reads or sets a sign-in cookie; no token carries an email; OSE's schema holds no admin email; no table, id or query joins the two sides' identity databases; the existing import-isolation check (invariant 22).

## Review status

- **Jon (security), 8 Dec 2026:** the direction is cleared (two sign-ins, passkeys, no outside vendor, an identity origin apart from public pages, an opaque id and no email in the token, super admin outside both). **Not cleared to build.** Decision 12 states his conditions as requirements; he re-reads the ADR after they are in, and confirms tests exist for R1, R2, R3, R5, R6 and R7 before the first sign-in build (step 2, OW side) starts, and again before the OSE side (step 3). His full review stays private.
- **Bloodraven (architecture), 8 Dec 2026:** reviewed the OW-side token shape, the cookie scope and the plug-in point for the shared "how you take part" block. Findings are folded into Decision 3 and 12 (one brand per token, designations as a person-level claim, privacy state read from the side's own store and never carried in the token, SameSite stated by host layout).

## Open questions for Matt

1. **Where does the OSE-side sign-in live?** Recommendation: its own small service and database inside the ourSharedEvents repo, separate from `DB` and `FORMS_DB`. **Matt, 4 Dec 2026: "1 makes sense"** (`cmsg_01Mckjt4gq4cVKYEJcWE1uym5hPUyrCdyEdE5ibcGoRnFz`). His follow-up is Decision 11.
2. **Two placements differ from the first list.** ourSharedPulse has no sign-in now and, by its own rule, cannot share the OSE login; ourSharedRecords holds stories named by consent, so it belongs on the OW side. Agree? **Matt, 4 Dec 2026: "agreed"** (same message, his point 3).
3. **Role names.** Your ladder against OA's owner, editor, viewer. Recommendation: owner becomes admin with billing, editor becomes junior admin, viewer becomes read-only, super admin stays OCR's alone.
4. **Does an OSE-only host ever need an OA login?** Recommendation: no. They run events and configure looks in the OSE console and pay by Stripe-hosted Payment Links as today, with paid limits set by the platform until a billing service exists (Decision 11). OA is optional for them: pairing with OA is only for a brand that chooses one place for both sides, and then OA is the source. An OSE-only host never needs an OA login.
5. **Referees and scorekeepers.** Per-event codes today. Recommendation: keep codes for Local; ladder seats for Anchor and up.
6. **Cookie scope on the shared OSE host.** Does a cookie limited to the admin path, or an admin host, satisfy OSE's cookie rule (`AGENTS.md` rule 4), including the `ose_anon` and `cf_clearance` exceptions, and the returning-visitor case? **Answered 8 Dec 2026 (Bloodraven and Jon): a separate admin host with host-only cookies is required; a path-scoped cookie is not enough; the returning-visitor test is required (R4).**
7. **The same-email risk.** Rate it, and say whether the sign-up screens need a stronger nudge or an alias option. **Answered 8 Dec 2026 (Jon): Medium; per-side hashes, encrypted recovery email and an alias option at sign-up (R8).**
8. **Does an Anchor's customization (logo, colours) follow them to every app automatically, or only where they opt in?** Today a skin carries no colour and no logo, and colours come only from the tokens, so the real question is **logos and images**, which have no road yet. Recommendation: opt in per app; a logo on OW (named, plant-your-flag) means something different from one on OSE (anonymous). The skin layout can follow by default because it holds no identity.
9. **Is Cloudflare Access acceptable for staff only, with a hardware key?** **Answered 8 Dec 2026 (Jon): yes, on the conditions already set (hardware key, single allowed identity, second recovery person named, scoped tokens) (R14).**
10. **Does the sign-in page need the Oblivious HTTP relay?** It is for named business users, not visitors, so recommendation: no. **Answered 8 Dec 2026 (Jon): no (R14).**
11. **Confirm the OW designations** (Contributor, Creator, DJ): the nesting, who may grant each, and the permissions in the table. Recommendation: nested, granted by the person themselves for Contributor and Creator, and by an admin of the brand (or the person on request) for DJ. Music is off at launch, so there is no rush.
12. **Where does a full white-label deployment live** (a client's own domain, own copy)? Today OA's CLAUDE.md puts it in OA, which is OW-side. Recommendation: decide when the first client asks; it needs its own pair of sign-ins either way.

13. **Neutral shell, or two separate applications?** **Matt chose separate applications** (`cmsg_01Mckjt4gq4cVKYEJcWE1uym6KrK7JTwsxw4N9i5EGqW3c`). No shell; OA stays whole on the OW side. Closed.

## References

- Matt, 4 Dec 2026: the message ids in claim 1.
- `docs/proposals/PROPOSAL_ourAirwaves-self-serve.md` (D1 to D7).
- ADR-010 (voluntary identity), ADR-012 (secrets by trust zone), ADR-014 (one visual language), ADR-016 (Oblivious HTTP), ADR-017 (Stripe).
- `ourSharedEvents/AGENTS.md` Invariants rule 4 (cookies); brain invariants 1, 8, 9, 22, 24, 26 in `ocr-docs-brain/architectural-invariants.yaml`; data edges C1, E11 to E14 in `ocr-docs-brain/data-edges.yaml`; `outside-hosts.yaml`.

## Revisit Criteria

- A sign-in vendor is proposed, or any outside operator enters a sign-in path.
- Anonymous attendees are ever asked for an account.
- A third kind of identity appears.
- OA hosting is decided and its availability target is known; the downtime risk needs a number then.
- The same-email risk is rated higher than low.
