# OER Aggregation Boundary Specification

**Document ID:** OCR-ENF-24
**Status:** Ratified — 2026-08-02. Amended 2026-10-04 by decision A1 (section 4.1.1): a decision and rule, not yet live behaviour.
**Owner:** OurCommunityRituals LLC (org-level)
**Scope:** All OCR product repos — OSE, OW (WKRP), OA (OAW), OSM
**Related Linear:** OSE-390 (F5c); OSE-1614, OSE-1615, OSE-1617 (decision A1)

---

## 1. Purpose and scope

This document defines the **OER Aggregation Boundary**: the precise contractual seam between OurEventRings (OER) and every product that feeds it. It specifies what may cross, what may never cross, how it crosses, and who governs changes.

OER is the BigQuery RAG (retrieval-augmented generation) intelligence layer for the OCR org. It answers cross-product questions that no single product database can answer alone. Its integrity depends on a strict, audited boundary: products emit qualifying data into OER; OER ingests and answers; products never query each other's databases directly.

**This document is the single source of truth for that boundary.** Every architectural decision that touches cross-product data flow must be reconcilable with the rules here or must update this document via a PR to `ourCommunityRituals/OCR-docs` before the code lands.

---

## 2. The boundary defined

```
┌─────────────┐    emit (HTTP / batch)    ┌─────────────────────┐
│   OSE       │ ─────────────────────────▶│                     │
│   OW/WKRP   │ ─────────────────────────▶│   OER (BigQuery)    │
│   OA/OAW    │ ─────────────────────────▶│   RAG + Analytics   │
│   OSM       │ ─────────────────────────▶│                     │
└─────────────┘                            └─────────────────────┘
       │                                            │
       │ ◀──────── cross-product answers ───────────┘
       │             (OER API only)
       │
       │ ✗  direct DB query (prohibited)
       │ ✗  Worker service binding (prohibited)
       │ ✗  module import (prohibited — Invariant #22)
```

**Every link between products is listed in `ocr-docs-brain/data-edges.yaml`** (added 2026-11-24), with its status and what enforces it. That list is an index; the rules for what may cross stay in this document.

**The boundary is unidirectional at the data layer.** Products push qualifying data to OER. OER answers cross-product questions. Products consume OER answers through OER's own API — they never bypass OER to reach a sibling product's database.

The **documented exceptions** at the HTTP layer are the four seams between ourSharedEvents and ourWKRP that Invariant #22 permits (owner, 2026-11-24): E5, the music read `GET /api/events/:id/music` (WKRP exposes; frozen; its served side is tested in ourWKRP, and the Pact that OSE-423 names was not found on 12 Dec 2026); E6, the SharedReport batch `POST /api/v2/events/shared-reports/batch` (OSE exposes, behind a fail-closed service token); E7, the private showcase's public reads of OSE, staging only; and E8, the vote link, which sends OSE a song label only and keeps every vote on OSE and on site (OSE ADR-040 decision 12). Each is described in `ocr-docs-brain/data-edges.yaml`. No new HTTP seam may be opened between product repos without a brain PR that adds it to `data-edges.yaml` and to Invariant #22's `permitted_seams`; level 2 of the brain tests fails when the two disagree.

---

## 3. Privacy classes — what qualifies for OER emission

Every field that crosses into OER must be classified before it emits. There are two qualifying privacy classes and one disqualifying class.

### Class A — Anonymous-by-construction (OSE class)

Data qualifies if it carries no identifier that can, alone or in combination with other OER-resident fields, be linked to a natural person.

| Qualifying property | Requirement |
|---------------------|-------------|
| IDs | `anon_` prefixed, opaque, no session-to-person linkage |
| Timestamps | Bucketed to hour-level minimum (no sub-hour resolution) |
| Location | Corridor-level (`corridor_id`) for every count; no exact lat/lon. One exception, decision A1 (section 4.1.1): the event identity keys `venue_canonical_id` and `event_correlation_id` may sit on the event index row of a *listed* event. They are keys, not locations, and no count carries them. |
| Aggregates | Counts only; no individual-row payloads |
| Behavior | Scan codes, form type, party size — never free-text content |

### Class B — Named-with-explicit-voluntary-attribution (OW/WKRP class)

Data qualifies if the user explicitly opted into named participation and the consent record is present in the source system.

| Qualifying property | Requirement |
|---------------------|-------------|
| Identity fields | Must be tied to an active, non-revoked consent record |
| Attribution | `voluntary_attribution: true` flag must be present in the source row |
| Scope | Scoped to the specific curation event — no profile-wide aggregation without a separate consent record |

### Class X — Disqualified (never emits)

| Disqualified data | Reason |
|-------------------|--------|
| Raw email addresses | PII; not anonymous-by-construction |
| IP addresses (raw or hashed with weak pepper) | Re-identifiable |
| Free-text form responses | Uncontrolled PII surface |
| `FORMS_DB` rows of any kind | Identified-user surface; OSE Invariant #1 |
| Cross-tenant join results | Violates Invariant #9 tenant isolation |
| Any field lacking a declared privacy class | Disqualified until classified |

---

## 4. Emission contract per product

### 4.1 OSE — OurSharedEvents (anonymous class)

OSE emits **aggregate behavioral data only**. No individual-row payloads cross the boundary. Every emitted field is Class A.

| Emission dataset | Fields | Granularity | Privacy gate |
|-----------------|--------|-------------|--------------|
| Event index | `event_id`, `brand_id`, `corridor_id`, `status`, `start_date`, `end_date`, `legal_clearance_tier`; and, for listed events only, `venue_canonical_id`, `event_correlation_id` (decision A1, section 4.1.1: not yet emitted; null for an event that is not listed) | Per event | No PII; no location below corridor. The two keys are identity keys for an event, never coordinates, and are allowed on this row only |
| Scan aggregates | `event_id`, `uec_code`, `hour_bucket`, `count` | Per event × code × hour | Hour-bucket enforced |
| Form submission counts | `event_id`, `form_type`, `hour_bucket`, `count` | Per event × form type × hour | Count only — no anon_id |
| Poster deployment signals | `event_id`, `corridor_id`, `deployment_count` | Per event × corridor | No exact lat/lon |
| Sponsor tier signals | `event_id`, `sponsor_tier`, `sponsor_area`, `active_count` | Per event × tier × area | No sponsor identity |
| SharedReport summary | `event_id`, `total_scans`, `total_registrations`, `avg_rating` | Per event | Aggregate only |
| Corridor flow (NCR, proposed, section 4.1.2) | `week`, `source_cell`, `destination_cell`, `uec_code`, `scans` | Per week × source res 7 cell × destination res 7 cell × event type | Not yet emitted. Scans on posters only; each part floored, row under 5 withheld, rounded down to 5; no person-level field |
| Corridor check-ins (saturation "action" input, proposed, section 4.1.3) | `period`, `cell`, `uec_code`, `checkins`, `events_contributing` (band) | Per week or season × res 7 cell × event type | Not yet emitted. Derived total built inside OSE from check-ins; no `FORMS_DB` field crosses; each event's part floored; at least 3 events and 2 organizers (3 for a season), no organizer above 80%; row under 5 withheld, rounded down to 5; leftover rule (OSE ADR-026 rule E) |

**Fields that may never emit from OSE:**
- `anon_id` (individual anon visitor identifiers)
- `lat` / `lon` below corridor resolution
- `venue_canonical_id` or `event_correlation_id` on any dataset other than the event index row of a listed event (section 4.1.1)
- Any count at event grain or venue grain (section 4.1.1)
- Any `FORMS_DB` field
- `email_hash`, `email_encrypted`
- `ip_hash`
- Free-text survey content (even via `comment_length`)

### 4.1.1 Decision A1 (PO, 2026-10-04): event identity keys on the event index row

**Status of this subsection:** a decision and a rule. It is **not** current behaviour. Neither key exists in OSE yet and neither is emitted. `OSE-1615` computes and stores them as columns on OSE's `events` table (and publishes the normalisation and hash fixtures). `OSE-1617` adds them to the event index row (the `events_backup` export), adds an allowlist for exactly these two names on that row, and adds a gate that fails on any other venue-grain field. Nothing emits either key until both stories have merged and the pre-conditions in OSE's tracking plan (`ourSharedEvents/.telemetry/tracking-plan.md`, Decision 4) are met, including the Dr of Security sign-off, which is **pending** at the time of writing.

The rule:

1. **Two keys, exactly these names:** `venue_canonical_id` and `event_correlation_id`. No other venue-grain or event-identity field is added by this decision.
2. **Listed events only.** Both are present on the event index row of a *listed* event and null for any other event. "Listed" is OSE's own rule for what appears on the public list and map.
3. **Event index row only.** Neither key may appear on any scan, form, poster, sponsor, SharedReport, returns, density or series dataset.
4. **Counts stay at corridor grain.** No count is emitted at event grain or venue grain. Rows in section 4.1 that list `event_id` next to a count are the 2026-08-02 contract ceiling; they are not emitted at event grain while this rule stands. Emitting any per-event count needs its own decision (called A2 in the tracking plan, not chosen) with its own floor, rounding and no-subtraction design, and a revision of this subsection.
5. **The returns export is untouched.** It stays at corridor x event type x pool with floored and rounded counts, and its venue tag stays the corridor-aggregate sentinel.
6. **No person-level field.** The keys identify an event and a place, never a visitor. `anon_id`, `anon_id_hash` and every `FORMS_DB` field remain Class X.
7. **Server-computed, coordinate-free.** The keys are computed by OSE, never supplied by a client. The hash input contains no coordinates and no res-9 cell, and a key is null when any input is missing.
8. **Classification (section 8, step 1):** Class A, as identity keys of an event. The event id and title already cross on the same row, so this adds a venue hash and a night hash, not a new kind of data.
9. **Not retracted.** A key already exported is not withdrawn if the event is later unlisted. That is accepted and recorded here.

How OW uses it: OW joins its events to OSE's by these two keys and brings its own counts. OSE sends no per-event counts for it to join. Per-venue and per-night counts for chambers and leagues are produced inside OSE (admin and SharedReport), not in OER.

Still to do before this is live behaviour, none of it in this document: the `events_backup` schema change, the allowlist and the L0 gate (`OSE-1617`), and the `architectural-invariants.yaml` `enrichment_history` entry required by section 8, step 3, which belongs in the `OSE-1617` product PR together with the emission contract test (section 8, step 4).

### 4.1.2 Proposed amendment: weekly corridor flow for the NCR layers (OSE-2216)

**Status of this subsection:** proposed, awaiting the PO's review. It is **not** current behaviour, and nothing emits this row until the PO approves this amendment and OSE-2216 merges with its contract test.

Why: the Node, Corridor and Ring layers (OCR_VISION section 9, OSE ADR-009) need scan traffic between corridors over time. ourEventRings already computes them from rows of exactly this shape (ourEventRings PR #4, OSE-2215). The PO ruled on 2026-11-23 that OSE counts traffic per QR code, never people.

The rule:

1. **One new dataset, exactly these fields:** `week` (the Monday that starts it), `source_cell` (the H3 res 7 cell where a poster hangs), `destination_cell` (the res 7 cell of that poster's event), `uec_code`, `scans`.
2. **Corridor grain on both ends.** Both cells are res 7. A finer cell is rejected, never trimmed (OCR_VISION section 9). Rule 4 of section 4.1.1 holds: no event id, venue key or event key is on this row, so no count is at event or venue grain.
3. **Scans on posters only.** The source is OSE's `scan_placement_events` (a poster id and an hour). No phone id, cookie, user agent, return or distinct-visitor count is read, and none crosses. `corridor_density_baseline` and the returns export are not inputs.
4. **Floored from published parts (OSE ADR-026 rule B).** Each part, one poster in one hour, is floored before any sum (`floorTotalOfParts`); a row whose total is under 5 is withheld, and every emitted `scans` is rounded down to a multiple of 5.
5. **Append only.** One set of rows per week, never rewritten, so trends can reach back as far as the data goes.
6. **Readers.** Under OSE ADR-026 rule A, which is still proposed, readers are internal and named. A public page may show only shapes derived from these rows, never a count (PO, 2026-11-23: the /map layers show shapes only; numbers stay in the admin corridor view).
7. **Classification (section 8, step 1):** Class A, aggregate. The same flows are already computed and floored inside OSE for the admin corridor dashboard (`/api/v2/admin/dashboards/corridor`, OSE-1656).

Still to do before this is live behaviour, none of it in this document: the OSE export job and its emission contract test (section 8, step 4) in OSE-2216, and the `architectural-invariants.yaml` `enrichment_history` entry (section 8, step 3) in that product PR.

### 4.1.3 Proposed amendment: corridor check-in totals, the "action" input (OSE-2259)

**Status of this subsection:** proposed, awaiting the owner's review. It is **not** current behaviour. Nothing emits this row until the owner approves this amendment, OSE ADR-026 rule E (event-time windows and the leftover rule) is accepted, and OSE-2259 merges with its contract test.

Why: the saturation model needs what people *did* (checked in) beside what they *looked at* (poster scans, section 4.1.2), kept as separate inputs. Today the NCR layers read poster scans only, so the methodology's primary signal is missing.

What changes in the rules: one derived total leaves OSE. It is computed inside OSE from `FORMS_DB` check-in rows. **No `FORMS_DB` field, row, key or id crosses.** Every `FORMS_DB` field stays Class X (section 3, section 4.1 never-emit list, section 5). This subsection adds one exception: a corridor-grain total that is built and floored inside OSE before it leaves.

The rule:

1. **One new dataset, exactly these fields:** `period` (an ISO week, or a season for sparse corridors; OER fixes week or season per cell before the season starts, by the cell's place class, and a cell never switches mid-season), `cell` (H3 res 7), `uec_code`, `checkins`, `events_contributing` (a band: 3-4, 5-9 or 10+, never an exact number).
2. **Corridor grain only.** `cell` is res 7. No event id, venue key, event key, brand id or time finer than the period is on the row, so rule 4 of section 4.1.1 holds: no count is at event or venue grain.
3. **Who must contribute.** A row is withheld unless all of these hold:
   - at least 3 events;
   - at least 2 distinct organizers (brands under one owning ourAirwaves account count as one organizer); a season row needs at least 3;
   - no single organizer holds more than 80% of the row's floored total.

   The security director sets these numbers and may raise them, never lower them.
4. **Floored from parts, then rounded.** Each event's check-in count for the period is a part, floored to 0 below 5 before the sum (OSE ADR-026 rule B, `floorTotalOfParts`). A row whose total is under 5 is withheld. Every emitted `checkins` is rounded down to a multiple of 5.
5. **Leftover rule across every surface (OSE ADR-026 rule E).** A row is emitted only if its exact total, minus the exact totals already shown inside it on any surface (the organizer's report, a series, a portfolio, a sponsor view, a SharedReport, another export), is 0 or at least 5. Periods are fixed and nested. There are no sliding windows, and a row once emitted is sealed.
6. **No row-level join across the two databases.** Per-event check-in counts are totalled inside `FORMS_DB` first. Only those totals (event id and count) meet the event's cell from `DB`, and only inside the export job. No check-in row is ever joined to a `DB` row, and the event id stops at the job.
7. **No person-level field and no repeat measure.** Distinct people, returns, the anonymous id, its hash and per-person sequences are never read for this row, and none crosses. A check-in is counted as an action at an event, not as a person.
8. **Readers.** Internal and named (OSE ADR-026 rule A). A public page shows shapes only, never a count (owner, 2026-11-23).
9. **Classification (section 8, step 1):** Class A, aggregate, a derived total. It is never a `FORMS_DB` field.

Derived on the OER side, never emitted: dedication, meaning check-ins per 100 poster scans per cell and period. It is shown only when both sides are at least 5 after flooring, and it is never a difference of two counts.

Still to do before this is live behaviour, none of it in this document: OSE ADR-026 rule E accepted; the OSE export job, its emission contract test and a born-red subtraction test (section 8, step 4) in OSE-2259; the `architectural-invariants.yaml` `enrichment_history` entry for invariants #1 and #17 (section 8, step 3) in that product PR; and a gate that fails if any `FORMS_DB` column name appears in the export.

### 4.2 OW / WKRP — OurWKRP (named-with-attribution class)

OW emits **voluntarily attributed curation signals** only. The consent record must pre-exist in OW's source system before any attributed field qualifies.

| Emission dataset | Fields | Granularity | Privacy gate |
|-----------------|--------|-------------|--------------|
| Curation signals | `event_id`, `curator_id` (opaque handle), `music_tag`, `timestamp_bucket` | Per curation event × tag × hour | `voluntary_attribution: true` required |
| Community engagement | `event_id`, `engagement_type`, `count` | Per event × type | Aggregate only; no curator_id at aggregate level |
| Named profile signals | `profile_id` (opaque), `ritual_tags[]`, `consent_scope` | Per active consent record | Revocation must propagate to OER within 24 h |

**Fields that may never emit from OW:**
- Raw usernames or display names
- Email addresses
- Any field linked to a consent record that has been revoked
- WKRP × OSE cross-table join results

### 4.3 OA / OAW — OurAirwaves (deployment signals)

OA emits **deployment-tier telemetry** only. No client data crosses the boundary — OA is the white-label deployment layer, so its OER contribution is structural, not behavioral.

| Emission dataset | Fields | Granularity | Privacy gate |
|-----------------|--------|-------------|--------------|
| Deployment registry | `deployment_id`, `corridor_id`, `tier`, `activation_date` | Per deployment | No client PII |
| Ritual adoption signals | `corridor_id`, `ritual_type`, `period_bucket`, `instance_count` | Per corridor × ritual × month | Aggregate only |

OA emission is **deferred until OAW is active.** The contract is defined here so the boundary is locked before implementation begins.

### 4.4 OSM — OurSharedMagnets (API usage telemetry)

OSM emits **API usage and ritual telemetry** only. It is the developer/franchise API layer; its OER contribution helps OER answer "which rituals are scaling across deployments."

| Emission dataset | Fields | Granularity | Privacy gate |
|-----------------|--------|-------------|--------------|
| API usage by ritual | `api_key_hash` (opaque), `ritual_type`, `period_bucket`, `call_count` | Per key × ritual × day | Hash only — no raw API key |
| Franchise adoption | `franchise_id` (opaque), `corridor_id`, `deployment_tier`, `active_since` | Per franchise | No operator PII |

OSM emission is **deferred until OSM is active.**

---

## 5. Prohibited patterns — what may never cross

The following are unconditional prohibitions. No story, no shortcut, no "just this once" exception is valid without a brain PR that **explicitly revises this section** — not a comment, not a Slack message, a merged PR.

| Prohibited pattern | Invariant that enforces it | Why |
|-------------------|---------------------------|-----|
| Direct D1 binding to a sibling product's database | Invariant #17 (oer_emission_boundary) | Bypasses all privacy gates; allows raw row access |
| Worker-to-Worker service binding across product repos | Invariant #17 | Opens RPC channel that proxies raw DB access |
| Module-level `import` / `require` across repo boundary | Invariant #22 (cross_repo_import_isolation) | Code coupling destroys the isolation architecture |
| New HTTP seam between product repos (undocumented) | Invariant #22 | Every seam must be named, frozen, and Pact-tested |
| Emitting a `FORMS_DB` field to OER | Invariant #1 (anonymous_id) | Identified-user surface — destroys OSE's anonymous guarantee |
| Emitting sub-hour timestamps | Invariant #4 (ncr_data_accumulation) | Fine-grained timing enables behavioral fingerprinting |
| Emitting individual anon_id rows | Invariant #1 | Longitudinal tracking across events |
| Emitting `venue_canonical_id` or `event_correlation_id` outside the event index row of a listed event, or any count at event or venue grain (section 4.1.1) | Invariant #17 (gate to be added by the story that emits the keys) | Keeps decision A1 to identity keys on event rows; a keyed count would be a venue-grain or event-grain measure |
| Cross-tenant join before emission | Invariant #9 (tenant_isolation) | Join bypasses brand isolation; exposes one brand's data to another's OER slice |
| OER answering a query by proxying a direct DB call back to a product | (architectural) | Negates the decoupling; products become dependent on OER's internals |

---

## 6. Emission mechanism

### 6.1 Permitted mechanisms

| Mechanism | When to use | Notes |
|-----------|------------|-------|
| **Scheduled HTTP export** | OSE → OER ingest endpoint; runs as a Cloudflare scheduled Worker job | Preferred for OSE aggregate exports; no persistent connection required |
| **BigQuery load job (batch)** | OW / OA / OSM batch telemetry | GCS staging area → BigQuery load; latency-tolerant |
| **Cloudflare Queues** | Near-real-time OSE scan aggregate streaming | Queues → OER ingest Worker → BigQuery; decoupled, durable |

### 6.2 Prohibited mechanisms

| Prohibited | Reason |
|-----------|--------|
| Direct D1 → BigQuery connector (no Worker intermediary) | Bypasses the privacy qualification gate; raw rows cross unfiltered |
| Worker service binding between OSE and OER ingest | Prohibited by Invariant #17 |
| Shared database instance accessed by both a product and OER | No shared mutable state across the boundary |
| OER reading from a product's D1 via the D1 HTTP API | Treated equivalently to a direct binding — prohibited |

### 6.3 Pre-conditions for OSE emission activation

OSE emission to OER is **not yet active**. Before the first byte crosses:

- [ ] OER BigQuery project provisioned with OSE-specific dataset and schema
- [ ] OSE emission endpoint implemented (Cloudflare scheduled Worker job)
- [ ] Privacy qualification gate code-reviewed against §3 of this document
- [ ] Pact-style contract test for the OSE → OER emission schema (field names, types, absence of Class X fields) in CI
- [ ] Brain enrichment_history entry written documenting activation date and PR refs
- [ ] `status_summary` in `architectural-invariants.yaml` updated to reflect OER emission live

---

## 7. OER ingestion model — what questions OER answers

OER answers cross-product questions that no single product database can answer. It does **not** serve as a query proxy for individual products. If a question can be answered within one product's own data, it must be answered there.

### Cross-product questions OER is designed to answer

| Question | Required datasets |
|----------|-----------------|
| Which corridor types produce the highest ritual retention? | OSE scan aggregates + OW curation signals + OA deployment signals |
| What sponsor tier mix correlates with highest SharedReport scores? | OSE sponsor signals + OSE SharedReport summaries |
| Which ritual formats scale across franchise deployments? | OSM franchise adoption + OA deployment registry |
| Voluntary community attribution trajectory over time | OW named profile signals (Class B only) |
| Cross-corridor ritual diffusion pattern | OSE event index + OA deployment registry |
| Where does each place class settle (saturation: does adding events stop raising show-up)? | OSE corridor flow (4.1.2) + OSE corridor check-ins (4.1.3) + OSE event index + place reference data (7.1) |

### Questions OER must refuse to answer

| Refused question | Reason |
|-----------------|--------|
| Identity of a specific anon_id | Prohibited — Class X |
| Which specific person attended which event | Prohibited — Class X |
| Email address or contact info of any attendee | Prohibited — Class X |
| Raw event rows from a specific brand (cross-tenant) | Prohibited — Invariant #9 |
| Any query whose answer exposes a FORMS_DB field | Prohibited — Invariant #1 |
| A ranking or score of a named venue or brand, used to steer sponsors or buyers | Prohibited — the floor protects people, not venues (owner, 2026-12-02) |
| Any output finer than the corridor (res 7) cell for anyone but the venue's own admin | Prohibited — place grain stays at the corridor |
| A trend or forecast sold to, or tuned for, a paying customer before noise rules exist | Prohibited — OSE ADR-026 rule A |
| Any use of OER output to change what an attendee sees or is offered | Prohibited — no personalisation, at any tier |

### 7.1 Place reference data (static; no data edge, one code edge)

OER may hold public reference tables that describe **places, not people**. They come from outside every OCR product, so the source itself is not a data edge. The one package that carries them to OSE and OER is code edge C2 in `data-edges.yaml`. They follow these rules:

1. **Two tables only, for now.** Both come from new outside sources, US Census ACS and USDA RUCA. They are downloaded when the table is built, never called at run time.
   - **Population per res 7 cell:** the US Census American Community Survey (ACS) block-group population and land area, keyed by H3 res 7 cell. This is the same table OSE ADR-025 (proposed) defines for density-aware resolution.
   - **Urban-to-rural class per res 7 cell:** the USDA Rural-Urban Commuting Area (RUCA) code of the census tract that holds most of the cell's land area.
2. **One home, shared as code.** The tables live in the hub as one pinned package (edge C2 in `data-edges.yaml`). OSE and OER each read it through their `.ocr-hub-ref` pin, never from each other's repo (invariant #22). Each table is generated by a script and stamped with its vintage. A new vintage arrives only by a hub PR and a pin bump.
3. **Place classes.** OER groups RUCA codes into four comparison classes: city core, suburb, small town and rural. The grouping is a provisional setting, reported as provisional, and it changes only by PR.
4. **Nothing about people joins it.** The tables join to OCR data only at res 7 cell grain, and only to rows already floored under section 4. They never join to an event, venue, brand or person.
5. **Fails closed.** A cell missing from a table counts as the sparsest class, never the densest. This is chosen for privacy, because the sparsest class gets the coarsest cells. It must not be flipped to improve accuracy.

---

## 8. Governance — adding a new emission field

Every new field added to an OER emission dataset must follow this process. No exceptions. The PR that adds the field to application code must contain all of the following:

### Step 1 — Classify the field

Assign it to Class A (anonymous), Class B (named-with-attribution), or Class X (disqualified). Disqualified fields may not proceed. Document the classification in the PR description.

### Step 2 — Update this document

Add the field to the relevant table in §4. State the granularity and the privacy gate. The PR to `ourCommunityRituals/OCR-docs` must be merged or open as a linked PR before the application code lands in `main`.

### Step 3 — Update `architectural-invariants.yaml`

Add an `enrichment_history` entry to the affected invariant (typically #17 or #22) documenting:
- `date` of the change
- `field_name` and `privacy_class`
- `rationale`
- `pr_refs` (both the product PR and the OCR-docs PR)

### Step 4 — Add or update the emission contract test

The CI for the emitting product must contain a test that asserts the field is present in the emission payload AND that no Class X field is co-emitted. No field ships to OER without a test that would catch a future regression.

### Step 5 — Review against the prohibition matrix (§5)

Confirm the field does not appear in any row of the prohibited patterns table. If it does, the PR must update §5 and carry an explicit architectural decision record in `docs/adr/`.

---

## 9. Invariant matrix

| Rule | Invariant | Enforcement mechanism |
|------|-----------|----------------------|
| No cross-product D1 binding | #17 oer_emission_boundary | `oer-emission-boundary.invariant.spec.ts` — wrangler.toml binding shape gate |
| No Worker service binding | #17 | Same spec — `[[services]]` stanza prohibition |
| No module-level cross-repo imports | #22 cross_repo_import_isolation | `check-cross-repo-imports.sh` in `brain-contract-check.yml` |
| No new undocumented HTTP seam | #22 | Pact test required per seam; seam must be named in Invariant #22 references |
| No FORMS_DB field emits | #1 anonymous_id | OSE anonymous ID invariant; DataProvider never exposes FORMS_DB |
| Hour-bucket minimum on timestamps | #4 ncr_data_accumulation | Enforced in OSE `mock-data.ts` fixture convention; to be enforced in emission gate |
| No cross-tenant join before emission | #9 tenant_isolation | Structural + runtime isolation gate (tenant-isolation.invariant.spec.ts) |
| OER answers only via its own API | #17 (architectural) | No mechanism exists to bypass — enforced by the absence of cross-product bindings |

---

## 10. Change log

| Date | Change | PR | Author |
|------|--------|----|--------|
| 2026-08-02 | Initial ratification — full boundary contract, 4 product emission contracts, prohibition matrix, governance protocol | OCR-docs PR #72 | OCR co-architect |
| 2026-10-04 | Amendment, PO decision A1: event identity keys `venue_canonical_id` and `event_correlation_id` allowed on the event index row of listed events only; counts stay at corridor grain; no per-event or per-venue counts; returns export untouched. Edits the Location row (section 3), the event index row and the never-emit list (section 4.1), adds section 4.1.1 and one prohibition row (section 5). Decision and rule only; implemented by OSE-1615 and OSE-1617 | OCR-docs branch `docs/oer-boundary-a1` (draft PR) | Claude Code, for the PO |
| 2026-11-24 | Proposed amendment for OSE-2216: a weekly corridor flow dataset (source res 7 cell, destination res 7 cell, event type, scans on posters, floored and rounded to 5) for the NCR layers; no person-level field; counts stay at corridor grain. Adds one row to section 4.1 and section 4.1.2. Awaiting PO review | OCR-docs branch `claude/project-thread-boyi9m` (draft PR) | Claude Code, for the PO |
| 2026-11-30 | Proposed amendment, section 4.1.3: one corridor-grain check-in total (the "action" input, OSE-2259), built and floored inside OSE from `FORMS_DB` check-ins; no `FORMS_DB` field crosses; at least 3 events and 2 organizers per row (3 for a season), no organizer above 80%; leftover rule (OSE ADR-026 rule E). Proposed only; nothing emits | this PR | Claude Code (data scientist), for the owner |
| 2026-11-30 | Section 7.1: static place reference data OER may hold (ACS population per res 7 cell, shared with OSE ADR-025; USDA RUCA class per cell; four provisional place classes; missing cell = sparsest); one hub package, code edge C2; no data edge; a new question row in section 7. Part of OSE-2266 | this PR | Claude Code (data scientist), for the owner |
| 2026-12-02 | Four more refused questions in section 7 (venue or brand ranking to steer sponsors, output finer than the corridor cell, paid-customer trends before noise rules, attendee personalisation). Rule only; nothing emits | this PR | Claude Code, for the owner |

---

## 11. Pre-conditions for OER activation

OER does not exist as a deployed system yet. This document ratifies the boundary **before** implementation so that every product repo builds toward a known contract. Activation requires:

1. OER BigQuery project provisioned at the OCR org level
2. OSE → OER emission endpoint implemented and CI-tested (contract test per §8 Step 4)
3. OW → OER emission endpoint implemented and CI-tested
4. OER API defined and versioned (OER answers cross-product questions; OSE/OW never bypass it)
5. Linear epic created for OER activation with this document as the acceptance criteria reference
6. `architectural-invariants.yaml` Invariant #17 enrichment_history entry recording the activation date

Until these conditions are met, this document functions as a **pre-implementation contract** that governs how each product is built — not a description of live infrastructure.

---

*Canonical location: `ourCommunityRituals/OCR-docs/docs/architecture/OCR_ARCHITECTURE_oerAggregationBoundary.md`*
*Any copy of this document outside OCR-docs is informational only — this file governs.*
