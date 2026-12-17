PY ?= python3

.PHONY: build parks fire energy test fetch serve all
all: test build

build:   ## cached raw data -> site/data/grid.geojson (offline)
	$(PY) -m swciv.build

test:    ## stdlib unittest, no dependencies
	$(PY) -m unittest discover -s tests -v

fetch:   ## refresh data/raw from the live APIs (slow; needs internet)
	$(PY) -m swciv.fetch

serve:   ## viewer at http://localhost:8000
	$(PY) -m http.server 8000 --directory site

parks:   ## parks, prescribed burns and fire-exposure indicator (needs shapely)
	$(PY) -m swciv.parks

fire:    ## past fires layer and last fire near each city (needs shapely; slow, about 12 minutes)
	$(PY) -m swciv.firehistory

energy:  ## power stations, batteries, mines and quarries
	$(PY) -m swciv.energy_mines
