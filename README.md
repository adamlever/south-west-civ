# South West Civ

An Australian take on [Andrej Karpathy's US Civ map](https://karpathy.ai/usaciv/): real public data translated into Civilization terms on a hex grid. This one starts in **South West WA** (Capes, Busselton, Augusta-Margaret River, Bunbury and the wider south-west corner), with room to scale to WA, then Australia.

> **Status: milestone 6, first slice (Western Australia overview).** A coarse 25 km hex grid covering all of Western Australia, with elevation and terrain, is at [wa/](https://adamlever.github.io/south-west-civ/wa/). Earlier: **milestone 5 (wonders, lenses and advisors).** Wonders are chosen only by published rules, and lenses (terrain, economy, fire risk, tourism and culture) switch the map and show an advisor note. Earlier: **milestone 3 (gold estimate).** Each hex and city now has an **estimated** yearly output ("gold"), shown as a Gold colour mode, in hex hover and in the city panel, with the method and caveats in the legend and below. Earlier: **milestone 4b (power, mines and past fires).** Operating power stations and batteries, operating mines, quarries and processing plants, and past fires coloured by years since the last fire are now map layers. DBCA's own Fire History download (DBCA-060) still needs a login, so the past-fires layer uses the national Bushfire Historical Extents instead, whose WA records come from DBCA (see below). Earlier: **milestone 4a.** DBCA parks, reserves and state forest, and DBCA's indicative prescribed-burn plan, with a fire-exposure indicator. Earlier: **milestone 2b.** A working hex grid with real elevation, real place names, **ABS Census 2021 population and dwellings**, and **jobs by place of work** on every hex, in a static viewer (Terrain, Elevation, Population and Jobs colour modes, with hover values). The jobs per hex are an **estimate** of where each SA2's jobs sit (see below). **Towns are now cities**: ABS Urban Centres and Localities with size tiers and districts, shown with a cities layer toggle. Clicking a city opens a detail panel. Nothing in the repo is simulated or made up.

## Vision

Every hex tells a true story about the place it covers. Gold is the local economy, districts are what a town really does for a living, citizens are its workers, and wonders are chosen by published rules, not vibes. Lenses (terrain, economy, fire risk, tourism) and "advisors" explain what the data says.

## Civ-to-data mapping (plan)

| Civ concept | Real-world source | Status |
|---|---|---|
| Terrain (plains, hills, highlands, sea) | Copernicus DEM elevation | **Done (heuristic)** |
| Cities | ABS Urban Centres and Localities 2021 footprints, Census population from Mesh Block counts, size tiers | **Done** |
| Place names | OpenStreetMap place nodes (city, town, village) | **Done** (names only) |
| Population | ABS Census 2021 Mesh Block persons and dwellings, apportioned to hexes by area overlap | **Done** (usual residents) |
| Jobs (workers by place of work) | ABS Census 2021 Working Population Profile, SA2 totals, placed on hexes using residents as the guide | **Done, estimated within each SA2** |
| Citizens | Same jobs data, shown in Civ terms | Planned |
| Districts | Land-use districts from ABS Mesh Block categories (Commercial, Industrial, Education, Health, Parkland), plus top industry specialisations from SA2 industry of employment by place of work (estimated) | **Done** (industry part estimated) |
| Gold | Estimated local output from jobs x industry value-added. ABS publishes GDP by state only, so this is an estimate and will be labelled as one | Planned |
| Production / power | Operating generators and batteries (WARDA Energy Project Tracker, capacity gaps filled from Geoscience Australia); operating mines, quarries and processing plants (MINEDEX) | **Done** |
| Culture / wonders | World Heritage, National Heritage, large national parks (DBCA) and large State Register heritage places, chosen by published rules | **Done** (no World or National Heritage place in the South West region) |
| Hazards | DBCA legislated lands and waters (parks and forest), DBCA indicative burn options program, past fires from the national Bushfire Historical Extents (WA records from DBCA); BoM climate | **Done** (parks, planned burns, fire-exposure indicator, past fires) |

## Data sources

Verified to exist at the time of writing. Check each licence before reuse.

| Source | Use | Link |
|---|---|---|
| **Used now:** Copernicus DEM GLO-90, via Open-Meteo Elevation API (CC BY 4.0) | Elevation | [open-meteo.com/en/docs/elevation-api](https://open-meteo.com/en/docs/elevation-api) |
| **Used now:** OpenStreetMap contributors, via Overpass API (ODbL) | Place names | [openstreetmap.org/copyright](https://www.openstreetmap.org/copyright) |
| **Used now:** ABS Census 2021 Mesh Block counts and ASGS Edition 3 Mesh Block boundaries (CC BY 4.0) | Population and dwellings per hex | [Mesh Block counts](https://www.abs.gov.au/census/guide-census-data/mesh-block-counts/2021), [ASGS boundary service](https://geo.abs.gov.au/arcgis/rest/services/ASGS2021/MB/FeatureServer/0) |
| **Used now:** ABS Census 2021 Working Population Profile DataPack, table W01B, by SA2 (CC BY 4.0), with ASGS 2021 SA2 boundaries | Jobs by place of work | [DataPacks](https://www.abs.gov.au/census/find-census-data/datapacks) |
| ABS Census DataPacks | Industry of employment by place of work (next) | [abs.gov.au/census/find-census-data/datapacks](https://www.abs.gov.au/census/find-census-data/datapacks) |
| ABS ASGS Edition 3 boundaries | SA1/SA2/LGA polygons to aggregate onto hexes | [abs.gov.au ... asgs-edition-3](https://www.abs.gov.au/statistics/standards/australian-statistical-geography-standard-asgs-edition-3/jul2021-jun2026) |
| ABS Data by Region and Regional Population | Regional economy and population series | [dbr.abs.gov.au](https://dbr.abs.gov.au/), [regional population](https://www.abs.gov.au/statistics/people/population/regional-population) |
| ABS Data API | Programmatic ABS access | [data api guide](https://www.abs.gov.au/about/data-services/application-programming-interfaces-apis/data-api-user-guide) |
| Jobs and Skills Australia | Labour market and industry data | [jobsandskills.gov.au/data](https://www.jobsandskills.gov.au/data) |
| Geoscience Australia | Elevation (national DEMs) and mineral resources | [elevation](https://www.ga.gov.au/scientific-topics/national-location-information/digital-elevation-data), [FSDF elevation](https://elevation.fsdf.org.au/), [minerals](https://www.ga.gov.au/scientific-topics/minerals) |
| Bureau of Meteorology | Climate data | [bom.gov.au/climate/data-services](https://www.bom.gov.au/climate/data-services/) |
| AEMO | Generator locations (generation information, SWIS and NEM) | [aemo.com.au](https://www.aemo.com.au/) |
| CAPAD (DCCEEW) | Protected areas and national parks | [dcceew.gov.au ... capad](https://www.dcceew.gov.au/environment/land/nrs/science/capad) |
| **Used now:** DBCA Legislated Lands and Waters (DBCA-011), via the SLIP public ArcGIS service (CC BY-NC 4.0); GeoJSON resource last modified 6 October 2026; fetched 17 December 2026 | Parks, reserves, state forest and other DBCA tenure | [data.wa.gov.au dataset](https://catalogue.data.wa.gov.au/dataset/dbca-legislated-lands-and-waters) |
| **Used now:** DBCA 3 Year Burn Options Program (DBCA-009), via the SLIP public ArcGIS service (CC BY-NC 4.0); catalogue metadata updated 16 December 2026; fetched 17 December 2026 | Indicative planned prescribed burns, 2026/27 to 2028/29 | [data.wa.gov.au](https://catalogue.data.wa.gov.au/) (DBCA-009) |
| **Used now:** DBCA Burn Options Program (DBCA-007), via the SLIP public ArcGIS service (CC BY-NC 4.0); GeoJSON resource last modified 1 September 2026; fetched 17 December 2026 | Location name and status for the 2026/27 planned burns | [data.wa.gov.au](https://catalogue.data.wa.gov.au/) (DBCA-007) |
| **Used now:** WARDA Energy Project Tracker, Energy Project Points (WARDA-009), via its public WFS (CC BY-NC 4.0); GeoPackage resource last modified 28 October 2026; fetched 17 December 2026 | Operating power stations and batteries | [data.wa.gov.au](https://catalogue.data.wa.gov.au/dataset/energy-project-tracker-warda) |
| **Used now:** Geoscience Australia Electricity Infrastructure, Major Power Stations (CC BY 4.0); published 19 June 2026; fetched 17 December 2026 | Capacity of Worsley Power Station, which WARDA leaves blank | [GA Electricity Infrastructure](https://services.ga.gov.au/gis/rest/services/Electricity_Infrastructure/MapServer/1) |
| **Used now:** MINEDEX (DMIRS-001), via the SLIP public ArcGIS service (CC BY 4.0); extract date 16 December 2026; fetched 17 December 2026 | Operating mines, quarries and processing plants | [data.wa.gov.au](https://catalogue.data.wa.gov.au/dataset/minedex-dmirs-001) |
| **Used now:** National Bushfire Intelligence Capability / Geoscience Australia, Bushfire Historical Extents version 5, Digital Atlas of Australia (CC BY 4.0); version modified 4 December 2026; latest WA record in the region 5 June 2026; downloaded 17 December 2026. WA records supplied by DBCA | Past fires | [Digital Atlas of Australia](https://digitalatlas.hub.arcgis.com/) |
| *Not used:* DBCA Fire History (DBCA-060) (CC BY 4.0; data last updated 18 July 2026) | Historic fire footprints. Listed as "Open - Login": the download needs a free account, and the catalogue says it has no API, so it was not downloaded | [data.wa.gov.au dataset](https://catalogue.data.wa.gov.au/dataset/dbca-fire-history) |
| WA open data catalogue | Many WA government datasets | [catalogue.data.wa.gov.au](https://catalogue.data.wa.gov.au/) |
| Landgate SLIP | WA spatial layers (cadastre, roads, etc.) | [landgate.wa.gov.au ... slip](https://www.landgate.wa.gov.au/location-data-and-services/programs-and-initiatives/slip/) |
| Tourism WA research | Visitor data | [tourism.wa.gov.au research](https://www.tourism.wa.gov.au/Markets-and-research/Pages/Tourism-research.aspx) |

Note: the elevation API is a free, rate-limited service. For production-scale work, switch to the Geoscience Australia DEM downloads.

## Architecture

```
config/region.json   region bbox, hex size, terrain thresholds
swciv/hexgrid.py     pointy-top hex maths, local projection, sample points
swciv/fetch.py       slow, networked: APIs -> data/raw/*.json (committed cache)
swciv/census.py      polygon clipping and area-weighted apportionment of Mesh Blocks to hexes
swciv/build.py       fast, offline: config + raw -> site/data/grid.geojson
site/                static Leaflet viewer (no build step)
tests/               stdlib unittest
```

Pipeline: `fetch` (rarely) then `build` (always offline and reproducible) then the viewer reads one GeoJSON file. Python standard library only, so there is nothing to install. `data/raw/abs_mb_2021.json` (2.2 MB) holds the 4,237 Mesh Blocks touching the region, with their Census counts and lightly simplified boundaries.

**Hex size: 5 km centre to centre (about 21.7 km² per hex).** Karpathy uses 25 km for a whole country. The SW corner is about 165 x 235 km, and 5 km gives about 1,800 hexes: fine enough that Busselton, Dunsborough, Margaret River and Augusta land in separate hexes, coarse enough to stay light in a browser and to estimate from SA2-level census data. Change `hex_spacing_km` in the config to try another size (then re-run `make fetch`).

Each hex samples elevation at 7 points (centre plus six), because a single centre pixel puts coastal towns like Bunbury in the sea. Terrain is a simple height heuristic (plains up to 100 m, hills up to 250 m, then highlands), not an official classification. Projection is local equirectangular (about 1.5% error across the region); move to an equal-area CRS when the region grows.

## Population layer (milestone 1)

Source: ABS Census of Population and Housing 2021, Mesh Block counts (persons usually resident, and dwellings), joined to ASGS Edition 3 (2021) Mesh Block boundaries. Each Mesh Block's counts are shared across the hexes it overlaps in proportion to overlapping area ("areal weighting"). Method, limits and numbers are in [docs/DECISIONS.md](docs/DECISIONS.md).

Headline numbers (Census night, 10 August 2021):

- **183,758 usual residents** and 87,281 dwellings are placed on the 1,775 hexes (98.9% of the 185,717 residents in the 4,237 Mesh Blocks that touch the region; the rest sits just beyond the grid edge).
- 849 hexes have at least one resident; 110 have 100 or more. The 10 biggest hexes hold 49% of everyone.
- Biggest hexes: East Bunbury / South Bunbury (about 14,200), Dalyellup / Withers area (about 14,400), Australind (about 10,700), Eaton / Pelican Point (about 10,200), Busselton (about 8,700), Margaret River (about 7,700), Collie (about 5,500), Dunsborough area (about 5,300).

Pick the **Population (Census 2021)** mode in the viewer, then hover a hex for its residents, density and dwellings.

## Jobs layer (milestone 1b)

Source: ABS Census 2021 **Working Population Profile** DataPack (WA, all geographies), table W01B: employed people aged 15 and over, counted by **place of work**, for each Statistical Area Level 2 (SA2). The public DataPack has no Destination Zone (DZN) tables (DZN place-of-work data needs ABS TableBuilder Pro), so SA2 is the finest open level. SA2s are big: 27 touch the region, and some are thousands of square kilometres.

**The SA2 totals are real ABS numbers. Where those jobs sit inside an SA2 is an estimate.** Method:

1. How much of an SA2 is on the grid: the share of the SA2 polygon's area inside the hexes. This only matters for SA2s that hang over the edge of the region.
2. Where inside the SA2 the jobs go: split across the SA2's Mesh Blocks in proportion to their **residents** (ABS Mesh Block counts), then each Mesh Block's share is split across hexes by area overlap.

Headline numbers (Census 2021):

- The 27 SA2s that touch the region hold **87,673 jobs**. **About 76,360 (87%)** are placed on the 1,775 hexes. Most of the rest belongs to large SA2s (Waroona, Denmark, Murray, Wagin, Kojonup) that only clip the region's edge; two of them (Waroona, Denmark) do not reach the grid at all.
- 775 hexes have at least one job; 65 have 100 or more. The 10 biggest hexes hold 54% of the jobs on the grid.
- Biggest job hexes (nearest town in brackets): central Bunbury about 12,400 (Bunbury), Bunbury about 5,000, Bunbury about 4,600, about 3,500 (Wonnerup), Margaret River about 3,200, Busselton about 3,200, Collie about 3,000, Dunsborough about 2,300, Davenport industrial area about 2,000 (Dardanup).
- Biggest SA2s by jobs: South Bunbury - Bunbury 11,380; Busselton - East 5,664; Busselton - West 5,145; Busselton Surrounds 5,109; East Bunbury - Glen Iris 4,974.

Known weakness: jobs are assumed to sit where residents live. Industrial areas with few residents are under-placed. The Davenport industrial SA2 (4,295 jobs, 10 residents) is the clearest case: much of it lands in the neighbouring Bunbury hex. Details and other limits are in [docs/DECISIONS.md](docs/DECISIONS.md).

Pick the **Jobs (Census 2021, estimated)** mode in the viewer, then hover a hex for its jobs.

## Cities and districts (milestone 2)

**Cities** are ABS **Urban Centres and Localities (UCL) 2021**, the ABS geography for built-up towns. There are 27 UCLs touching the region; Yarloop is left out because 98% of it is off the grid, leaving **26 cities**. The rural balance ("Remainder of State") is not a city.

**Population** of a city is the ABS Census 2021 Mesh Block count of usual residents, summed over the Mesh Blocks whose centre point falls inside the UCL. Checked against published ABS QuickStats: Bunbury 75,179 here vs 75,196 published, Busselton 27,137 vs 27,233, Margaret River 7,463 vs 7,430 (all within 0.5%).

**Size tiers** are our own game convention based on that population, not an ABS classification:

| Tier | Population | Cities |
|---|---|---|
| Major city | 50,000+ | 1: Bunbury (75,179) |
| City | 10,000 to 49,999 | 1: Busselton (27,137) |
| Town | 5,000 to 9,999 | 3: Margaret River (7,463), Collie (7,185), Dunsborough (7,162) |
| Small town | 1,000 to 4,999 | 8: Manjimup, Harvey, Donnybrook, Capel, Bridgetown, Cowaramup, Binningup, Augusta |
| Locality | under 1,000 | 13: Boyanup, Brunswick, Gnarabup - Prevelly, Pemberton, Burekup, Nannup, Dardanup, Boyup Brook, Peppermint Grove Beach, Allanson, Cookernup, Greenbushes, Balingup |

**Districts**, two kinds, both from real ABS data:

- **Land-use districts**: from ABS Mesh Block categories inside the city. Commercial, Industrial, Education, Health (Hospital/Medical) and Parkland. A district is listed when the city contains at least one Mesh Block of that category. Bunbury, Busselton, Margaret River and Collie have all five. Dunsborough has Commercial, Education and Parkland. Several small localities have only Parkland or Education, and Cookernup has none.
- **Industry specialisations (estimated)**: the top three ANZSIC industry divisions of jobs by place of work, from the Working Population Profile (W09) by SA2. SA2 figures are shared with a city by the share of the SA2's Mesh Block area inside the city. Examples: Bunbury: health care and social assistance 19%, retail 13%, construction 10%. Collie: manufacturing 25%, mining 16%. Margaret River: accommodation and food services 16%. Dunsborough: accommodation and food services 20%.

In the viewer, tick **Cities and districts** to show city footprints, markers sized by tier and labels. Hover a city for its tier, population, dwellings, land-use districts and top industries. The data is in `site/data/cities.geojson`.

## City detail panel (milestone 2b)

Click a city's marker, label or outline to open its detail panel. It shows:

- **Name and tier**, and whether it is an ABS urban centre or locality.
- **Citizens**: the city's Census 2021 usual residents (Urban Centre/Locality, summed from Mesh Blocks). A second "residents from hex data" line appears only if the hex-based count differs by 1 or more. It does not differ for any of the 26 cities, because both counts come from the same Mesh Block residents.
- **Jobs (estimated)**: the hex jobs layer shared out to the city.
- **Jobs-to-residents ratio (estimated)**: jobs divided by residents.
- **Dwellings**.
- **Main land-use districts**: Commercial, Industrial, Education, Health, Parkland, with area and Mesh Block count.
- **Top industries (estimated)**: the top three industry divisions.

On a phone the panel sits at the bottom of the screen and the layer controls move out of the way while it is open. Close it with the × button or Escape.

**How the per-city numbers are computed** (in `swciv/cities.py`, written to `site/data/cities.geojson`):

Hexes are about 5 km across and many towns are smaller, so taking a plain area share of each hex would spread a town's people thinly. Instead, each hex's residents and jobs are shared out by **where the hex's residents live**. For each Mesh Block inside the city, its residents on each hex (from the milestone 1 apportionment) are divided by all residents of that hex, and that share is applied to the hex's residents and jobs.

Because the city's residents are exactly the Mesh Blocks inside it, the residents figure from the hex data equals the citizens figure.

Top 5 by citizens: Bunbury 75,179; Busselton 27,137; Margaret River 7,463; Collie 7,185; Dunsborough 7,162.
Top 5 by estimated jobs: Bunbury about 31,900; Busselton about 10,200; Collie about 3,900; Margaret River about 3,100; Dunsborough about 3,100.
The 26 cities together hold about 62,700 of the 76,360 estimated jobs on the grid. Jobs-to-residents ratios run from 0.25 (Capel, Peppermint Grove Beach) to 0.54 (Collie, Allanson).

## Run it

Needs Python 3.10+ and nothing else.

```sh
make test     # unit tests
make build    # rebuild site/data/grid.geojson from the cached data (offline)
make serve    # open http://localhost:8000
make fetch    # optional: refresh data/raw from the live APIs (slow; the census step downloads about 15 MB)
```

## Parks and fire layers (milestone 4a)

Built by `python -m swciv.parks` (or `make parks`), which `make build` also runs when shapely is installed. This step needs [shapely](https://shapely.readthedocs.io/); everything else stays standard library, and the outputs are committed so the site and tests do not need it.

**Parks and reserves.** DBCA Legislated Lands and Waters (DBCA-011), clipped to the region box: 4,964 polygons. Toggle "Parks and reserves (DBCA)". Each tenure category has its own colour. Hover (or tap on a phone) shows the name, category, tenure and area. For a named park the area is the whole named park inside the region, added up over its parcels; for an unnamed parcel it is that parcel's area.

| Category | Area in region (km²) |
|---|---|
| State Forest | 7,810 |
| National Park | 4,836 |
| Marine Park | 1,226 |
| Nature Reserve | 763 |
| Timber Reserve | 356 |
| Section 5(1)(g) Reserve | 323 |
| Conservation Park | 217 |
| Section 34A Freehold | 136 |
| Section 131 Freehold | 105 |
| Section 5(1)(h) Reserve | 15 |
| **Total** | **15,785** (14,559 excluding marine parks) |

Largest named areas in the region: Ngari Capes Marine Park 1,225 km², D'Entrecasteaux National Park 1,206 km², Harris River State Forest 883 km², Muja State Forest 549 km², Wilga State Forest 540 km².

**Planned prescribed burns.** DBCA 3 Year Burn Options Program (DBCA-009), 229 burn areas in the region, coloured by planned financial year: 2026/27 about 3,714 km², 2027/28 about 2,446 km², 2028/29 about 1,200 km². DBCA-007 adds the location name and status (for example "No Ignitions" or "Ignition Commenced") for 2026/27 burns. These are **indicative plans, not a record of fires**, and DBCA says plans can change. Most 2027/28 and 2028/29 areas have no burn id yet.

**Fire history.** DBCA Fire History (DBCA-060) still needs a free SLIP login and has no public API. Milestone 4b uses the national Bushfire Historical Extents instead (see below).

**Fire-exposure indicator.** "Fire-exposure indicator" colour mode: for each hex, the share of its area within 2 km of the boundary of DBCA parks, reserves and state forest (marine parks and DBCA freehold excluded). Each hex also stores `park_share`, the share inside those areas. 855 of the 1,194 land hexes have at least half their area within 2 km of such an edge, and 322 are wholly within 2 km. Weighted by residents, about 60% of the region's population lives within 2 km of a park or forest edge. **This is an indicator only, not a bushfire attack level (BAL) rating**, and it does not consider vegetation type, slope or buildings.

**City panel.** Each city shows the DBCA park, reserve and forest area inside it and within 2 km of it, and its edge share. For example Busselton: 3.3 km² inside, 54 km² within 2 km, 90% of the city within 2 km of an edge. The panel says the last fire date is not shown, because fire history is not available without a login.

**Method.** Extracts were queried from the public SLIP ArcGIS services for a box slightly larger than the region and saved gzipped in `data/raw/`. Areas use the local projection in kilometres. Display geometries are simplified to about 50 m (0.0005°) and rounded to 4 decimal places: `parks.geojson` is about 2.1 MB (about 290 KB gzipped), `burns.geojson` about 1.0 MB (about 210 KB gzipped).

**Caveats.** Tenure boundaries are legal boundaries, not vegetation maps: state forest includes areas that are not forest, and private bush is not included. The edge indicator counts the inside of large parks as near an edge only within 2 km of the boundary, so the middle of a big forest can score low. The DBCA datasets are CC BY-NC 4.0 (non-commercial); the site credits DBCA.

## Power, mines and past fires (milestone 4b)

`python -m swciv.energy_mines` builds the generator and mine layers (standard library). `python -m swciv.firehistory` builds the past-fires layer (needs shapely, takes about 12 minutes). `make build` runs both after the parks step.

**Power stations and batteries.** WARDA Energy Project Tracker (WARDA-009), operating projects only: 11 sites. Toggle "Power stations and batteries". Symbols: squares for coal, gas and diesel, diamonds for batteries, sized by MW. Hover or tap shows name, type, capacity in MW (and MWh for batteries), status and owner. There are no operating wind or solar farms in the region in this dataset; the wind and solar projects listed are proposals and are not shown.

| Site | Type | MW | Owner (as given) |
|---|---|---|---|
| Muja Coal Power Station (Units 6, 7, 8) | Coal | 654 | Synergy |
| Collie BESS - Synergy | Battery | 500 (2,400 MWh) | Synergy |
| Bluewaters Coal Power Station | Coal | 466 | Kansai Electric Power Company, Sumitomo Corporation |
| Collie BESS - Neoen - Stage 2 | Battery | 341 (1,363 MWh) | Neoen (spelt "Neon" in the source) |
| Collie Coal Power Station | Coal | 340 | Synergy |
| Kemerton Power Station | Gas | 310 | RATCH - Australia |
| Collie BESS - Neoen - Stage 1 | Battery | 219 (877 MWh) | Neoen (spelt "Neon" in the source) |
| Worsley Cogeneration Power Station | Gas | 160 | Worsley Alumina Pty Ltd |
| Worsley Power Station | Coal | 120 (from Geoscience Australia) | BHP/South 32 |
| Picton Power Station | Diesel | 9.9 | Tesla Corporation |
| Kemerton Peaking Power Station | Diesel | 9.9 | Tesla Corporation |

Muja is listed as "Operational - Asset To Be Retired".

**Mines, quarries and processing plants.** MINEDEX (DMIRS-001), operating sites only: 179 sites. Toggle "Mines, quarries and processing plants". Triangles are mines (17), small circles are quarries and pits for construction materials (133), squares are processing plants (29). Hover or tap shows name, kind, commodity, status and project. The 17 operating mines: 5 coal (Collie), 4 lithium-tantalum-tin (Greenbushes), 3 mineral sands, 3 agricultural lime or limesand, 1 bauxite (Willowdale) and 1 silica sand. The quarries are mostly gravel (42) and sand (40), plus limestone, aggregate and similar. MINEDEX has no operator field, so the project name is shown instead.

**Past fires.** National Bushfire Historical Extents version 5 (CC BY 4.0), WA records supplied by DBCA. Toggle "Past fires, by years since last fire". The region is split into patches by the year of the most recent recorded fire, with later fires drawn over earlier ones, for fires from 2016 on. Darker red means burnt more recently. Hover or tap shows the year of the last fire, years before 2026, the previous recorded fire year, and the patch area.

- About **8,016 km²** had its latest recorded fire in 2016 to 2026.
- About **3,730 km²** burnt at least once from 1 July 2021 to 5 June 2026 (the last 5 years of records).
- About **18,370 km²** has a recorded fire at some time since the records began (from 1937), out of a region box of about 38,747 km² that includes sea.
- Area burnt by fire season (July to June), counting overlapping fires once: 2015/16 942 km², 2016/17 1,092 km², 2017/18 896 km², 2018/19 1,022 km², 2019/20 577 km², 2020/21 797 km², 2021/22 1,069 km², 2022/23 654 km², 2023/24 517 km², 2024/25 928 km², 2025/26 600 km² (season not finished in the data).

**City panel.** Adds the last recorded fire within 5 km of the city (date and type), and the nearest operating power station or battery and mine, quarry or processing plant, with distance from the city boundary. For example Busselton: last recorded fire within 5 km on 25 March 2026 (bushfire); nearest power station Picton (diesel, 9.9 MW), 41.2 km; nearest quarry 0.3 km.

**Caveats.**
1. The national dataset includes many small recorded incidents (for example small bushfires near towns, bonfires and campfires), so "last fire near a city" is often a small incident, not a large bushfire.
2. Records run to 5 June 2026. Fires after that are not included. Years since the last fire are counted to 2026.
3. Like DBCA-060, the WA records are mainly fires on or near DBCA-managed land and fires recorded by the agencies; they are not a complete map of every fire on private land.
4. Generator details come from WARDA, which compiles public reports. Capacities can differ from other lists: Geoscience Australia lists Muja D at 454 MW and Collie (Bluewaters) at 416 MW, while WARDA lists 654 MW for Muja units 6 to 8 and 466 MW for Bluewaters.
5. MINEDEX sites are points, not mine boundaries. Quarry names often include lot numbers and landholder names as recorded.
6. The past-fires file is about 7.4 MB (about 1.3 MB compressed), the largest layer. It loads only when switched on. Patches smaller than 0.01 km² are dropped.
7. WARDA is CC BY-NC 4.0 (non-commercial).

The live site is served from the `gh-pages` branch (a copy of `site/`), republished after each push to `main`.

## Gold estimate (milestone 3)

Gold is an **estimate** of the yearly economic output produced where people work, in Australian dollars at 2020-21 prices. The ABS publishes gross domestic product by state only, not by town or SA2, so local output has to be estimated.

**Method**

1. For each of the 19 ANZSIC industry divisions, national gross value added (GVA) per worker = national GVA for 2020-21 (ABS Australian System of National Accounts 2025-26, Table 5, current prices) divided by employed persons in that industry by place of work from Census 2021 (Working Population Profile, Australia).
2. Each SA2's average output per job is its Census 2021 industry mix by place of work, weighted by those national values per worker. Jobs with industry not stated get the SA2 average.
3. Each SA2's estimated output = its jobs x its average output per job, placed on hexes exactly as the jobs layer places jobs (milestone 1b).
4. Cities get gold from the hex layer, shared out by where residents live, the same way as city jobs (milestone 2b).

**Sources**: ABS 5204.0 Australian System of National Accounts, 2025-26, Table 5 GVA by Industry, released 23 October 2026, CC BY 4.0. ABS Census 2021 Working Population Profile (Australia and WA), CC BY 4.0. Cached extract: `data/raw/abs_gva_industry_employment.json`.

**Headline figures (estimates)**: about $12.6 billion a year of estimated output on the grid. Highest SA2s: Murray (partly in the region, alumina refining) about $2.0 billion, South Bunbury - Bunbury about $1.6 billion, Collie about $1.5 billion. By city: Bunbury about $4.7 billion, Busselton about $1.3 billion, Collie about $1.2 billion. Output per job ranges from about $123,000 (Busselton) to about $311,000 (Bridgetown) and about $304,000 (Collie), because mining and utilities have much higher national output per worker than retail, health or tourism.

**Caveats**

- National output per worker is applied to local jobs, so local productivity differences (for example a very large or very old mine) are not captured.
- Jobs within each SA2 are placed by where residents live, so gold within an SA2 is also estimated.
- Current prices for 2020-21; mining value added moves a lot with commodity prices.
- Ownership of dwellings (imputed rent) is not an industry and is left out.
- SA2s on the edge of the region extend beyond the grid, so the grid total is a little less than the sum of those SA2s.

**Sanity check against published figures.** The South West Development Commission's 2026 annual report (tabled in the WA Parliament) gives the South West region's gross regional product as $18.65 billion (REMPLAN 2025R2, https://www.parliament.wa.gov.au/publications/tabledpapers.nsf/displaypaper/4211520c9f37d770eb522fa848258e7600086242/$file/tp1520.pdf). The gold estimate on the grid is about $12.6 billion, and the 27 SA2s whose place-of-work data is used total about $16.0 billion. The two are the same order of magnitude, but they are not directly comparable: the SWDC region is 12 local government areas, while the map's box also takes in parts of Murray, Waroona, Denmark, Kojonup and Wagin; gold is industry gross value added for 2020-21 in current prices and leaves out ownership of dwellings, while GRP is for a later year and includes dwellings and taxes less subsidies on products; and the SA2 list includes SA2s that lie only partly in the box. So the comparison supports the order of magnitude only.


Rebuild with `python3 -m swciv.gold` (runs as part of `python3 -m swciv.build`).

## Wonders, lenses and advisors (milestone 5)

**Wonders** are chosen only by these published rules. Each wonder on the map shows its rule and source when tapped.

| Rule | Wonder | Source | Licence |
|---|---|---|---|
| W1 | Every declared World Heritage property (not a buffer zone) that intersects the region | DCCEEW, Australia, World Heritage Areas (dataset updated 30 June 2026) | CC BY 4.0 |
| W2 | Every place on the National Heritage List with status "Listed place" that intersects the region | DCCEEW, National Heritage List Spatial Database (public) (dataset updated 20 November 2026) | CC BY 4.0 |
| W3 | Every national park with at least 200 km² inside the region | DBCA Legislated Lands and Waters (DBCA-011) | CC BY-NC 4.0 |
| W4 | Every place on the WA State Register of Heritage Places (not its child records) whose mapped area is at least 50 hectares | Heritage Council WA - State Register (DPLH-006), SLIP public service | CC BY 3.0 AU |

The 200 km² and 50 ha thresholds are our own cut-offs, chosen so that wonders stay few; they are stated here and in each wonder's tooltip. All datasets were public downloads or public services with no login, fetched 31 December 2026. The State Register download itself needs a SLIP login, so the public map service was used instead.

**Wonders in the South West (13)**

- W1 World Heritage: none in the region. The nearest WA properties are Fremantle Prison, Shark Bay, the Ningaloo Coast, Purnululu and Murujuga.
- W2 National Heritage: none in the region.
- W3 National parks of 200 km² or more (7): D'Entrecasteaux (1,206 km²), Shannon (530), Mount Frankland South (294), Wellington (246), Leeuwin-Naturaliste (217), Kingston (212), Blackwood River (205).
- W4 State Register places of 50 ha or more (6): Pemberton-Northcliffe Railway & Railway Station (217 ha), Inlet Park and Chapman's Mill (82 ha), Ellensbrook (80 ha), Donnelly River Mill & Townsite Precinct (74 ha), Wellington Dam (64 ha), St Erney's Homestead (63 ha).

**Heritage places**: all 137 State Register places in the region are shown as a separate layer, with name, place number, location and a link to the Heritage Council record.

**Lenses** are buttons above the colour modes:
- Terrain: terrain colours.
- Economy: Gold colour mode (estimated output).
- Fire risk: fire-exposure indicator, with past fires shown.
- Tourism and culture: parks and reserves, wonders and State Register heritage places.

**Advisors** are a short note under the lens buttons that sums up what the current lens shows, using only figures already in the map data. For example, the fire advisor says how many land hexes have at least half their area within 2 km of a park or forest edge, and repeats that this is an indicator, not a BAL rating.

**Caveats**: visitor numbers are not included, because no public visitor dataset by place was used. Park areas are measured inside the region, so a park that continues past the edge counts only its part inside.

Rebuild with `python3 -m swciv.wonders` (runs as part of `python3 -m swciv.build` when shapely is installed).

## Western Australia overview (milestone 6, first slice)

A separate page, `site/wa/`, shows a coarse hex grid over all of Western Australia, linked from the South West map.

- **Grid**: 7,515 pointy-top hexes at 25 km spacing (about 541 km² each), from 112.5° E to 129.0° E and 35.3° S to 13.4° S. 4,835 hexes have some land.
- **Elevation and terrain**: Copernicus DEM GLO-90 via the Open-Meteo Elevation API (CC BY 4.0), fetched 31 December 2026. Same method as the South West grid: 7 sample points per hex, land share is the share of points above 0 m, and terrain uses the same thresholds (plains up to 100 m, hills up to 250 m, highlands above). Terrain: 3,326 highlands, 983 hills, 526 plains, 2,680 sea.
- **Colours**: Terrain and Elevation modes, with hover or tap details for each hex.
- The highest mean hex elevation is 848 m in the Pilbara. A 25 km hex averages 7 samples, so single peaks are smoothed out.

**Caveats**

- Population, dwellings, jobs, gold, cities, parks, fire, power, mines and wonders are not yet on the WA grid. The ABS website and its ArcGIS services were unavailable on 31 December 2026 (the ABS says they return from 4 January 2027), so statewide Census data could not be downloaded.
- The local projection is centred on WA, so hex shapes and areas are approximate away from the centre.
- The eastern edge is cut at 129° E, close to the WA border, so a few hexes may include small parts of South Australia or the Northern Territory, and small parts of WA east of 129° E are left out.
- Offshore territories (Christmas Island, Cocos (Keeling) Islands) are not included.

Rebuild: `python3 -m swciv.wa` from the cached `data/raw/wa_elevation.json.gz`. To refresh the cache, `python3 -m swciv.wa fetch`, or `python3 -m swciv.wa_fetch_resume` which saves each batch to disk and waits out Open-Meteo's hourly limit.

## Roadmap

| # | Milestone | State |
|---|---|---|
| 0 | Hex grid, config, elevation and places, static viewer, tests | Done |
| 1 | Census 2021 population and dwellings on hexes (Mesh Block areal weighting), population layer in the viewer | **Done** |
| 1b | Jobs by place of work (Working Population Profile, SA2) placed on hexes, jobs layer in the viewer | **Done (estimated within SA2)** |
| 1c | Finer jobs: DZN place-of-work data (TableBuilder Pro) if it can be obtained; SA2 industry of employment by place of work is now cached and used for city districts | Blocked: needs ABS TableBuilder Pro |
| 2 | Towns as cities (ABS Urban Centres and Localities), size tiers, districts (land use and industry), cities layer and hover in the viewer | **Done** (industry specialisations estimated) |
| 2b | City detail panel: citizens, estimated jobs, jobs-to-residents ratio, districts and top industries; works on a phone | **Done** |
| 3 | Gold estimate, with method and caveats shown in the UI | **Done, estimated** |
| 4a | Parks and reserves (DBCA legislated lands and waters), DBCA indicative prescribed-burn plan, fire-exposure indicator, parks line in the city panel | **Done**. DBCA fire history skipped: download needs a login |
| 4b | Power stations and batteries, mines, quarries and processing plants, past fires by years since last fire, nearest sites and last fire in the city panel | **Done**. DBCA-060 itself still needs a login; national Bushfire Historical Extents used instead |
| 5 | Wonders by published rules, plus lenses and advisors | **Done** |
| 6 | Scale to all of WA (coarser hexes at low zoom), then Australia | **First slice done**: WA overview grid with elevation and terrain. Still to do: population, jobs, cities and other layers on the WA grid, finer hexes when zoomed in, then Australia |

## Licence and attribution

Code: MIT (see `LICENSE`). Data keeps its own licences: elevation from Copernicus DEM via Open-Meteo (CC BY 4.0), including the WA overview grid, places © OpenStreetMap contributors (ODbL). Base map tiles © OpenStreetMap contributors. Population, dwellings and jobs: © Commonwealth of Australia (Australian Bureau of Statistics), Census 2021 Mesh Block counts, Working Population Profile and ASGS Edition 3, CC BY 4.0. Gold estimate: ABS Australian System of National Accounts, CC BY 4.0. ABS data used with permission from the Australian Bureau of Statistics. Parks and burn layers: © Department of Biodiversity, Conservation and Attractions, DBCA-011, DBCA-009 and DBCA-007, CC BY-NC 4.0. Generators: WARDA Energy Project Tracker (CC BY-NC 4.0) and Geoscience Australia (CC BY 4.0). Mines: MINEDEX, © Department of Energy, Mines, Industry Regulation and Safety (CC BY 4.0). Wonders and heritage: DCCEEW World Heritage Areas and National Heritage List (CC BY 4.0), Heritage Council WA State Register DPLH-006 (CC BY 3.0 AU). Past fires: National Bushfire Intelligence Capability / Geoscience Australia, Bushfire Historical Extents (CC BY 4.0), WA records from DBCA. Future Geoscience Australia and WA government data will carry their own CC BY terms and be credited here. Not affiliated with Karpathy or the Civilization franchise.
