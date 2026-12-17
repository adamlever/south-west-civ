# South West Civ

An Australian take on [Andrej Karpathy's US Civ map](https://karpathy.ai/usaciv/): real public data translated into Civilization terms on a hex grid. This one starts in **South West WA** (Capes, Busselton, Augusta-Margaret River, Bunbury and the wider south-west corner), with room to scale to WA, then Australia.

> **Status: milestone 2b.** A working hex grid with real elevation, real place names, **ABS Census 2021 population and dwellings**, and **jobs by place of work** on every hex, in a static viewer (Terrain, Elevation, Population and Jobs colour modes, with hover values). The jobs per hex are an **estimate** of where each SA2's jobs sit (see below). **Towns are now cities**: ABS Urban Centres and Localities with size tiers and districts, shown with a cities layer toggle. Clicking a city opens a detail panel. Gold is not built yet. Nothing in the repo is simulated or made up.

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
| Production / power | AEMO generators and Geoscience Australia mines | Planned |
| Culture / wonders | Parks (CAPAD), tourism visitors, heritage sites, chosen by published rules | Planned |
| Hazards | DBCA fire history, BoM climate | Planned |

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
| DBCA Fire History (DBCA-060) | Historic fire footprints | [data.wa.gov.au dataset](https://catalogue.data.wa.gov.au/dataset/dbca-fire-history) |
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

The live site is served from the `gh-pages` branch (a copy of `site/`), republished after each push to `main`.

## Roadmap

| # | Milestone | State |
|---|---|---|
| 0 | Hex grid, config, elevation and places, static viewer, tests | Done |
| 1 | Census 2021 population and dwellings on hexes (Mesh Block areal weighting), population layer in the viewer | **Done** |
| 1b | Jobs by place of work (Working Population Profile, SA2) placed on hexes, jobs layer in the viewer | **Done (estimated within SA2)** |
| 1c | Finer jobs: DZN place-of-work data (TableBuilder Pro) if it can be obtained; SA2 industry of employment by place of work is now cached and used for city districts | Next |
| 2 | Towns as cities (ABS Urban Centres and Localities), size tiers, districts (land use and industry), cities layer and hover in the viewer | **Done** (industry specialisations estimated) |
| 2b | City detail panel: citizens, estimated jobs, jobs-to-residents ratio, districts and top industries; works on a phone | **Done** |
| 3 | Gold estimate, with method and caveats shown in the UI | |
| 4 | Land layers: CAPAD parks, DBCA fire history, AEMO generators, mines | |
| 5 | Wonders by published rules, plus lenses and advisors | |
| 6 | Scale to all of WA (coarser hexes at low zoom), then Australia | |

## Licence and attribution

Code: MIT (see `LICENSE`). Data keeps its own licences: elevation from Copernicus DEM via Open-Meteo (CC BY 4.0), places © OpenStreetMap contributors (ODbL). Base map tiles © OpenStreetMap contributors. Population, dwellings and jobs: © Commonwealth of Australia (Australian Bureau of Statistics), Census 2021 Mesh Block counts, Working Population Profile and ASGS Edition 3, CC BY 4.0. ABS data used with permission from the Australian Bureau of Statistics. Future Geoscience Australia and WA government data will carry their own CC BY terms and be credited here. Not affiliated with Karpathy or the Civilization franchise.
