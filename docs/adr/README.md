# Fleet Architecture Decision Records

This directory holds **fleet-wide** ADRs — decisions that apply across the OCR product line, not to one product repo alone. Single-repo ADRs live in the respective repo at `<repo>/docs/adr/`.

The routing rule is encoded in [`OPERATING_SYSTEM.md §3`](../../OPERATING_SYSTEM.md) at the OCR-docs root:

| Scope | Lives at |
|-------|----------|
| Single-repo architectural decision | `<repo>/docs/adr/ADR-NNN-kebab.md` |
| **Fleet-wide architectural decision** | **`OCR-docs/docs/adr/ADR-NNN-kebab.md` (this directory)** |
| Cross-app architectural invariant | `OCR-docs/ocr-docs-brain/*.yaml` (Brain) |
| Fleet-wide engineering standard | `OCR-docs/docs/standards/` |

ADRs and Brain invariants are complementary, not redundant:

- **Brain invariants** are machine-readable contracts that gate CI. They say _what_ must hold.
- **ADRs** are human-readable records of the reasoning behind a decision. They say _why_ that contract was chosen, what was considered, and what trade-offs were accepted.

## Status

| #                                                  | Title                                          | Status   | Date       |
| -------------------------------------------------- | ---------------------------------------------- | -------- | ---------- |
| [ADR-001](ADR-001-docs-as-code-scaffold.md)        | Documentation-as-code scaffold before code     | Accepted | 2026-04-01 |
| [ADR-002](ADR-002-identity-profile-keyed-invariants.md) | Key invariants to identity profile, not product-ID lists | Accepted — impl. pending | 2026-05-22 |
| [ADR-003](ADR-003-self-checking-infrastructure.md) | Self-checking infrastructure — invariants as the core framework | Accepted — impl. in flight | 2026-06-01 |
| [ADR-004](ADR-004-role-ready-invariants.md) | Role-ready invariants — schema extension for SCRUM execution | Proposed | 2026-06-01 |
| [ADR-005](ADR-005-shared-ci-security-bracket-and-runner-fleet.md) | Share the CI security bracket + self-hosted runner fleet | Proposed | 2026-08-13 |
| [ADR-006](ADR-006-cost-sustainability-free-forever-guardrails.md) | Free-forever as a structural property — cost-sustainability guardrails | Accepted | 2026-08-16 |
| [ADR-007](ADR-007-demo-reference-installation.md) | Demo sites are a permanent reference installation — three-site trio, `demo` data class, break-demo-break-build | Accepted | 2026-08-25 |
| [ADR-008](ADR-008-consolidate-spoke-workers-into-hub-monorepo.md) | Consolidate the OSE and OW workers into the hub monorepo after the launch window — databases, workers and the identity boundary stay separate | Accepted | 2026-09-29 |
| [ADR-009](ADR-009-hybrid-is-a-composition-plane.md) | The hybrid OSE+OW product is a composition plane (OurAirwaves + OurSharedMagnets), not a fused product — co-locate freely, never fuse invariant regimes | Proposed | 2026-09-09 |
| [ADR-010](ADR-010-hyperlocal-correlation-and-voluntary-identity.md) | The hyperlocal map — cross-product correlation as a write-time shared-key contract (corridor→venue→event_type→event) under a voluntary-identity covenant; six base templates (worship/arts/sports/academic/volunteer/hobbyist) | Proposed | 2026-09-10 |
| [ADR-011](ADR-011-h3-resolution-by-signal.md) | H3 resolution by signal — res9 only for physical places (poster placement, live venue scans); res7 is the corridor and the corridor id that crosses to BigQuery/OER; shortlink clicks resolve to their event at the venue res7; exports res7 or coarser, sub-corridor rows rejected | Accepted — impl. in flight | 2026-10-01 |
| [ADR-012](ADR-012-secrets-by-trust-zone.md) | Secrets by trust zone — every secret in one zone (untrusted PR code, trusted CI, staging deploy, production deploy, org automation, runtime, people); shortest life that works (GitHub App tokens ≤1h, expiring API tokens ≤90d, versioned data keys); Doppler is the only writer, synced to GitHub environments never repo secrets; a per-repo secrets manifest checked in CI | Proposed | 2026-10-01 |
| [ADR-013](ADR-013-one-layer-map-for-every-map-surface.md) | One layer-map component draws every geographic map in the fleet; a registry gives each layer its order, step, meaning and privacy class (geometry, listing-count, people-count, oer-derived); each surface declares its audience and layers; streets only through OSE; stack written into the SVG as data | Proposed | 2026-11-25 |
| [ADR-014](ADR-014-one-visual-language-across-every-app-and-partner.md) | One visual language in every app and for every partner type (bars, events, schools, worship, government): the same tabs, chips, cards, buttons, Deeper Dive, More and UEC colours, one phone screen per tab; one navigation model (bottom bar, top tabs, drill in); only labels change; every block lives in the hub; skins never change blocks | Proposed | 2026-11-28 |
| [ADR-015](ADR-015-town-shaped-maps-are-recipes-of-res7-cells.md) | A town-shaped map is a recipe of res 7 cells with an outline; counts at res 7 only, whole cells, source floor then cell floor then add; one owner per cell (partition) or nest under rule E; overlap only for shapes and listings; town outlines are the free baseline; place data static via C2, no new edge; bleed as reach versus ownership is proposed, not yet approved | Proposed | 2026-12-03 |
| [ADR-016](ADR-016-oblivious-http-first-with-https-fallback.md) | Anonymous calls use Oblivious HTTP first on every network (Fastly relay, Cloudflare gateway) and fall back seamlessly to HTTPS; first page loads stay HTTPS; fallbacks counted, never silent; gateway key pinned from OSE's origin; limits for OHTTP calls stop keying on IP; no new data edge | Proposed | 2026-12-03 |
| [ADR-017](ADR-017-stripe-is-the-one-payments-processor.md) | Stripe is the one payments processor for every product; only the paying side pays, never anonymous attendees (named profiles only through ourAirwaves); hosted pages only, no Stripe script on OCR pages; subscription billing in ourAirwaves; OCR LLC is merchant of record and owns sales tax; no new data edge | Proposed | 2026-12-04 |
| [ADR-018](ADR-018-two-sign-ins-one-per-side-of-the-wall.md) | Two sign-ins, one per side of the wall (OSE-side apps; OW-side apps with OA), never joined; none for anonymous attendees; passkeys, we own the login, opaque id + brand + role only; owner and staff outside both; hand-off not in-page switch to plant a flag; Stripe with OA; three roads for code, config and assets, never people's data | Proposed | 2026-12-04 |
| [ADR-019](ADR-019-street-map-regional-archives-with-standby-copies.md) | Street map cut into regional archives, each with a locked standby copy in a separate bucket; Worker falls back per region (live, then standby, then hexagons only); alert when a region draws no streets; pinned long-lived build; owner-run loads, one region per dispatch; parked until the green hold lifts | Proposed | 2026-12-11 |

ADR series planned (fleet scope, not yet written — numbers are provisional and
assigned at write time per the Numbering rule below):

- Self-hosted runner pool as the single CI runtime (fleet rule from `feedback_self_hosted_only.md`)
- Security-first test pyramid: every product runs the same pyramid; security gates before lint
- `@ocr/flags` shared package as the runtime-binding contract surface for the Brain `flags-contract.yaml`
- Two-axis tier model: sponsor pricing (local/mid/premium) × flag presets (free/mid/enterprise) — never merged

## Numbering

Fleet ADRs are numbered independently from per-repo ADRs. This is intentional — the two sequences track different scopes:

- OSE ADR-001 is "Anonymous-identity architecture" (OSE-scoped).
- OCR-docs ADR-001 is "Docs-as-code scaffold before code" (fleet-scoped).

There is no collision because the path disambiguates: `ourSharedEvents/docs/adr/ADR-001-*.md` vs `OCR-docs/docs/adr/ADR-001-*.md`.

Numbers are assigned at write time, never reserved. Once an ADR is on `main`, **its number never changes**, even if it's later superseded or deprecated.

### Qualified IDs

A reference to an ADR outside its own file names its scope as well as its number: `<scope>:ADR-NNN`.
`fleet:ADR-NNN` is an ADR in this directory (`OCR-docs/docs/adr/`), and `ose:ADR-NNN` is one in `ourSharedEvents/docs/adr/`.
The scope is lower-case and the number is exactly three digits, so `fleet:ADR-002` and `ose:ADR-002` are two different decisions.
The scopes and where each one's ADRs live are listed under `adr_scopes` in `ocr-docs-brain/product-registry.yaml`.
The qualifier changes no number and no filename; it only says which sequence a reference means.

### Declaring the invariants an ADR is enforced by

The link between an ADR and a brain invariant is a two-sided edge: the invariant lists the ADR in `references.adr` as a qualified ID, and the ADR names the invariant.
The canonical declaration is one header line, within the first 30 lines of the ADR: `**Enforced-by:** invariant #N, #M`.
Every `#N` on that line is read as an invariant number, so keep PR or ticket numbers off it.
An ADR that no invariant enforces says so with a reason instead: `**Enforced-by:** none - <one-line reason>`.
OSE's existing `## Enforced by invariants` section, whose bullets start `- **Invariant #N`, is also read.
An `Invariants touched:` header bullet is not read: it names invariants an ADR touches or sources, not ones it is enforced by.
No other text in an ADR counts, so a passing mention of an invariant number in the body is never an edge.
`ocr-docs-brain/scripts/check_adr_edges.py` checks both sides in the brain's CI; how it works is in `ocr-docs-brain/README.md`.

A new invariant from #30 on must carry an ADR in its `references.adr`.
The invariants and fleet ADRs that predate this rule and have no edge yet are listed in `ocr-docs-brain/adr-edge-ratchet.json`, and a reviewer rejects any change that adds an entry to it.
The check itself only stops invariant ids above `frozen_max_id` from joining the list; it does not compare either list with the base branch.

The Status table above is hand-maintained and is a known copy of the ADR headers, so the `**Status:**` line in each ADR file wins where the two disagree.

## When to write a FLEET ADR (not a per-repo one)

Write a fleet ADR when the decision satisfies **at least two**:

1. It applies to two or more product repos in the fleet.
2. It defines a pattern that new product repos must follow at creation.
3. It governs a shared package (`packages/*`), shared CI workflow, or shared brain contract.
4. It encodes a cross-cutting concern (security posture, runner model, identity-mode taxonomy, pricing model).
5. It supersedes or modifies an existing fleet-level decision.

If the decision only affects one repo, write a per-repo ADR in that repo's `docs/adr/` directory.

## When NOT to write any ADR

- Bug fixes (even fleet-wide ones).
- Library upgrades that don't change the integration surface.
- Per-product features (those go in `<repo>/docs/features/`).
- Anything the Linear ticket + PR description already captures adequately.

## Template

Copy [`template.md`](template.md) when starting a new fleet ADR. MADR (Markdown Any Decision Record) format throughout — same format as per-repo ADRs so they are interchangeable in tooling.

## Lifecycle

| Status         | Meaning                                                                                                                                                |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Proposed**   | Drafted but not yet implemented. Most ADRs skip this state because we record decisions as they ship.                                                   |
| **Accepted**   | The decision is in effect. The corresponding code, gates, and brain contracts are live.                                                                |
| **Deprecated** | The decision is no longer the recommended approach but is still in effect (e.g., legacy code hasn't been migrated yet). New code should not follow it. |
| **Superseded** | A later ADR has replaced this one. Mark the new ADR's number in the `Status` line: `Superseded by ADR-NNN`.                                            |

Accepted ADRs are immutable except for the Status line. To change a decision, write a NEW ADR that supersedes the old one. The historical record is preserved.

## Process for adding a new fleet ADR

1. Identify the decision while it's fresh.
2. Run the "should this be a FLEET ADR?" criteria above. If ≥ 2 apply, proceed.
3. Copy `template.md` to `ADR-NNN-kebab-case-title.md`. The number is `1 + max(existing ADR numbers in THIS directory)`.
4. Fill out all sections. Spend the most words on Alternatives Considered + Consequences.
5. Cross-link from the relevant code, brain invariant, standard, or doctrine memory file back to the ADR.
6. Update the Status table at the top of this README.
7. Land in a focused docs PR — not bundled with feature work.

## Migration note (2026-05-15)

The previous `OCR-docs/docs/decisions/OCR_ADR_001_repoScaffold.md` (camelCase, parallel format) has been migrated to this directory as `ADR-001-docs-as-code-scaffold.md` in MADR format. The original file is removed. This closes gap G9 in `CURRENT_STATE_INVENTORY.md` and aligns the fleet on a single ADR convention.

`OCR_DECISION_mockDataProvider.md` in `docs/decisions/` is **not** an ADR — it remains as a decision record under that name pending its own migration assessment.
