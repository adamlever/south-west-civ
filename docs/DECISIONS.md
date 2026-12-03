# Decisions log

| Date | Decision | Why |
|---|---|---|
| 2026-11-27 | Python standard library only | Zero setup, easy for anyone to run. Add geopandas/shapely at milestone 1 when polygons need overlay maths. |
| 2026-11-27 | 5 km hexes, pointy-top | Separates the Capes towns, about 1,800 hexes, plays well in a browser. |
| 2026-11-27 | Commit `data/raw` and `grid.geojson` | Both are small (under 1 MB), so the repo builds and views offline and results are reproducible. |
| 2026-11-27 | 7 elevation samples per hex | One centre pixel misclassifies coastal hexes as sea. |
| 2026-11-27 | No Civ values until real sources are wired in | Never fabricate data. |
| 2026-11-27 | Private repo, no Pages | Free-plan Pages needs a public repo. (Superseded: the repo is now public and Pages is live from the `gh-pages` branch.) |
| 2026-12-03 | Population from ABS Mesh Block counts, not SA1 or a DataPack | Mesh Blocks are the smallest ASGS unit (4,237 touch the region, against about 600 SA1s), so areal weighting is far less coarse. The ABS publishes persons and dwellings per Mesh Block as one small workbook (about 15 MB, whole of Australia), and the boundaries are served by the ABS ArcGIS service, so only the region is downloaded. A full DataPack would be hundreds of MB and add nothing at this stage. |
| 2026-12-03 | Areal weighting: each Mesh Block's persons and dwellings are shared across overlapping hexes in proportion to overlap area | Standard, transparent and conserves totals. Assumes people are spread evenly inside a Mesh Block. See limits below. |
| 2026-12-03 | Normalise by the Mesh Block's own (simplified) polygon area, clip in the hex grid's local km projection | Shares are then self-consistent even though the boundaries are simplified and the projection is not equal-area. A block wholly inside the grid is conserved exactly (tested). Simplified polygon area matches the ABS `AREA_ALBERS_SQKM` to within 0.13% in total. |
| 2026-12-03 | Pure-Python Sutherland-Hodgman clipping, no shapely | Keeps the repo dependency-free. Subject polygons may be concave, the clip shape (a hex) is convex, so area is exact. Revisit shapely/geopandas for WA-wide scale. |
| 2026-12-03 | Boundaries thinned by the ABS service (`maxAllowableOffset` 0.0002 degrees, about 20 m) and stored to 5 decimal places (about 1 m); raw cache grows by about 2.2 MB | Keeps the committed cache small. Effect on area is under 0.2% overall. |
| 2026-12-03 | Population only for now; jobs (workers by place of work) is the next step | Place-of-work data is published by SA2 or destination zone (not Mesh Block) in the Census DataPacks and the ABS Data API, so it needs a coarser join and a larger download. Rather than rush it, nothing is shown for jobs, and no jobs number is estimated or invented. |

## Population layer: method and limits

**Data.** ABS, Census of Population and Housing 2021, Mesh Block counts: `Person` (usual residents, Census night 10 August 2021) and `Dwelling`. The ABS confidentialises these (small-cell adjustment), so a single block can be a few people out. Boundaries: ASGS Edition 3, 2021 Mesh Blocks, filtered to WA blocks intersecting the region bbox plus 0.06 degrees. Licence: CC BY 4.0, © Commonwealth of Australia (ABS).

**Result.** 4,237 Mesh Blocks, 185,717 residents and 88,442 dwellings touch the region. 183,758 residents (98.9%) and 87,281 dwellings land on the 1,775 hexes. The 1.1% not placed is population in blocks that straddle the grid edge (the hex grid is built from hex centres inside the bbox, so its outline is ragged). Nothing is rescaled to hide that.

**Limits.**
1. *Even spread inside a block.* Urban blocks are small, so this is fine in towns. Large rural and bushland blocks (thousands of hectares) put people evenly across the whole block, including bush and beach where nobody lives. Where such a block straddles a hex edge, the split can be off by up to the block's population.
2. *Usual residence, not where people are.* Counts are where people usually live, so holiday-home areas (Yallingup, Dunsborough, Smiths Beach) count permanent residents only, not visitors, and Census night was a winter weekday in August. Tourism load is a later layer.
3. *Small-cell confidentialisation* and the 2021 vintage (nothing after Census night is included).
4. *Simplified boundaries and a local projection* (see above): areas are good to well under 1%, but individual coastal blocks can lose or gain a sliver, so a shoreline hex can show a few residents over water (the largest "sea" hex has 111 residents: Quindalup coast). The terrain "sea" label comes from the elevation heuristic, not from the Census.
5. *Fractional values.* Hex values are shares, so they are not whole people. The viewer rounds for display, and the data keeps one decimal.
6. *Hex labels follow OSM place nodes, not population.* The largest hexes (Bunbury's suburbs, Australind, Eaton) carry no place label because the OSM node sits in a different hex. Reading the table by label alone understates Bunbury.

**Not done.** Jobs and workers by place of work (needs POWP or SA2/destination zone data, a coarser join). Next: milestone 1b.
