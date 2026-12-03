# ADR-015 evidence: how the res 7 and res 6 cell table was measured

Re-derive with: `npm i h3-js@4.5.0 && node sample-cells.mjs <community-areas.geojson> <il-zips.geojson>`.

Inputs (public GitHub copies, fetched 2026-12-03; the repositories' commit ids could not be read from this session, so the files are pinned by SHA-256 instead):

| File | Source | SHA-256 |
|---|---|---|
| community-areas.geojson | https://raw.githubusercontent.com/RandomFractals/ChicagoCrimes/master/data/chicago-community-areas.geojson | 311524b17dbe166a467d9834fcea1e4538fed6b8337d1e6bbadb056a58e52990 |
| il-zips.geojson | https://raw.githubusercontent.com/OpenDataDE/State-zip-code-GeoJSON/master/il_illinois_zip_codes_geo.min.json | fbef3f3f9a708634c13443d33b18b78e32648bafd2e08d815d87082e8793c513 |

Areas: Beverly = community area 72; Mt. Greenwood = 74; Gresham + Ashburn = 71 + 70; Blue Island = ZIP 60406; Evergreen Park = ZIP 60805; Oak Lawn = ZIPs 60453 + 60454. The three suburbs use ZIP polygons as a stand-in for the village limits, so their cell counts are generous. This is a measurement of how town shapes meet the grid, not a boundary of record.

Output of the committed script on those inputs (2026-12-03):

| Area | Res 7 cells | Res 6 cells | Samples in cells the area owns by plurality |
|---|---|---|---|
| Blue Island | 9 | 3 | 100% |
| Beverly | 6 | 3 | 83% |
| Gresham + Ashburn | 12 | 3 | 89% |
| Evergreen Park | 5 | 3 | 91% |
| Oak Lawn | 11 | 4 | 90% |
| Mt. Greenwood | 5 | 1 | 60% |

Cells touched count any cell with at least one sample, so a cell holding a handful of samples counts (Gresham + Ashburn has three such slivers). "Owned" is relative to these six areas only.
