# ADR-019: Cut the street map into regional archives, each with a locked standby copy, so a failure takes down one region and never the whole map

**Status:** Proposed. Parked until the green hold lifts (owner, 4 Dec). Nothing in it is built. The owner has not yet ruled on any "Open, for the owner" item below.
**Date:** 2026-12-11
**Deciders:** Owner (Matt). Dr of Security advises on who may write.
**Scope:** Fleet-wide (streets are read only through OSE, ADR-013; this ADR changes how OSE stores and reads them)
**Enforced-by:** none - proposed; the checks named in D6 become the enforcement when built

## Context

The street layer under the landing map is one United States PMTiles file, `us-20261206.pmtiles` (about 10 GB at zoom 14), in one R2 bucket that staging and production both read (OSE ADR-035, decision 2026-11-14; `docs/positioning/MAPPING-COST-STRUCTURE.md`, decision 4 "A layer needs tiles"). The Worker reads one key, `MAP_TILES_ARCHIVE`, and pins its etag (`lib/street-map.ts`).

On 11 Dec 2026 staging was found drawing hexagons only. Nothing was broken in code: the archive had never been loaded, because the load's storage sign-in was refused (401) on 10 Dec, as it had been on 21 Nov, and the Protomaps build window (about a week) was closing. The page fails soft, so nothing alerted anyone (`lib/street-map.ts`, "FAIL SOFT").

The owner, 11 Dec (cmsg_01Mckjt4gq4cVKYEJcWE1uymL2eqv1Ye5t6bae6N1ZLjHE and cmsg_01Mckjt4gq4cVKYEJcWE1uymDNymWtAdjMiUvriQxAzDSB): regional maps are possible from a support point of view; "in case there are issues I can have backup ready and only regions go down".

Rules this touches: one archive, one bucket, loaded once and locked (OSE ADR-035, cost structure 2026-11-14 entry); one archive per opened Worker object with an etag check (`lib/pmtiles.ts`); the street layer is server-drawn inline SVG (hex-map standard `OCR_STANDARD_hexMaps` rule 10, owner choice 2026-11-09); streets reach other apps only through OSE (ADR-013). Related: ADR-015 (town maps are res 7 recipes, no new edge).

## Decision (proposed)

- **D1. Regional archives.** Cut the US file into a small number of regional PMTiles files (boundaries are an owner choice, see Open 1), each under its own dated key, each cut with the existing `pmtiles extract --region` workflow and the existing top zoom 14. The one-US-file load is the first, and stays the fallback until regions are proven.
- **D2. A standby copy of each, locked.** Each region has a second object, under a `standby/` prefix, in a **separate bucket** (not just a separate key), locked against change and delete exactly as the live object is (ADR-035). Standby is the byte-identical file, checked by size and SHA-256 recorded at load.
- **D3. The Worker picks per region, then falls back per region.** A small region table in code maps each res 7 cell's frame to a region key. For a frame: read live; if that read fails or is slow, read standby; if that fails, draw hexagons only, as today. A failure in one region never touches another. The page draws no more than it draws now: same layer, same 1.5 s limit, same point budget.
- **D4. Still never who.** The region is chosen from the drawn cell ids alone, never from a viewer's location, IP or event coordinates (invariant 3 in OSE AGENTS.md; hex-map standard). The log line names no cell and no tile.
- **D5. Loads stay owner-run, one region per dispatch.** The existing workflow gets a region input. The secrets stay the owner's; no agent sets, rotates or reads them (project secrets rule).
- **D6. An alert when a layer is missing.** A scheduled CI probe fetches the landing for one known cell in each region on each environment and fails when the street layer is absent (hexagons only) or when standby is the one serving. It reads the page as an anonymous visitor would; no new data edge. The staging test flag `streetMapArchiveLoaded` is set per region and gates the same check. Where the alert goes is the owner's setting (see the prod heartbeat plan).
- **D7. Pin a long-lived Protomaps build** for every regional cut, so a load never races the offering window.

## Alternatives Considered

### Alternative A: Keep one US file and add only a standby of it
Simplest and fits ADR-035 as written. **Rejected as the whole answer because** one bad object or one bad read still takes the map down everywhere at once. Kept as the first step (D1) and as the final fallback.

### Alternative B: A client-side interactive map with outside tiles
**Rejected because** it breaks hex-map rule 10 (no client fetch, inline SVG), puts an outside company in each visitor's request, and the MapLibre layer is still undecided (`maplibre-evaluation`, owner 27 Nov).

### Alternative C: Regional files with no standby
**Rejected because** it limits the blast radius but leaves each region with no recovery path other than a fresh load, which is the failure of 10 to 11 Dec.

## Consequences

- **Easier:** a failure is one region, with a copy ready. A refresh of one region does not touch the others.
- **Harder:** more objects, a region table, a per-region etag pin, and a second bucket. This changes the "one object per opened archive" behaviour (`lib/pmtiles.ts`) to one per region and standby.
- **Cost:** storage is $0.015 per GB-month, first 10 GB free per account (runbook, Cost). Live plus standby of the whole US is about 20 GB, so roughly $0.15 a month. Upload operations are a few thousand Class A calls per file. Cutting time is long: the runbook allows up to 3 hours per cut, so regions run one at a time.
- **Doc rules this changes, each needing a human decision:** OSE ADR-035 (one bucket, no second copy; replaced for streets by D2), the cost structure's one-archive line, and the runbook's one-file load. Hex-map rule 10 and ADR-013 are unchanged: output is still server-drawn SVG and streets still flow only through OSE.
- **Conflicts to settle first:** the regional/global test plan (approved 8 Dec) is about test data per region, not map files, so it does not conflict; the radiate order and launch targets (`launch-targets`, vision file) decide which regions load first.
- **Not decided here:** boundaries, bucket and account for standby, alert recipient, whether production loads its own copy.

## Open, for the owner

1. **Regions:** a plain list of regions (for example launch region first, then the rest of the US in radiate order) and whether Canada and Mexico strips get their own files.
2. **Standby home:** a second bucket in the same Cloudflare account, or a separate account.
3. **Alert recipient:** where a "street layer missing" alert goes (his own display, via the 6:33 list).
4. **Timing:** this waits for the green hold to lift; nothing is built until the owner says so.

## References

OSE ADR-035 and ADR-036; `docs/runbooks/RUNBOOK-STREET-MAP-ARCHIVE.md`; `docs/positioning/MAPPING-COST-STRUCTURE.md`; `OCR_STANDARD_hexMaps` rule 10; OCR-docs ADR-013 and ADR-015; the 11 Dec load: runs 48662430654 (measure only) and 48663495118 (401 at the bucket sign-in).
