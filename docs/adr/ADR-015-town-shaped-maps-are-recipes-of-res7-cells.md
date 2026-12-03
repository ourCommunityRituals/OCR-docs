# ADR-015: A town-shaped map is a recipe of res 7 cells; counts follow one owner per cell

> **Needs human review: edits `docs/adr/` (adds ADR-015 and one row in `docs/adr/README.md`).**
>
> Claims this PR adds, for the reviewer to check each against its evidence:
>
> 1. A town map is a named, versioned **recipe**: a set of res 7 cells, each with a role (core, edge, catchment), plus an outline polygon. (Decision 1.)
> 2. Counts are shown **only at res 7, whole cells, floor the source parts, floor each cell, then add, never prorated**. (Decision 2.)
> 3. For counts, each cell has **one owner by plurality** (partition), or recipes **nest** under rule E of OSE ADR-026 for people-count recipes. Only shapes and listings may overlap. (Decision 3.)
> 4. **Town outlines are the free baseline: the base map, free for everyone.** Matt's ruling, message `cmsg_01Mckjt4gq4cVKYEJcWE1uymMygR6LVSP8Z8xPK8ZA75ur` (3 Dec 2026). (Decision 5.)
> 5. **Proposed, not yet approved:** the bleed split (reach versus ownership). Matt has not answered it. (Decision 6.)
> 6. **Left open on purpose:** one public map that spans brands. (Open questions.)
> 7. Place data is static, versioned and PR-only through hub code edge C2; C2 (to: ose, oer) and boundary 7.1 must first be amended in a separate brain PR to add OW and a recipe table (stated as a prerequisite); **no new data edge**. (Decision 4.)
> 8. The measured numbers in Context, with a committed script and SHA-256-pinned inputs in `docs/adr/ADR-015-evidence/`.
> 9. **Follow-ups (proposed, not approved):** a four-layer stack (base outline, choice network, partner place layers, up through OW) with who sees each, its data, privacy rule and tier; and partner place layers, such as a sustainability map of local shops, as the reference use case: a layer on the free outline base map, counted by res 7 cell, self-hosted, partner brand generic until written permission. (Follow-ups.)

**Status:** Proposed
**Date:** 2026-12-03
**Deciders:** Matt (decisions 1 to 5 and 7, answered 3 Dec 2026, `cmsg_01Mckjt4gq4cVKYEJcWE1uymMygR6LVSP8Z8xPK8ZA75ur`); the bleed split in decision 6 is not yet decided
**Scope:** Fleet-wide
**Enforced-by:** none - proposed; nothing is built. Enforcement is named under Implementation Notes and added when the recipe table lands.

## Context

Matt asked for maps shaped like the towns people live in, made of H3 cells, with the six nodes (Blue Island, Beverly, Evergreen Park, Oak Lawn, Mt. Greenwood, Gresham plus Ashburn) and Sawyer, MI as the examples. He then said the value is at the edges, so neighbouring towns need to bleed into each other, and that national scale means a lot of processing for a lot of value.

The rules this must live inside already exist:

- hexMaps rule 1: public maps use res 7 or coarser. Rule 3: the floor is K=5, and a total is the sum of parts each floored at that signal's own source grain (OSE scans: the poster-hour; OW: per track and per hour; check-ins: per event and period, boundary 4.1.3 rule 4). Rule 4: "not enough yet" is a readiness state. Rules 6 and 7: no named/anonymous split, and no cross-product cell except from OER. Rule 10: server-rendered SVG, no client fetch.
- ADR-011: H3 resolution by signal. ADR-013: one layer-map component with a layer registry. ADR-025: density-aware, coarsest is safest. OSE ADR-026: floors, with rule B (`floorTotalOfParts`) and rule E (the leftover and nesting rule), still proposed.
- Brain invariants #1 (anonymous id), #2 (geo resolution), #5 (tier equity), #6 (inert monetization), #7 (aggregate only), #9 (tenant isolation), #25 (sponsor share covenant: size, slot and logo treatment uniform; paid frequency share allowed, subject to the guaranteed local floor and the premium cap) and #30 (honesty lexicon).

Real town boundaries do not follow the H3 grid. I measured how badly. Method: real polygons sampled on a grid of about 75 m by 78 m, each sample point assigned to an H3 cell with h3-js 4.5.0. The script, the pinned inputs (SHA-256) and the output are in `docs/adr/ADR-015-evidence/` and re-run with one command. An earlier session run gave 8 res 7 cells for Gresham + Ashburn and slightly different shares; the committed script is the record and its output is the table below. Areas outside this set of six were not counted:

| Area | Res 7 cells touched | Res 6 cells touched | Share of the area owned by its plurality res 7 cell set |
|---|---|---|---|
| Blue Island | 9 | 3 | 100% |
| Beverly | 6 | 3 | 83% |
| Gresham + Ashburn | 12 | 3 | 89% |
| Evergreen Park | 5 | 3 | 91% |
| Oak Lawn | 11 | 4 | 90% |
| Mt. Greenwood | 5 | 1 | 60% |

"Share owned" is the plurality-owner coverage at res 7, relative to these six areas only. Sources and the three-suburb caveat (ZIP polygons stand in for village limits, so their counts are generous) are in the evidence folder's README. The Gresham + Ashburn count includes three cells with only a few samples each. Res 6 is about 36 km², res 7 about 5.2 km², res 9 about 0.1 km² (H3 cell area; res 6 is 7 times res 7).

Two things follow. A town is several res 7 cells, so a count per town is a sum of floored cells. And a single cell can mix two towns (Mt. Greenwood's best cell holds only 60% of it), so a count for "this cell" cannot honestly be called one town's count.

The research behind this decision is the project's town-shaped-maps synthesis (six lenses folded into one); it is not part of this repo.

## Decision

1. **A town map is a recipe.** A recipe is a named, versioned set of res 7 cells, each with a role (core, edge or catchment), plus an outline polygon. The recipe is data; the one layer-map component (ADR-013) draws it as one more layer.
2. **Counts only at res 7, whole cells; source floor, cell floor, then add.** A count shown for a recipe is the sum of its cells' counts. Each cell count is itself built from source parts already floored at that signal's own source grain (hexMaps rule 3, `floorTotalOfParts`; the poster-hour is the OSE scan case, not a universal grain); the per-cell floor of 5 is applied on top of that and never replaces it, so two sub-floor parts of 3 in one cell stay 0, not 6. Recipe totals consume those floored cell counts. Counts are never prorated across a cell boundary. The outline polygon is drawn at any resolution but carries no numbers. The catchment carries no counts.
3. **One owner per cell for counts.** Cells are partitioned between recipes by plurality of area. Where a recipe needs a people count of a place nested inside another (a neighbourhood inside a town), recipes nest as a laminar family and the leftover follows rule E of OSE ADR-026. A cell has exactly one owner among recipes that do not nest; a containing recipe's total includes its nested recipes' cells by rule E (ancestor aggregation), and that is the only case where one cell feeds two people-count totals. Overlap between non-nested recipes is allowed only for shapes and listings, never for people counts. A cell that no recipe owns shows no recipe count.
4. **Place data is static, versioned and PR-only.** Recipes, outlines and catchments are reference data like boundary doc 7.1 and reach OSE and OW through the hub code edge C2. **Prerequisites, not done here:** C2 today lists `to: [ose, oer]` (data-edges.yaml, edge C2) and boundary doc 7.1 permits only the ACS and RUCA tables, so before any build a separate brain PR must add OW as a recipient and a recipe table to C2 and to 7.1. This ADR does not make that change. No new data edge is added. A catchment is declared or comes from public data; a later, optional, sealed seasonal poster-flow shape is allowed (boundary doc 4.1.2). A catchment is never inferred from where a person came from.
5. **Town outlines are the free baseline.** The outline of a town is the base map and is free for everyone. Paid tiers may add layers on top (invariant #5: tiers gate features, never privacy, counts or the required parts of a surface). Matt's ruling, `cmsg_01Mckjt4gq4cVKYEJcWE1uymMygR6LVSP8Z8xPK8ZA75ur`.
6. **Bleed is split into reach and ownership. PROPOSED, NOT YET APPROVED.** Matt has not answered this. The proposal: *ownership* (counts, partitioned, one owner per cell) is separate from *reach* (which events, listings and sponsors may show on a neighbouring town's map, which may overlap, and which carries no numbers). Named border strips are their own disjoint recipes. A sponsor's depth into a neighbouring recipe is chosen from the options the recipe offers, capped per recipe. A sponsor's depth into a neighbouring recipe never changes the covenant: size, slot and logo stay uniform, and the local floor and premium cap hold per recipe (invariant #25). Distance is never a weight on a share, and a recipe's depth option is never sold as a position. Each event shows on a neighbour's map only with per-event two-sided consent (invariant #6). A strip with fewer than 5 listings is reach only. If Matt rejects this split, decisions 1 to 5 stand without it.
7. **Dry runs come before any build.** Seven recipes (the six nodes and Sawyer) are drawn as dry runs against real cell data to test the rules; nothing ships until the dry runs are reviewed. Matt said yes to dry runs on 3 Dec 2026.

## Alternatives Considered

### Alternative A: Prorate counts by area across cell boundaries

Split a mixed cell's count by the share of each town in it.

**Rejected because:** it turns a floored count into an estimate that can be pushed under the floor or be re-derived by differencing two towns (invariant #7, rule 3). It also invents a precision the data does not have.

### Alternative B: Draw each town at the finest cell that fits (res 9)

Use res 9 cells to follow the real boundary closely.

**Rejected because:** res 9 is for physical placements only (ADR-011, invariant #2), and public maps are res 7 or coarser (rule 1). A res 9 count in public is a count of a single street.

### Alternative C: Use res 6 for every town

One coarser cell, 36 km², is safest for counts.

**Rejected because:** res 6 touches 1 to 4 cells per node in the measurement above and hides the town. Mt. Greenwood is one res 6 cell. The result is a map no one recognises as their town.

### Alternative D: Let recipes overlap freely for counts

Count a cell in every town that touches it.

**Rejected because:** the same person is counted into several towns and sums stop adding up. Two overlapping recipes differenced give the cells where they differ, a leak rule 3 exists to stop.

## Consequences

### Positive

- A town looks like the town, with the grid hidden behind the outline.
- Counts keep the floor with no new mechanism: the same `floorTotalOfParts` already specified.
- One component draws every recipe (ADR-013), so national scale is a data problem, not a code problem. Recipes are lazy, cached and share one base layer, so the cost scales with towns viewed, not towns existing.
- No new data edge: recipes ride C2.

### Negative

- A town's count can omit the part of it in a cell another town owns. Mt. Greenwood is the worst case measured: 60% owned in the best case of the six.
- Recipes need a human to maintain them and a PR for every change.
- A catchment cannot show who actually visits, only what was declared.

### Neutral

- Outlines may mix resolutions; counts may not.
- The multi-brand public map is open (below).

## Open questions

- **One public map spanning brands** is undecided (Matt, 3 Dec 2026). Left open here on purpose. Until it is decided, a recipe is drawn per brand surface, and no cell shows another brand's counts (hexMaps rules 6 and 7).
- **The bleed split** (decision 6) awaits Matt.
- **hexMaps wording:** one line to add later ("one grain per surface; nested follows rule E") so the standard and this ADR do not read as different.
- **OSE AGENTS.md invariant 3** still states an older resolution range than hexMaps rule 1 and ADR-011. That is a separate change that needs the 5+ loop review.

## Follow-ups

- **Reference use case: partner place layers (proposed, not yet approved).** Matt tied a sustainability map of green shops, recycling, composting and restaurants run by a Chicago nonprofit (message `cmsg_01Mckjt4gq4cVKYEJcWE1uymJ4YKtecMBw3BhmPcBsXqwu`, "this is where this neighborhood maps") to these maps. The shape it points at: a partner's places are one more layer in the layer registry (ADR-013), drawn on top of the free town-outline base map (decision 5), counted by res 7 cell as listings (decision 3 allows listings to overlap; a count under 5 shows as "Fewer than 5", and a strip with fewer than 5 listings is reach only, decision 6). Layers are self-hosted by us, with no third-party map embed and no visitor data sent to an outside host. The partner's brand stays generic in any public text until written permission exists.
- **What this does not settle:** whether the partner agrees at all; their data licence (none is stated on their page as far as the project has read, so permission comes first); whether a partner's place table needs its own entry in `ocr-docs-brain/data-edges.yaml` (an outside source is not an edge between two products, but it must be listed or ruled out before any import); and how well their map covers the South Side and the six nodes (the research fellow is checking).
- **Layer stack (proposed, not yet approved).** Matt described the neighbourhood work as a layering approach "from choice network up through OW" (messages `cmsg_01Mckjt4gq4cVKYEJcWE1uym7BovQrbXHcCRaTZvLMfWNL`, `cmsg_01Mckjt4gq4cVKYEJcWE1uym86KYPuf5XaReY3NnPTafp6`). Four conceptual groups, in this order from the ground up. A group is not one registry entry: each is backed by separately classified ADR-013 entries (group 2 holds both listing-count and people-count entries, which D3 gates differently), and the registry's validation covers a group only once its entries exist:

| # | Layer | Who sees it | Data it holds | Privacy rule | Tier |
|---|---|---|---|---|---|
| 1 | **Base: town outline** (recipe outline, decision 1) | Everyone | Geometry only; no counts | Geometry class; no cookies, no visitor data to outside hosts | Free for everyone (decision 5). Recorded 2026-11-28 in `tier-gates.yaml`: publishing your own map recipe is what Enterprise pays for; the base outline is not |
| 2 | **Choice network** (anonymous-class deployments, for example ourSharedEvents and ourSharedMagnets) | Public and organizers, per ADR-013 D3 | Listing counts and floored people counts by res 7 cell, from OSE's own aggregates | Counts only, never who; under-5 shows as "Fewer than 5"; no per-person row; the display shows no counts (OSE invariant 5) | Same counts at every tier (invariant #5); tiers add depth of report, never the floor |
| 3 | **Partner place layers** (for example a sustainability map of local shops), named generically | Public | Places as listings (name, category, cell), counted by res 7 cell | Listings only, never visitors; self-hosted with no third-party embed; partner brand generic until written permission; a strip with fewer than 5 listings is reach only (decision 6) | Proposed: free to view; partner's own listings free at the Free level; richer partner presentation is a feature tier, never a position bought in a rotation (invariant #25) |
| 4 | **Up through OW** (named-class deployments, for example ourWKRP / ourSharedMosaics and ourAirwaves) | The person; a public line only if they choose | Opt-in identity; the neighbourhood passport (stamps the person holds, saved to OW only if they choose); features by flag level | Never drawn on one map with layer 2's people counts (hexMaps rules 6 and 7: OSE and OW people share a cell only when OER produced it); no tracking across sites; the person owns and can erase their data | Free for the person; flag levels unlock features on OW, never privacy or erasure (invariant #5) |

Security and privacy are never tier-gated at any layer, and upsells stay low key: a plain "more depth available" line, never a blocked privacy feature, never a countdown. Layer 4 never feeds layer 2: OSE learns nothing about who has a passport. Identity class is a property of a deployment, not of a product: OCR_VISION says OSM and OA can each serve either class, so the names above are examples, not assignments. **Prerequisite, not done here:** ADR-013 D3 has no privacy class or audience contract for named passport records, so group 4 cannot be added to the registry until a separate change defines one for the OW side (who may see a stamp, what is stored, how erasure applies). Prices and which feature sits at Anchor versus Enterprise stay with Matt; this table records only what is already decided and marks the rest proposed.

- The two edge amendments named under Decision 4 (C2 to OW, and a recipe table in boundary 7.1) and the seven dry runs remain to be done.

## Implementation Notes

- Affected repos: OCR-docs (recipe data and standard), ourCommunityRituals hub (the layer registry and component, ADR-013), ourSharedEvents and ourWKRP (receive recipes through C2). Nothing is built.
- Brain invariants this relies on: #1, #2, #5, #6, #7, #9, #25, #30. None is changed.
- Enforcement to add when built: a test that every recipe cell is res 7, that no cell has two owners, that the sum of floored cells never reads below the sum of its parts, and that a recipe table row is reachable only through C2. Each is born red before it is trusted.
- Method for the numbers above: sample each polygon on a grid of about 75 m by 78 m, assign each point to an H3 cell with h3-js 4.5.0, count distinct cells at res 7 and res 6, and take the plurality cell's share. Re-derive before relying on them.
