// Minimal viewer: loads data/grid.geojson (built by `make build`) and draws it with Leaflet.
const TERRAIN = {
  sea: '#a8cde8', plains: '#b9d98b', hills: '#d9c27a', highlands: '#a9825a', unknown: '#cccccc',
};
const ELEV_STOPS = [[0, '#d7ecb0'], [50, '#a8d18d'], [100, '#e3d58a'], [200, '#c9965b'], [300, '#8c5a3a']];

// Population per hex (ABS Census 2021 usual residents, apportioned by area). Classes, not a gradient,
// because most hexes are bush and a few are towns.
const POP_STOPS = [[0, '#f2f2f2', 'none'], [1, '#fff3c4', '1 to 24'], [25, '#fed976', '25 to 99'],
  [100, '#fd8d3c', '100 to 499'], [500, '#e31a1c', '500 to 1,999'], [2000, '#a50f15', '2,000 to 4,999'],
  [5000, '#4d0010', '5,000+']];

function popColour(pop) {
  if (pop === null || pop === undefined) return TERRAIN.unknown;
  let c = POP_STOPS[0][1];
  for (const [limit, colour] of POP_STOPS) if (pop >= limit) c = colour;
  return c;
}
// Jobs per hex (ABS Census 2021 Working Population Profile, place of work, by SA2, placed on hexes by
// an estimate: see docs/DECISIONS.md). Same class breaks as population, blue palette.
const JOB_STOPS = [[0, '#f2f2f2', 'none'], [1, '#deebf7', '1 to 24'], [25, '#9ecae1', '25 to 99'],
  [100, '#4292c6', '100 to 499'], [500, '#2171b5', '500 to 1,999'], [2000, '#084594', '2,000 to 4,999'],
  [5000, '#08306b', '5,000+']];

function jobColour(jobs) {
  if (jobs === null || jobs === undefined) return TERRAIN.unknown;
  let c = JOB_STOPS[0][1];
  for (const [limit, colour] of JOB_STOPS) if (jobs >= limit) c = colour;
  return c;
}

const fmt = (n) => Math.round(n).toLocaleString('en-AU');

function elevColour(e) {
  if (e === null || e === undefined) return TERRAIN.unknown;
  let c = ELEV_STOPS[0][1];
  for (const [limit, colour] of ELEV_STOPS) if (e >= limit) c = colour;
  return c;
}

const map = L.map('map');
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
  maxZoom: 17,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
}).addTo(map);

let layerMode = 'terrain';
let HEX_KM2 = 21.65; // replaced from metadata once loaded
let gridLayer, placeLayer;

const style = (f) => ({
  weight: 0.6, color: '#fff', fillOpacity: 0.62,
  fillColor: layerMode === 'terrain' ? TERRAIN[f.properties.terrain]
    : layerMode === 'population' ? popColour(f.properties.pop)
    : layerMode === 'jobs' ? jobColour(f.properties.jobs)
    : (f.properties.terrain === 'sea' ? TERRAIN.sea : elevColour(f.properties.elev_m)),
});

function legend() {
  const items = layerMode === 'terrain'
    ? Object.entries(TERRAIN).filter(([k]) => k !== 'unknown')
    : layerMode === 'population'
      ? POP_STOPS.map(([, c, label]) => [label + (label === 'none' ? '' : ' people'), c])
    : layerMode === 'jobs'
      ? JOB_STOPS.map(([, c, label]) => [label + (label === 'none' ? '' : ' jobs'), c])
      : [['sea', TERRAIN.sea], ...ELEV_STOPS.map(([m, c]) => [`${m}+ m`, c])];
  document.getElementById('legend').innerHTML = items
    .map(([k, c]) => `<div><span class="swatch" style="background:${c}"></span>${k}</div>`).join('');
}

fetch('data/grid.geojson').then((r) => r.json()).then((fc) => {
  const m = fc.metadata;
  HEX_KM2 = (Math.sqrt(3) / 2) * m.hex_spacing_km ** 2;
  const cen = m.census;
  document.getElementById('meta').textContent =
    `${fc.features.length} hexes, ${m.hex_spacing_km} km spacing. ` +
    `${fmt(cen.persons_on_grid)} Census 2021 residents and about ${fmt(m.jobs.jobs_on_grid)} jobs (estimated placement) on the grid. ` +
    `Data: ${m.sources.join('; ')}.`;
  gridLayer = L.geoJSON(fc, {
    style,
    onEachFeature: (f, layer) => {
      const p = f.properties;
      layer.bindTooltip(
        `<b>${p.place || 'Hex ' + p.id}</b>${p.place ? ' (' + p.place_type + ')' : ''}<br>` +
        `${p.terrain}, mean land elevation ${p.elev_m} m, ${Math.round(p.land_frac * 100)}% land<br>` +
        `<b>Population ${fmt(p.pop)}</b> (${fmt(p.pop / HEX_KM2)} per km&sup2;), ${fmt(p.dwellings)} dwellings` +
        `<br><b>Jobs ${fmt(p.jobs)}</b> (estimated)` +
        `<br><span class="note">Census 2021. Population apportioned by area from Mesh Blocks; jobs are SA2 place-of-work totals placed by residents</span>`);
    },
  }).addTo(map);
  placeLayer = L.layerGroup(fc.features.filter((f) => f.properties.place).map((f) => {
    return L.marker([f.properties.lat, f.properties.lon], { interactive: false, icon: L.divIcon({
      className: 'place-label', html: f.properties.place, iconSize: [0, 0] }) });
  })).addTo(map);
  map.fitBounds(gridLayer.getBounds());
  legend();
});

document.querySelectorAll('input[name=layer]').forEach((el) => el.addEventListener('change', (e) => {
  layerMode = e.target.value;
  if (gridLayer) gridLayer.setStyle(style);
  legend();
}));
document.getElementById('places').addEventListener('change', (e) => {
  if (!placeLayer) return;
  e.target.checked ? placeLayer.addTo(map) : map.removeLayer(placeLayer);
});
