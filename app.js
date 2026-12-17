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
let gridLayer, placeLayer, cityLayer;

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

// Cities (milestone 2): ABS Urban Centres and Localities 2021 footprints, with tier, Census population,
// land-use districts (Mesh Block categories) and estimated industry specialisations.
const TIER_STYLE = {
  'Major city': { radius: 11, color: '#6a1b9a' },
  City: { radius: 9, color: '#8e24aa' },
  Town: { radius: 7, color: '#ab47bc' },
  'Small town': { radius: 5.5, color: '#ce93d8' },
  Locality: { radius: 4, color: '#e1bee7' },
};
const pct = (x) => `${Math.round(x * 100)}%`;

function cityTooltip(p) {
  const lu = p.land_use_districts.length
    ? p.land_use_districts.map((d) => `${d.district} (${d.area_km2} km&sup2;)`).join(', ')
    : 'none recorded';
  const ind = p.top_industries.length
    ? p.top_industries.map((d) => `${d.industry} ${pct(d.share)}`).join(', ')
    : 'not available';
  return `<b>${p.name}</b> &middot; ${p.tier}<br>` +
    `Population ${fmt(p.population)}, ${fmt(p.dwellings)} dwellings (Census 2021)<br>` +
    `<b>Districts (land use):</b> ${lu}<br>` +
    `<b>Top industries (estimated):</b> ${ind}<br>` +
    `<span class="note">ABS Urban Centre/Locality. Industry mix estimated from SA2 place-of-work data. Click for details</span>`;
}

fetch('data/cities.geojson').then((r) => r.json()).then((fc) => {
  const shapes = L.geoJSON(fc, {
    style: { color: '#6a1b9a', weight: 1.5, fillColor: '#ab47bc', fillOpacity: 0.12, dashArray: '4 3' },
    onEachFeature: (f, layer) => {
      layer.bindTooltip(cityTooltip(f.properties));
      layer.on('click', () => { layer.closeTooltip(); showCity(f.properties); });
    },
  });
  const marks = L.layerGroup(fc.features.map((f) => {
    const p = f.properties;
    const t = TIER_STYLE[p.tier] || TIER_STYLE.Locality;
    const dot = L.circleMarker([p.lat, p.lon], {
      radius: t.radius, color: '#fff', weight: 1.5, fillColor: t.color, fillOpacity: 0.9,
    }).bindTooltip(cityTooltip(p)).on('click', function () { this.closeTooltip(); showCity(p); });
    const label = L.marker([p.lat, p.lon], { icon: L.divIcon({
      className: 'city-label', html: `${p.name}<small>${p.tier}</small>`, iconSize: [0, 0] }) })
      .bindTooltip(cityTooltip(p)).on('click', function () { this.closeTooltip(); showCity(p); });
    return L.layerGroup([dot, label]);
  }));
  cityLayer = L.layerGroup([shapes, marks]);
  const box = document.getElementById('cities');
  if (box.checked) cityLayer.addTo(map);
  box.addEventListener('change', (e) => {
    e.target.checked ? cityLayer.addTo(map) : map.removeLayer(cityLayer);
  });
});

// City detail panel (milestone 2b). Opens when a city marker or footprint is clicked.
function showCity(p) {
  const differs = Math.abs(p.residents_hex - p.citizens) >= 1;
  const lu = p.land_use_districts.length
    ? '<ul>' + p.land_use_districts.map((d) => `<li>${d.district}: ${d.area_km2} km&sup2; (${d.mesh_blocks} Mesh Block${d.mesh_blocks === 1 ? '' : 's'})</li>`).join('') + '</ul>'
    : '<p>None recorded</p>';
  const ind = p.top_industries.length
    ? '<ol>' + p.top_industries.map((d) => `<li>${d.industry} ${pct(d.share)}</li>`).join('') + '</ol>'
    : '<p>Not available</p>';
  const ratio = p.jobs_per_resident === null || p.jobs_per_resident === undefined
    ? 'not available' : `${p.jobs_per_resident.toFixed(2)} jobs per resident`;
  document.getElementById('city-detail-body').innerHTML =
    `<h2>${p.name}</h2><p class="tier">${p.tier}${p.ucl_class !== p.tier ? ' &middot; ' + p.ucl_class : ''}</p>` +
    `<dl>` +
    `<dt>Citizens</dt><dd>${fmt(p.citizens)} <span class="note">Census 2021 usual residents, Urban Centre/Locality</span></dd>` +
    (differs ? `<dt>Residents from hex data</dt><dd>${fmt(p.residents_hex)}</dd>` : '') +
    `<dt>Jobs <span class="est">estimated</span></dt><dd>${fmt(p.jobs_hex)}</dd>` +
    `<dt>Jobs-to-residents ratio <span class="est">estimated</span></dt><dd>${ratio}</dd>` +
    `<dt>Dwellings</dt><dd>${fmt(p.dwellings)}</dd>` +
    `</dl>` +
    `<h3>Main land-use districts</h3>${lu}` +
    `<h3>Top industries <span class="est">estimated</span></h3>${ind}` +
    `<p class="note">Jobs are ABS place-of-work totals for SA2s, placed on hexes and shared out to the city by where residents live. ` +
    `They are estimates, not counts of jobs inside the city boundary.` +
    (p.name === 'Bunbury' ? ' The Davenport industrial area lies inside Bunbury, but its jobs were placed by residents, so they sit partly in neighbouring Bunbury hexes.' : '') +
    `</p>`;
  document.getElementById('city-detail').hidden = false;
}

function hideCity() { document.getElementById('city-detail').hidden = true; }
document.getElementById('city-close').addEventListener('click', hideCity);
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') hideCity(); });
