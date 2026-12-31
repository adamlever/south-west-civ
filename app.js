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

const fmtDate = (d) => { const [y, m, dd] = d.split('-').map(Number); return `${dd} ${['January','February','March','April','May','June','July','August','September','October','November','December'][m - 1]} ${y}`; };
const distText = (km) => (km < 0.05 ? 'inside the city' : `${km.toFixed(1)} km from the city boundary`);
// Gold (milestone 3): estimated yearly output per hex, AUD million, 2020-21 prices.
const GOLD_STOPS = [[0, '#f2f2f2', 'none'], [0.01, '#fff7bc', 'under 10'], [10, '#fee391', '10 to 49'],
  [50, '#fec44f', '50 to 199'], [200, '#fe9929', '200 to 499'], [500, '#cc4c02', '500 to 999'], [1000, '#662506', '1,000+']];
function goldColour(g) {
  if (g === null || g === undefined) return TERRAIN.unknown;
  if (g < 0.01) return GOLD_STOPS[0][1];
  let c = GOLD_STOPS[1][1];
  for (const [limit, colour] of GOLD_STOPS.slice(1)) if (g >= limit) c = colour;
  return c;
}
const goldText = (m) => (m >= 1000 ? `$${(m / 1000).toFixed(2)} billion` : `$${Math.round(m)} million`);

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

// Fire-exposure indicator: share of the hex within 2 km of the boundary of DBCA parks, reserves and
// state forest. An indicator only, not a BAL rating.
const EDGE_STOPS = [[0, '#f2f2f2', 'none'], [0.001, '#fee5d9', 'under 25%'], [0.25, '#fcae91', '25 to 49%'],
  [0.5, '#fb6a4a', '50 to 74%'], [0.75, '#cb181d', '75 to 99%'], [0.9995, '#67000d', 'all of the hex']];

function edgeColour(x) {
  if (x === null || x === undefined) return TERRAIN.unknown;
  let c = EDGE_STOPS[0][1];
  for (const [limit, colour] of EDGE_STOPS) if (x >= limit) c = colour;
  return c;
}

const style = (f) => ({
  weight: 0.6, color: '#fff', fillOpacity: 0.62,
  fillColor: layerMode === 'terrain' ? TERRAIN[f.properties.terrain]
    : layerMode === 'population' ? popColour(f.properties.pop)
    : layerMode === 'jobs' ? jobColour(f.properties.jobs)
    : layerMode === 'gold'
      ? (f.properties.terrain === 'sea' && !f.properties.gold_musd ? TERRAIN.sea : goldColour(f.properties.gold_musd))
    : layerMode === 'edge'
      ? (f.properties.terrain === 'sea' ? TERRAIN.sea : edgeColour(f.properties.edge_share))
    : (f.properties.terrain === 'sea' ? TERRAIN.sea : elevColour(f.properties.elev_m)),
});

function legend() {
  const items = layerMode === 'terrain'
    ? Object.entries(TERRAIN).filter(([k]) => k !== 'unknown')
    : layerMode === 'population'
      ? POP_STOPS.map(([, c, label]) => [label + (label === 'none' ? '' : ' people'), c])
    : layerMode === 'jobs'
      ? JOB_STOPS.map(([, c, label]) => [label + (label === 'none' ? '' : ' jobs'), c])
    : layerMode === 'gold'
      ? GOLD_STOPS.map(([, c, label]) => [label + (label === 'none' ? '' : ' $m a year'), c])
    : layerMode === 'edge'
      ? [['sea', TERRAIN.sea], ...EDGE_STOPS.map(([, c, label]) => [label, c])]
      : [['sea', TERRAIN.sea], ...ELEV_STOPS.map(([m, c]) => [`${m}+ m`, c])];
  const goldNote = layerMode === 'gold'
    ? '<div class="note">Estimated yearly output, 2020-21 prices: jobs by industry x national output per worker. An estimate, not a measured figure.</div>' : '';
  const note = layerMode === 'edge'
    ? '<div class="note">Share of each hex within 2 km of a park, reserve or state forest boundary (DBCA). An indicator only, not a BAL rating.</div>' : '';
  document.getElementById('legend').innerHTML = items
    .map(([k, c]) => `<div><span class="swatch" style="background:${c}"></span>${k}</div>`).join('') + note + goldNote;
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
        `<br><b>Gold ${goldText(p.gold_musd || 0)}</b> a year <span class="note">(estimated output)</span>` +
        `<br>Park or forest: ${pct(p.park_share || 0)} of hex; within 2 km of a park or forest edge: ${pct(p.edge_share || 0)} <span class="note">(indicator, not a BAL rating)</span>` +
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
    (p.gold_musd === undefined ? '' : `<dt>Gold <span class="est">estimated</span></dt><dd>${goldText(p.gold_musd)} a year` +
      (p.gold_per_job ? ` <span class="note">(about $${fmt(p.gold_per_job)} per job)</span>` : '') + '</dd>') +
    `<dt>Dwellings</dt><dd>${fmt(p.dwellings)}</dd>` +
    `</dl>` +
    (p.park_km2_within_2km === undefined ? '' :
      `<h3>Parks and fire</h3><p>${km2(p.park_km2_within_city)} km&sup2; of DBCA parks, reserves and forest inside the city; ` +
      `${km2(p.park_km2_within_2km)} km&sup2; within 2 km of it. ${pct(p.edge_share)} of the city lies within 2 km of a park or forest edge ` +
      `<span class="note">(fire-exposure indicator, not a BAL rating)</span>. ` +
      (p.last_fire_nearby ? `Last recorded fire within 5 km: ${fmtDate(p.last_fire_nearby.date)}` +
        (p.last_fire_nearby.type ? ` (${p.last_fire_nearby.type.toLowerCase()})` : '') +
        (p.last_fire_inside_city && p.last_fire_inside_city !== p.last_fire_nearby.date ? `; inside the city itself: ${fmtDate(p.last_fire_inside_city)}` : '') +
        '. ' : (p.last_fire_nearby === null ? 'No recorded fire within 5 km. ' : '')) +
      `</p>`) +
    ((p.nearest_generator || p.nearest_mine) ?
      `<h3>Power and mining nearby</h3><p>` +
      (p.nearest_generator ? `Nearest operating power station or battery: ${p.nearest_generator.name} (${p.nearest_generator.type.toLowerCase()}` +
        (p.nearest_generator.capacity_mw ? `, ${p.nearest_generator.capacity_mw} MW` : '') + `), ${distText(p.nearest_generator.km)}. ` : '') +
      (p.nearest_mine ? `Nearest operating mine, quarry or processing plant: ${p.nearest_mine.name} (${p.nearest_mine.kind.toLowerCase()}` +
        (p.nearest_mine.commodity ? `, ${p.nearest_mine.commodity}` : '') + `), ${distText(p.nearest_mine.km)}.` : '') +
      `</p>` : '') +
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

// Parks and prescribed burns (milestone 3). DBCA Legislated Lands and Waters (DBCA-011) and the
// DBCA 3 Year Burn Options Program (DBCA-009, indicative). DBCA fire history is not shown: it needs a login.
const PARK_COLOURS = {
  'National Park': '#2e7d32',
  'Conservation Park': '#66bb6a',
  'Nature Reserve': '#9ccc65',
  'State Forest': '#1b5e20',
  'Timber Reserve': '#827717',
  'Section 5(1)(g) Reserve': '#00897b',
  'Section 5(1)(h) Reserve': '#4db6ac',
  'Marine Park': '#29b6f6',
  'Section 34A Freehold': '#a1887f',
  'Section 131 Freehold': '#bcaaa4',
};
const parkColour = (cat) => PARK_COLOURS[cat] || '#888';
const BURN_COLOURS = { '2026/27': '#e65100', '2027/28': '#fb8c00', '2028/29': '#ffd54f' };
const burnColour = (y) => BURN_COLOURS[y] || '#999';
const km2 = (x) => (x >= 10 ? fmt(x) : x.toFixed(1));

function areaText(ha) {
  return ha >= 100 ? `${fmt(ha / 100)} km²` : `${fmt(ha)} ha`;
}

map.createPane('parksPane').style.zIndex = 420;
map.createPane('burnsPane').style.zIndex = 430;
let parksLayer, burnsLayer, parksMeta, burnsMeta;

function overlayLegend() {
  let html = '';
  if (parksLayer && map.hasLayer(parksLayer) && parksMeta) {
    html += '<div><b>Parks and reserves</b></div>' + Object.keys(parksMeta.area_km2_by_category)
      .map((c) => `<div><span class="swatch" style="background:${parkColour(c)}"></span>${c}</div>`).join('');
  }
  if (burnsLayer && map.hasLayer(burnsLayer) && burnsMeta) {
    html += '<div><b>Planned prescribed burns</b> <span class="note">(indicative)</span></div>' +
      Object.keys(burnsMeta.area_km2_by_year).sort()
        .map((y) => `<div><span class="swatch" style="background:${burnColour(y)}"></span>${y}</div>`).join('') +
      '<div class="note">DBCA burn options, not a record of past fires.</div>';
  }
  if ((parksLayer && map.hasLayer(parksLayer)) || (burnsLayer && map.hasLayer(burnsLayer))) {
    html += '<div class="note">Tap a park or burn for details.</div>';
  }
  document.getElementById('overlay-legend').innerHTML = html;
}

function wireToggle(id, get) {
  document.getElementById(id).addEventListener('change', (e) => {
    const layer = get();
    if (!layer) return;
    e.target.checked ? layer.addTo(map) : map.removeLayer(layer);
    overlayLegend();
  });
}
wireToggle('parks', () => parksLayer);
wireToggle('burns', () => burnsLayer);

fetch('data/parks.geojson').then((r) => r.json()).then((fc) => {
  parksMeta = fc.metadata;
  parksLayer = L.geoJSON(fc, {
    pane: 'parksPane',
    style: (f) => ({ color: parkColour(f.properties.category), weight: 0.6, fillColor: parkColour(f.properties.category), fillOpacity: 0.55 }),
    onEachFeature: (f, layer) => {
      const p = f.properties;
      const tenure = p.tenure && p.tenure !== p.category ? ` &middot; ${p.tenure}` : '';
      const area = p.name
        ? `Area ${km2(p.name_area_km2)} km²<span class="note"> (whole ${p.name} in the region)</span>`
        : `Area ${areaText(p.area_ha)}<span class="note"> (this parcel)</span>`;
      layer.bindTooltip(`<b>${p.name || 'Unnamed ' + p.category.toLowerCase()}</b><br>${p.category}${tenure}<br>` + area);
      layer.on('click', function () { this.openTooltip(); });
    },
  });
  if (document.getElementById('parks').checked) parksLayer.addTo(map);
});

fetch('data/burns.geojson').then((r) => r.json()).then((fc) => {
  burnsMeta = fc.metadata;
  burnsLayer = L.geoJSON(fc, {
    pane: 'burnsPane',
    style: (f) => ({ color: '#bf360c', weight: 1, dashArray: '3 2', fillColor: burnColour(f.properties.year), fillOpacity: 0.5 }),
    onEachFeature: (f, layer) => {
      const p = f.properties;
      layer.bindTooltip(`<b>Planned burn${p.burnid ? ' ' + p.burnid : ''}</b>${p.location ? ' &middot; ' + p.location : ''}<br>` +
        `Planned year ${p.year}${p.status ? ', status ' + p.status.toLowerCase() : ''}<br>Area ${areaText(p.area_ha)}` +
        `<br><span class="note">DBCA indicative burn program, ${p.region || ''} region</span>`);
      layer.on('click', function () { this.openTooltip(); });
    },
  });
  if (document.getElementById('burns').checked) burnsLayer.addTo(map);
});

// Milestone 4b: past fires, power stations and batteries, mines and quarries.
map.createPane('firePane').style.zIndex = 410;
map.createPane('infraPane').style.zIndex = 620;
let fireLayer, fireMeta, genLayer, genMeta, mineLayer, mineMeta;

// Years since the last fire, counted to the latest year in the data.
const FIRE_CLASSES = [[0, '#7f0000', 'this year or last'], [2, '#d7301f', '2 to 3 years'], [4, '#fc8d59', '4 to 5 years'],
  [6, '#fdcc8a', '6 to 8 years'], [9, '#fef0d9', '9 to 10 years']];
function fireColour(years) {
  let c = FIRE_CLASSES[0][1];
  for (const [limit, colour] of FIRE_CLASSES) if (years >= limit) c = colour;
  return c;
}
const GEN_STYLE = {
  Coal: { color: '#212121', shape: 'square' }, Gas: { color: '#1565c0', shape: 'square' },
  Diesel: { color: '#6d4c41', shape: 'square' }, Battery: { color: '#8e24aa', shape: 'diamond' },
  Solar: { color: '#f9a825', shape: 'circle' }, Wind: { color: '#00838f', shape: 'triangle' },
};
const MINE_STYLE = {
  Mine: { color: '#b71c1c', shape: 'triangle' }, 'Quarry or pit': { color: '#8d6e63', shape: 'circle' },
  'Processing plant': { color: '#37474f', shape: 'square' },
};
function symbol(style, size) {
  const c = style ? style.color : '#777';
  const s = (style && style.shape) || 'circle';
  let inner;
  if (s === 'square') inner = `<rect x="2" y="2" width="${size - 4}" height="${size - 4}" fill="${c}" stroke="#fff" stroke-width="1.5"/>`;
  else if (s === 'diamond') inner = `<polygon points="${size / 2},1 ${size - 1},${size / 2} ${size / 2},${size - 1} 1,${size / 2}" fill="${c}" stroke="#fff" stroke-width="1.5"/>`;
  else if (s === 'triangle') inner = `<polygon points="${size / 2},1 ${size - 1},${size - 2} 1,${size - 2}" fill="${c}" stroke="#fff" stroke-width="1.5"/>`;
  else inner = `<circle cx="${size / 2}" cy="${size / 2}" r="${size / 2 - 2}" fill="${c}" stroke="#fff" stroke-width="1.5"/>`;
  return L.divIcon({ className: 'infra-symbol', html: `<svg width="${size}" height="${size}">${inner}</svg>`, iconSize: [size, size], iconAnchor: [size / 2, size / 2] });
}
function legendSwatch(style) {
  const c = style.color;
  return `<span class="swatch sym sym-${style.shape}" style="background:${c}"></span>`;
}

const overlayLegendBase = overlayLegend;
overlayLegend = function () {
  overlayLegendBase();
  let html = '';
  if (fireLayer && map.hasLayer(fireLayer) && fireMeta) {
    html += `<div><b>Past fires</b> <span class="note">years since last fire, to ${fireMeta.reference_year}</span></div>` +
      FIRE_CLASSES.map(([, c, label]) => `<div><span class="swatch" style="background:${c}"></span>${label}</div>`).join('') +
      `<div class="note">Shows areas whose latest recorded fire was ${fireMeta.first_year_shown} or later. Earlier fires are not drawn.</div>`;
  }
  if (genLayer && map.hasLayer(genLayer) && genMeta) {
    html += '<div><b>Power stations and batteries</b></div>' + Object.keys(genMeta.count_by_type)
      .map((t) => `<div>${legendSwatch(GEN_STYLE[t] || { color: '#777', shape: 'circle' })}${t}</div>`).join('');
  }
  if (mineLayer && map.hasLayer(mineLayer) && mineMeta) {
    html += '<div><b>Mines, quarries and processing plants</b> <span class="note">(operating)</span></div>' +
      Object.keys(mineMeta.count_by_kind)
        .map((k) => `<div>${legendSwatch(MINE_STYLE[k] || { color: '#777', shape: 'circle' })}${k} (${mineMeta.count_by_kind[k]})</div>`).join('');
  }
  if (html) document.getElementById('overlay-legend').innerHTML += html;
};
wireToggle('firehist', () => fireLayer);
wireToggle('generators', () => genLayer);
wireToggle('mines', () => mineLayer);

fetch('data/fire_history.geojson').then((r) => r.json()).then((fc) => {
  fireMeta = fc.metadata;
  fireLayer = L.geoJSON(fc, {
    pane: 'firePane',
    style: (f) => ({ stroke: false, fillColor: fireColour(f.properties.years_since), fillOpacity: 0.6 }),
    onEachFeature: (f, layer) => {
      const p = f.properties;
      layer.bindTooltip(`<b>Last fire ${p.last_year}</b> (${p.years_since} year${p.years_since === 1 ? '' : 's'} before ${fireMeta.reference_year})<br>` +
        (p.previous_year ? `Previous recorded fire: ${p.previous_year}<br>` : 'No earlier recorded fire<br>') +
        `Area of this patch ${km2(p.area_km2)} km²`);
      layer.on('click', function () { this.openTooltip(); });
    },
  });
  if (document.getElementById('firehist').checked) fireLayer.addTo(map);
  overlayLegend();
});

fetch('data/generators.geojson').then((r) => r.json()).then((fc) => {
  genMeta = fc.metadata;
  genLayer = L.layerGroup(fc.features.map((f) => {
    const p = f.properties;
    const size = 10 + 10 * Math.sqrt((p.capacity_mw || 10) / 654);
    const m = L.marker([f.geometry.coordinates[1], f.geometry.coordinates[0]], { pane: 'infraPane', icon: symbol(GEN_STYLE[p.type], Math.round(size)) });
    m.bindTooltip(`<b>${p.name}</b><br>${p.type}${p.type === 'Battery' ? ' (battery)' : ' power station'}<br>` +
      (p.capacity_mw !== null ? `Capacity ${p.capacity_mw} MW${p.capacity_note ? ' <span class="note">(' + p.capacity_note + ')</span>' : ''}` : 'Capacity not given') +
      (p.storage_mwh ? `, storage ${fmt(p.storage_mwh)} MWh` : '') +
      `<br>Status: ${p.status.toLowerCase()}${p.operator ? '<br>Owner: ' + p.operator : ''}`);
    m.on('click', function () { this.openTooltip(); });
    return m;
  }));
  if (document.getElementById('generators').checked) genLayer.addTo(map);
  overlayLegend();
});

fetch('data/mines.geojson').then((r) => r.json()).then((fc) => {
  mineMeta = fc.metadata;
  mineLayer = L.layerGroup(fc.features.map((f) => {
    const p = f.properties;
    const m = L.marker([f.geometry.coordinates[1], f.geometry.coordinates[0]], { pane: 'infraPane', icon: symbol(MINE_STYLE[p.kind], p.kind === 'Quarry or pit' ? 9 : 13) });
    m.bindTooltip(`<b>${p.name}</b><br>${p.kind}${p.commodity ? ' &middot; ' + p.commodity : ''}<br>Status: ${p.status.toLowerCase()}` +
      (p.project ? `<br>Project: ${p.project}` : ''));
    m.on('click', function () { this.openTooltip(); });
    return m;
  }));
  if (document.getElementById('mines').checked) mineLayer.addTo(map);
  overlayLegend();
});

// Wonders and heritage places (milestone 5). Wonders are chosen only by the published rules in wonders.geojson metadata.
map.createPane('wonderPane').style.zIndex = 640;
const WONDER_STYLE = {
  W1: { color: '#4a148c', label: 'World Heritage' },
  W2: { color: '#1565c0', label: 'National Heritage' },
  W3: { color: '#2e7d32', label: 'National park, 200 km² or more' },
  W4: { color: '#ad1457', label: 'State Register place, 50 ha or more' },
};
let wondersLayer, heritageLayer, wonderOutlines, wondersData;
const wonderArea = (p) => (p.area_km2_in_region >= 10 ? `${fmt(p.area_km2_in_region)} km²` : `${fmt(p.area_km2_in_region * 100)} ha`) + ' in the region';
function loadWonders() {
  if (wondersData) return Promise.resolve(wondersData);
  return fetch('data/wonders.geojson').then((r) => r.json()).then((fc) => {
    wondersData = fc;
    wonderOutlines = L.geoJSON({ type: 'FeatureCollection', features: fc.features.filter((f) => f.properties.feature === 'outline') }, {
      pane: 'wonderPane', interactive: false,
      style: (f) => ({ color: WONDER_STYLE[f.properties.rule].color, weight: 2.5, fillOpacity: 0.08, dashArray: '4 3' }),
    });
    wondersLayer = L.layerGroup(fc.features.filter((f) => f.properties.feature !== 'outline').map((f) => {
      const p = f.properties;
      const m = L.marker([f.geometry.coordinates[1], f.geometry.coordinates[0]], {
        pane: 'wonderPane',
        icon: L.divIcon({ className: 'wonder-icon', html: `<span style="color:${WONDER_STYLE[p.rule].color}">&#9733;</span>`, iconSize: [22, 22], iconAnchor: [11, 11] }),
      });
      m.bindTooltip(`<b>${p.name}</b><br>Wonder: ${WONDER_STYLE[p.rule].label}<br>${wonderArea(p)}` +
        `<br><span class="note">Rule ${p.rule}: ${p.rule_text}</span><br><span class="note">Source: ${p.source} (${p.licence})</span>` +
        (p.more_info ? `<br><a href="${p.more_info}" target="_blank" rel="noopener">Heritage Council record</a>` : ''));
      m.on('click', function () { this.openTooltip(); });
      return m;
    }));
    heritageLayer = L.layerGroup(fc.heritage.map((f) => {
      const p = f.properties;
      const m = L.circleMarker([f.geometry.coordinates[1], f.geometry.coordinates[0]], {
        pane: 'wonderPane', radius: 4, color: '#880e4f', weight: 1, fillColor: '#f48fb1', fillOpacity: 0.9,
      });
      m.bindTooltip(`<b>${p.name}</b><br>State Register of Heritage Places, no. ${p.place_no}` +
        (p.location ? `<br>${p.location}` : '') + (p.lga ? ` (${p.lga})` : '') +
        `<br><span class="note">Heritage Council WA, DPLH-006 (CC BY 3.0 AU)</span>`);
      m.on('click', function () { this.openTooltip(); });
      return m;
    }));
    return fc;
  });
}
function setOverlay(id, on) {
  const el = document.getElementById(id);
  if (el && el.checked !== on) { el.checked = on; el.dispatchEvent(new Event('change')); }
}
document.getElementById('wonders').addEventListener('change', (e) => {
  if (e.target.checked) loadWonders().then(() => { wondersLayer.addTo(map); wonderOutlines.addTo(map); overlayLegend(); });
  else if (wondersLayer) { map.removeLayer(wondersLayer); map.removeLayer(wonderOutlines); overlayLegend(); }
});
document.getElementById('heritage').addEventListener('change', (e) => {
  if (e.target.checked) loadWonders().then(() => { heritageLayer.addTo(map); overlayLegend(); });
  else if (heritageLayer) { map.removeLayer(heritageLayer); overlayLegend(); }
});
const overlayLegendWonders = overlayLegend;
overlayLegend = function () {
  overlayLegendWonders();
  let html = '';
  const on = (id) => document.getElementById(id).checked;
  if (on('wonders') && wondersData) {
    html += '<div><b>Wonders</b></div>' + Object.entries(WONDER_STYLE)
      .map(([k, s]) => `<div><span class="wonder-star" style="color:${s.color}">&#9733;</span> ${k}: ${s.label}</div>`).join('') +
      '<div class="note">Chosen only by published rules. Tap a star for the rule and source.</div>';
  }
  if (on('heritage') && wondersData) {
    html += `<div><span class="swatch" style="background:#f48fb1;border-radius:50%"></span>State Register heritage place (${wondersData.heritage.length})</div>`;
  }
  if (html) document.getElementById('overlay-legend').innerHTML += html;
};

// Lenses and advisors (milestone 5). Each lens sets a colour mode and overlays; the advisor explains what the data shows.
const LENSES = {
  terrain: { mode: 'terrain', on: [], off: [] },
  economy: { mode: 'gold', on: ['cities'], off: [] },
  fire: { mode: 'edge', on: ['firehist'], off: [] },
  tourism: { mode: 'terrain', on: ['parks', 'wonders', 'heritage'], off: [] },
};
let currentLens = 'terrain';
const topHexes = (key, n) => gridLayer ? gridLayer.getLayers().map((l) => l.feature.properties)
  .filter((p) => p[key] > 0).sort((a, b) => b[key] - a[key]).slice(0, n) : [];
const hexName = (p) => (p.place ? p.place : `hex ${p.id}`);
function advisorText() {
  if (!gridLayer) return '';
  const hexes = gridLayer.getLayers().map((l) => l.feature.properties);
  if (currentLens === 'terrain') {
    const land = hexes.filter((p) => p.terrain !== 'sea');
    const counts = {};
    land.forEach((p) => { counts[p.terrain] = (counts[p.terrain] || 0) + 1; });
    const hi = land.reduce((a, p) => (p.elev_m > a.elev_m ? p : a), land[0]);
    return `<b>Terrain advisor.</b> Of ${fmt(land.length)} hexes with land, ` +
      Object.entries(counts).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${fmt(v)} are ${k}`).join(', ') +
      `. The highest mean elevation is ${fmt(hi.elev_m)} m at ${hexName(hi)}. Terrain classes are a simple rule on elevation.`;
  }
  if (currentLens === 'economy') {
    const gold = hexes.reduce((s, p) => s + (p.gold_musd || 0), 0);
    const top = topHexes('gold_musd', 3);
    return `<b>Economy advisor.</b> Estimated output on the grid is ${goldText(gold)} a year (2020-21 prices). ` +
      `The hexes with the most estimated output: ${top.map((p) => `${hexName(p)} (${goldText(p.gold_musd)})`).join(', ')}. ` +
      'Gold is an estimate: jobs by industry times national output per worker, not a measured local figure.';
  }
  if (currentLens === 'fire') {
    const land = hexes.filter((p) => p.terrain !== 'sea' && p.edge_share !== null && p.edge_share !== undefined);
    const high = land.filter((p) => p.edge_share >= 0.5).length;
    const fm = typeof fireMeta !== 'undefined' && fireMeta ? fireMeta : null;
    return `<b>Fire advisor.</b> ${fmt(high)} of ${fmt(land.length)} land hexes have at least half their area within 2 km of a park, reserve or state forest edge. ` +
      (fm && fm['area_km2_burnt_since_2021-07-01'] !== undefined ? `About ${fmt(fm['area_km2_burnt_since_2021-07-01'])} km² burnt between 1 July 2021 and the latest record. ` : '') +
      'The edge measure is an indicator only, not a BAL rating. Check official warnings before relying on it.';
  }
  if (currentLens === 'tourism') {
    if (!wondersData) return '<b>Tourism and culture advisor.</b> Loading wonders and heritage places...';
    const m = wondersData.metadata;
    const by = Object.entries(m.by_rule).map(([k, v]) => `${v} by rule ${k}`).join(', ');
    return `<b>Tourism and culture advisor.</b> ${m.wonders} wonders (${by}) and ${fmt(m.heritage_places)} places on the State Register of Heritage Places. ` +
      (m.by_rule.W1 || m.by_rule.W2 ? '' : 'No World Heritage or National Heritage place lies in this region, so rules W1 and W2 give no wonders here. ') +
      'Visitor numbers are not included: no public, no-login visitor dataset by place was used.';
  }
  return '';
}
function updateAdvisor() { document.getElementById('advisor').innerHTML = advisorText(); }
document.querySelectorAll('#lenses button').forEach((btn) => btn.addEventListener('click', () => {
  currentLens = btn.dataset.lens;
  const lens = LENSES[currentLens];
  const radio = document.querySelector(`input[name=layer][value=${lens.mode}]`);
  if (radio && !radio.checked) { radio.checked = true; radio.dispatchEvent(new Event('change')); }
  ['parks', 'burns', 'firehist', 'generators', 'mines', 'wonders', 'heritage'].forEach((id) => setOverlay(id, lens.on.includes(id)));
  lens.on.forEach((id) => setOverlay(id, true));
  document.querySelectorAll('#lenses button').forEach((b) => b.classList.toggle('active', b === btn));
  if (currentLens === 'tourism') loadWonders().then(updateAdvisor);
  updateAdvisor();
}));
document.querySelectorAll('input[name=layer]').forEach((el) => el.addEventListener('change', () => {
  const match = Object.entries(LENSES).find(([, l]) => l.mode === el.value && l.mode !== 'terrain');
  if (match) currentLens = match[0];
  else if (el.value === 'terrain' && currentLens !== 'tourism') currentLens = 'terrain';
  else if (el.value !== 'terrain') currentLens = '';
  updateAdvisor();
}));
setTimeout(updateAdvisor, 4000);
