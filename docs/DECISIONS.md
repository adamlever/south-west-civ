# Decisions log

| Date | Decision | Why |
|---|---|---|
| 2026-11-27 | Python standard library only | Zero setup, easy for anyone to run. Add geopandas/shapely at milestone 1 when polygons need overlay maths. |
| 2026-11-27 | 5 km hexes, pointy-top | Separates the Capes towns, about 1,800 hexes, plays well in a browser. |
| 2026-11-27 | Commit `data/raw` and `grid.geojson` | Both are small (under 1 MB), so the repo builds and views offline and results are reproducible. |
| 2026-11-27 | 7 elevation samples per hex | One centre pixel misclassifies coastal hexes as sea. |
| 2026-11-27 | No Civ values until real sources are wired in | Never fabricate data. |
| 2026-11-27 | Private repo, no Pages | Free-plan Pages needs a public repo. (Superseded: the repo is now public and Pages is live from the `gh-pages` branch.) |
| 2026-12-03 | Population from ABS Mesh Block counts, not SA1 or a DataPack | Mesh Blocks are the smallest ASGS unit (4,237 touch the region, against 486 SA1s), so areal weighting is far less coarse. The ABS publishes persons and dwellings per Mesh Block as one small workbook (about 15 MB, whole of Australia), and the boundaries are served by the ABS ArcGIS service, so only the region is downloaded. A full DataPack would be hundreds of MB and add nothing at this stage. |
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

**Update 2026-12-08.** Jobs are now in: see the jobs layer section below.

| 2026-12-08 | Jobs from the Working Population Profile at **SA2** level, not DZN | The public 2021 WPP DataPack (WA, all geographies, 9 MB) contains SA2, SA3, SA4, LGA, GCCSA and state tables only. Its own readme lists no DZN geography for the WPP, and the ABS says DZN place-of-work data is available in TableBuilder Pro, which needs a login. SA2 is the finest open level. |
| 2026-12-08 | Jobs = W01B `P_Tot_Tot`: employed persons aged 15+ by place of work | It is the headline count of people working in an area. Full-time, part-time, away from work and hours-not-stated components are kept in the cache. ABS random adjustments mean components can differ from the total by up to about 10. |
| 2026-12-08 | Cache only the 27 SA2s touching the region: `data/raw/abs_wpp_sa2_2021.json`, 160 KB | Small and reproducible. The 9 MB DataPack is not committed. |
| 2026-12-08 | Place each SA2's jobs on the grid by the share of the **SA2 polygon's area** on the grid | The Mesh Block cache only covers the region plus a 0.06 degree pad, so for SA2s that extend past the edge (Murray, Wagin, Kojonup) a resident-based share would be computed from a partial set of blocks and overstate the share on the grid. The SA2 polygons are complete. |
| 2026-12-08 | Inside an SA2, split jobs across Mesh Blocks by **residents**, then onto hexes by area | Chosen over spreading jobs evenly by area, which puts jobs in empty bush and forest: in the Pemberton SA2 even-by-area puts about 1,200 of 1,990 jobs on hexes with no residents, against about 8 with the resident weighting. SA2s with no residents in the cache fall back to area. |
| 2026-12-08 | Jobs per hex are labelled **estimated** in the viewer, README and this log | The SA2 totals are real; the split within an SA2 is a modelled approximation. |

## Jobs layer: method and limits

**Data.** ABS Census 2021 Working Population Profile DataPack, table W01B (labour force status by age by sex, place of work), SA2, WA. `P_Tot_Tot` is employed persons aged 15 and over whose place of work is in the SA2, Census night 10 August 2021. Boundaries: ASGS Edition 3 (2021) SA2 polygons from the ABS ArcGIS service, thinned to about 50 m. Residents used as weights: the Mesh Block counts already cached for milestone 1. Licence: CC BY 4.0, © Commonwealth of Australia (ABS).

**Method.** For each SA2: jobs on grid = SA2 jobs x (SA2 polygon area inside the hexes / SA2 polygon area). Those jobs are split across the SA2's Mesh Blocks in proportion to the residents in each block, and each block's jobs are split across hexes by area overlap. Mesh Blocks are matched to SA2s by SA2 name. An SA2 with no residents in the cache is spread by area over its polygon (only Denmark, which does not reach the grid).

**Result.** 27 SA2s, 87,673 jobs. About 76,360 (87%) are placed on the 1,775 hexes. The rest is in SA2s that hang over the edge: Waroona (2,327 jobs, none on the grid), Denmark (2,037, none), Murray (3,039, about 320 on the grid), Wagin (1,859, about 420), Kojonup (1,848, about 8), and the fringes of Harvey, Bridgetown - Boyup Brook and Pemberton.

**Limits.**
1. *Estimated within each SA2.* SA2 totals are real ABS figures. The hex values inside an SA2 are an estimate, because jobs are assumed to sit where residents live, in proportion to residents.
2. *Industrial and commercial areas with few residents are under-placed.* The Davenport SA2 has 4,295 jobs and 10 residents; much of its jobs land in the neighbouring Bunbury hex rather than in the industrial estate. Weighting by the area of workplace-type Mesh Blocks (Commercial, Industrial, Education, Hospital/Medical, Transport) was tried and rejected: it needs an arbitrary exchange rate between a resident and a square kilometre of workplace land, and it moved thousands of jobs on a guess.
3. *Edge SA2s use an area share.* Assuming jobs are spread evenly by area across a large edge SA2 is crude, but the amounts involved are small (a few hundred jobs at most).
4. *Place of work, week before Census night.* People working from home are counted at their employer's workplace where one was given; people with no fixed workplace are coded separately and are not in these SA2 totals. Census night was during COVID-19 restrictions, which changed working patterns.
5. *Coarse geography.* SA2s are much larger than the 5 km hexes, so the resident weighting is doing a lot of work. Finer place-of-work data (Destination Zones) would reduce this, but is not in the public DataPack.
6. *ABS random adjustments* for confidentiality apply to all cells.
7. *Hex labels follow OSM place nodes*, as for population.

| 2026-12-08 | Cities = ABS Urban Centres and Localities (UCL) 2021 | UCL is the ABS geography built to represent built-up towns and localities, with boundaries that follow the built-up area. Significant Urban Areas are broader (they group towns and hinterland) and there are only a handful in the region. OSM place nodes are single points with no footprint or population. UCL boundaries come from the ABS ArcGIS service (31 KB for the region). |
| 2026-12-08 | City population = Mesh Block counts summed by representative point inside the UCL | Avoids a second population download and reuses the cached Mesh Blocks. Mesh Blocks nest inside UCLs by design, so a centre-point test is close: within 0.5% of published QuickStats for Bunbury, Busselton and Margaret River. |
| 2026-12-08 | Size tiers from Census population: Major city 50,000+, City 10,000+, Town 5,000+, Small town 1,000+, Locality under 1,000 | Our own game convention, chosen so the tiers separate Bunbury, Busselton, the mid-size towns and the small localities. Not an ABS classification. The 1,000 line matches the ABS split between urban centres and bounded localities. |
| 2026-12-08 | Leave out Yarloop | Only 2% of its UCL polygon is on the hex grid. |
| 2026-12-08 | Two kinds of district: land use (Mesh Block categories) and industry specialisation (SA2 W09) | Land use is located inside the city and is real. Industry of employment is only published by SA2 (place of work), which is coarser than a town, so the industry mix of a city is an estimate. |
| 2026-12-08 | Industry mix of a city = SA2 industry jobs weighted by the share of the SA2's Mesh Block area that is inside the city | Uses only cached data. Assumes each industry is spread evenly by area across its SA2. Labelled estimated. |
| 2026-12-08 | No "citizens" number per city | A city's jobs cannot be read off reliably: weighting SA2 jobs by area gives Collie about 50 jobs, which is plainly wrong for a town of 7,000. Citizens wait for better place-of-work data (1c) or a stated method. |

## Cities and districts: method and limits

**Data.** ABS ASGS Edition 3 (2021) Urban Centres and Localities boundaries (ABS ArcGIS service). ABS Census 2021 Mesh Block counts and categories (cached). ABS Census 2021 Working Population Profile, tables W09A/W09B, industry of employment by place of work, SA2 (added to the cached `abs_wpp_sa2_2021.json`). Licence: CC BY 4.0, © Commonwealth of Australia (ABS).

**Method.**
1. Keep UCLs that touch the region, drop the rural balance, drop any UCL with less than half its area on the hex grid (Yarloop).
2. Assign each Mesh Block to a UCL if the area centroid of its largest part is inside the UCL polygon. Sum persons and dwellings, and tally Mesh Block categories.
3. Land-use districts: Commercial, Industrial, Education, Hospital/Medical (shown as Health), Parkland, listed when at least one Mesh Block of that category is in the city, with block count and area.
4. Industry specialisations: for each SA2, the share of its Mesh Block area inside the city weights its W09 industry division counts. Sum over SA2s, then take the top three divisions by share. Shares are of the stated divisions; "inadequately described" and "not stated" (about 3 to 6% of jobs) are excluded from the denominator.
5. Marker position: centroid of the city's largest polygon. Checked to fall inside every city.

**Result.** 26 cities: 1 Major city (Bunbury 75,179), 1 City (Busselton 27,137), 3 Towns (Margaret River 7,463, Collie 7,185, Dunsborough 7,162), 8 Small towns, 13 Localities. City population total 150,553 of 183,758 residents on the grid.

**Limits.**
1. *Population is approximate at the boundary.* A Mesh Block straddling the UCL edge is counted wholly in or wholly out. Differences from published UCL figures are under 0.5% for the three checked.
2. *Tiers are a game convention*, not an official ABS class.
3. *Land-use districts say a district exists, not how important it is.* One small Education Mesh Block gives Greenbushes an Education district. Parkland is widespread and includes bush and reserves inside the UCL boundary.
4. *Industry specialisations are estimated.* SA2 industry jobs are assumed to be spread evenly by area across the SA2, so a town inside a large rural SA2 inherits the industry mix of the whole SA2, including farms, mines and forests outside the town. Small localities (for example Nannup, in the Pemberton SA2) are the weakest. Bunbury is better because it covers several SA2s that sit largely inside it.
5. *Census 2021 vintage*, with ABS random adjustments.
6. *Citizens and jobs per city were added in milestone 2b (below). Gold is not built yet.*

| 2026-12-17 | City jobs and residents from the hex layers, shared out by where residents live | A plain area share of each hex undercounts towns: hexes are about 5 km across, and residents and jobs sit where people live, not evenly across a hex. Area shares gave Bunbury about 46,300 residents against 75,179 citizens. Sharing by residents gives Bunbury 75,179. |
| 2026-12-17 | Citizens = UCL population. Show the hex-based residents count only if it differs by 1 or more | The two agree for all 26 cities, so the panel stays uncluttered. |
| 2026-12-17 | Jobs and the jobs-to-residents ratio are labelled estimated in the panel | Hex jobs are SA2 totals placed on hexes (milestone 1b), and sharing them to cities uses residents as the guide. |
| 2026-12-17 | City labels are clickable as well as markers and outlines | Labels are easier to tap, especially on a phone. |

## City detail panel: method and limits

**Method.** For each city, take the Mesh Blocks inside it (milestone 2 assignment). For each such block, split its residents across hexes by area overlap (milestone 1). For each hex, the city's share of the hex = residents of the city's blocks on that hex / residents of all blocks on that hex. Multiply the hex's residents and jobs by that share and sum over hexes. `jobs_per_resident` = jobs / residents.

**Limits.**
1. *Jobs are estimated twice over.* The hex jobs are SA2 place-of-work totals placed by residents (milestone 1b), and the city split assumes the jobs in a hex sit where its residents live. Jobs in industrial areas with few residents are placed by nearby residents, so a city's jobs figure is an estimate, not a count of jobs inside its boundary.
2. *Davenport and Bunbury.* The Davenport industrial SA2 (4,295 jobs, 10 residents) lies inside the Bunbury Urban Centre. Its jobs were placed by residents, so on the hex map they sit partly in neighbouring Bunbury hexes. At city level this matters less, because those hexes' residents are almost all inside Bunbury, so the jobs still count towards Bunbury. It does mean Bunbury's figure depends on the resident-based placement.
3. *Small localities* inherit the industry mix and jobs density of their SA2, as in milestone 2.
4. *Residents from the hex data equal citizens* for every city, so the extra line is not shown. It would appear if the two methods ever diverged.
5. *Census 2021 vintage*, with ABS random adjustments.

## Parks and fire layers (milestone 4a), 2026-12-17

| Date | Decision | Why |
|---|---|---|
| 2026-12-17 | Use DBCA Legislated Lands and Waters (DBCA-011) for the parks layer, from the public SLIP ArcGIS query service | The SLIP bulk download links redirect to a login page (403). The public ArcGIS services answer bounding-box queries as GeoJSON without a login. |
| 2026-12-17 | Skip DBCA Fire History (DBCA-060) | Listed "Open - Login", and the catalogue says it has no API. Not publicly downloadable, so no past-fire layer, no "years since last fire", and no last-fire date in the city panel. Nothing was estimated in its place. |
| 2026-12-17 | Show DBCA-009 (3 Year Burn Options Program) as the prescribed-burn layer, joined to DBCA-007 for location and status | DBCA-009 covers 2026/27, 2027/28 and 2028/29; its 2026/27 burns match DBCA-007 in the region. Labelled indicative everywhere. |
| 2026-12-17 | Keep individual park polygons rather than merging by category | Merging would be smaller but loses names, and the hover needs the name. Simplified to about 50 m and rounded to 4 decimals; about 290 KB gzipped. |
| 2026-12-17 | Hover area for a named park is the sum of its parcels inside the region | Parks are split into many parcels, and the parcel under the pointer can be a tiny sliver. |
| 2026-12-17 | Cache the DBCA extracts gzipped in `data/raw/` | Uncompressed they are about 41 MB; gzipped about 8 MB. |
| 2026-12-17 | `swciv.parks` uses shapely; `make build` runs it only if shapely is installed | Polygon union and buffers are impractical in plain Python. Outputs are committed, so tests and the site need no dependency. |
| 2026-12-17 | Fire-exposure indicator = share of a hex or city within 2 km of the boundary of DBCA parks, reserves and state forest | "A few km" taken as 2 km. Marine parks and DBCA freehold are excluded because they are not the bush edges meant here. Labelled an indicator, not a BAL rating. |
| 2026-12-17 | Parks and burns draw above the hexes and below the city markers | So they are visible and tappable, while city markers stay clickable. |

## Power, mines and past fires (milestone 4b), 2026-12-17

| Date | Decision | Why |
|---|---|---|
| 2026-12-17 | Use the WARDA Energy Project Tracker (WARDA-009) for generators and batteries, through its public WFS | It lists operating batteries and gives MW, MWh, status and owner. Geoscience Australia's Major Power Stations layer has 9 sites in the region, no batteries, and older owners. GA is used only to fill Worsley's missing capacity (120 MW). |
| 2026-12-17 | Show operating generators only | Proposed wind, solar and battery projects are not built yet. |
| 2026-12-17 | Use MINEDEX (DMIRS-001) from the public SLIP service | CC BY 4.0, public, updated 16 December 2026. Operating sites only: mines, quarries and pits (construction materials), and processing plants. |
| 2026-12-17 | DBCA-060 still needs a login: the download redirects to the SLIP sign-in page, and it is not in the public Environment service or WFS | Checked again this stage. |
| 2026-12-17 | Use the national Bushfire Historical Extents version 5 (NBIC / Geoscience Australia, Digital Atlas of Australia, CC BY 4.0) for past fires | Public download with no login, and its WA records come from DBCA. Version 5 runs to June 2026 in the region; the older public feature services stop in 2023 or 2025. Landgate's NOAA Fire History Mapping is "Fees Apply" with no download. |
| 2026-12-17 | Cache the fire extract simplified to about 20 m, gzipped (about 9 MB) | The full-resolution regional extract was about 41 MB gzipped. |
| 2026-12-17 | Show fires from 2016 on, coloured by years since the last fire, counted to 2026 | About the last 10 years. Later fires are drawn over earlier ones. |
| 2026-12-17 | "Last 5 years" means fires from 1 July 2021 to the latest record, 5 June 2026 | Five fire seasons. |
| 2026-12-17 | City panel: last recorded fire within 5 km of the city boundary | "Near" taken as 5 km. |

## Gold estimate (milestone 3), 2026-12-17

- Method: national GVA per worker by ANZSIC division (ABS national accounts 2020-21) x SA2 Census 2021 industry mix by place of work, applied to SA2 jobs and placed on hexes as the jobs layer. Cities get gold by the same resident-weighted sharing as city jobs.
- Data and licences: ABS 5204.0 Australian System of National Accounts 2025-26, Table 5 GVA by Industry (released 23 October 2026), CC BY 4.0. ABS Census 2021 Working Population Profile, Australia and WA, CC BY 4.0. Both public downloads, no login.
- Why 2020-21: it matches the Census 2021 worker counts, so output per worker is for the same year as the employment data.
- Labelled "estimated" in the Gold colour mode legend, hex hover and city panel.
- Ownership of dwellings is excluded because it is not produced by workers at a place of work.
- The map stays non-commercial because DBCA and WARDA data are CC BY-NC 4.0.

## Wonders, lenses and advisors (milestone 5), 2026-12-31

- Wonder rules are listed in the README and stored in `site/data/wonders.geojson` metadata. W1 World Heritage declared properties; W2 National Heritage "Listed place"; W3 national parks with at least 200 km2 in the region; W4 State Register places of at least 50 ha. The thresholds are our own cut-offs and are stated.
- Data and licences: DCCEEW Australia, World Heritage Areas, public ArcGIS service, CC BY 4.0, dataset updated 30 June 2026. DCCEEW National Heritage List Spatial Database (public), public ArcGIS service, CC BY 4.0, dataset updated 20 November 2026. Heritage Council WA - State Register (DPLH-006), SLIP public map service, CC BY 3.0 AU (the SLIP bulk download needs a login, so it was not used). DBCA-011 national parks, CC BY-NC 4.0.
- Result: 13 wonders (7 national parks, 6 State Register places). No World Heritage or National Heritage place intersects the South West region.
- One State Register record, "Red Post Boxes Group", has parts in Kalgoorlie, Busselton and Bassendean. Only its part inside the region is used, so its marker is in the region.
- Visitor numbers were not added: no public, no-login visitor dataset by place was used.
- The map stays non-commercial because DBCA and WARDA data are CC BY-NC 4.0.

## Western Australia overview (milestone 6, first slice), 2026-12-31

- Chose 25 km spacing: 7,515 hexes, 52,605 elevation samples. The original fetch kept results in memory only and was slowed by Open-Meteo rate limits (HTTP 429 and an hourly limit), but it finished, so the 25 km grid was kept rather than coarsened. The finished samples were also saved as per-batch chunk files for reuse; they are not committed.
- `swciv/wa_fetch_resume.py` saves each batch to disk and waits when the hourly limit is hit.
- Data and licence: Open-Meteo Elevation API (Copernicus DEM GLO-90), CC BY 4.0, fetched 31 December 2026. No login.
- Landgate coastline (LGATE-070) was not used: its terms are "Other (Non-Commercial)" personal-use terms, and land share is already estimated from elevation as on the South West grid.
- Population and other Census layers are not on the WA grid: the ABS website and geo.abs.gov.au returned 503 on 31 December 2026, with the ABS saying services return from 4 January 2027.
- The map stays non-commercial because DBCA and WARDA data are CC BY-NC 4.0.
