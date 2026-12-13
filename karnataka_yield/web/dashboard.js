'use strict';

const copy = {
  en: {
    brand: 'Karnataka Crop Yield', title: 'District yield explorer',
    subtitle: 'Explore district crop yields by season and prediction stage.',
    inputs: 'Choose a crop', stage: 'Prediction stage', district: 'District', season: 'Season',
    crop: 'Crop', year: 'Crop year', area: 'Farm area in hectares (optional)',
    areaHelp: 'Used to estimate total production from the district yield.',
    scenario: 'Rainfall scenario', rainfall: 'Change in rainfall (%)',
    rainfallHelp: 'Enter −20 for 20% less rain. The result depends on the selected model and its inputs.',
    submit: 'View yield estimate', loadingCatalog: 'Loading crop and district coverage…',
    unavailableCatalog: 'Coverage could not be loaded. Reload the page to retry.',
    noCoverage: 'No supported district and crop combinations are available.',
    requesting: 'Retrieving the district estimate…',
    requestError: 'The estimate could not be retrieved. Check the selections and try again.',
    results: 'Yield estimate', empty: 'Choose a district and season to see the estimate and available records.',
    expected: 'Expected district yield', benchmark: 'Historical district reference',
    planning: 'Planning scenario', currentPlanning: 'Current year scenario',
    planningYield: 'District yield under planning assumptions',
    planningHint: 'Current and future scenarios use historical inputs to fill data gaps.',
    planningNote: 'Use this estimate for planning under the assumptions below. Weather and yield can differ from these assumptions.',
    noEstimate: 'Estimate unavailable', unavailable: 'Unavailable', nominal: 'nominal',
    interval: 'Prediction interval', total: 'Estimated farm production',
    historical: 'Historical district median', recorded: 'Recorded yield',
    cutoff: 'Information cutoff', quality: 'Data quality', reliability: 'Reliability',
    scenarioValue: 'Yield under rainfall scenario', scenarioUnavailable: 'Rainfall scenario unavailable',
    warnings: 'Data and reliability notes', explanation: 'Factors behind the estimate',
    scope: 'The estimate describes a district average. Individual farm yields can vary. Rainfall scenarios are conditional model outputs.',
    kg: 'kg', kgHa: 'kg/ha',
  },
  kn: {
    brand: 'ಕರ್ನಾಟಕ ಬೆಳೆ ಇಳುವರಿ', title: 'ಜಿಲ್ಲಾವಾರು ಇಳುವರಿ ಅಂದಾಜು',
    subtitle: 'ಬೆಳೆಯ ಋತು ಮತ್ತು ಅಂದಾಜಿನ ಹಂತವನ್ನು ಆಯ್ದು ಜಿಲ್ಲಾವಾರು ಇಳುವರಿಯನ್ನು ನೋಡಿ.',
    inputs: 'ಬೆಳೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ', stage: 'ಅಂದಾಜಿನ ಹಂತ', district: 'ಜಿಲ್ಲೆ', season: 'ಋತು',
    crop: 'ಬೆಳೆ', year: 'ಬೆಳೆ ವರ್ಷ', area: 'ಜಮೀನಿನ ವಿಸ್ತೀರ್ಣ (ಹೆಕ್ಟೇರ್, ಐಚ್ಛಿಕ)',
    areaHelp: 'ಜಿಲ್ಲೆಯ ಇಳುವರಿಯ ಆಧಾರದಲ್ಲಿ ಒಟ್ಟು ಉತ್ಪಾದನೆಯನ್ನು ಅಂದಾಜಿಸಲು ಬಳಸಲಾಗುತ್ತದೆ.',
    scenario: 'ಮಳೆಯ ಪ್ರಮಾಣ ಬದಲಾದರೆ', rainfall: 'ಮಳೆಯಲ್ಲಿನ ಬದಲಾವಣೆ (%)',
    rainfallHelp: 'ಮಳೆ 20% ಕಡಿಮೆಯಾದರೆ ಹೇಗಿರುತ್ತದೆ ಎಂದು ನೋಡಲು −20 ನಮೂದಿಸಿ. ಫಲಿತಾಂಶವು ಆಯ್ದ ಮಾದರಿ ಮತ್ತು ಅದರ ಒಳಾಂಶಗಳನ್ನು ಅವಲಂಬಿಸಿದೆ.',
    submit: 'ಇಳುವರಿ ಅಂದಾಜನ್ನು ನೋಡಿ', loadingCatalog: 'ಬೆಳೆ ಮತ್ತು ಜಿಲ್ಲೆಯ ದತ್ತಾಂಶವನ್ನು ಲೋಡ್ ಮಾಡಲಾಗುತ್ತಿದೆ…',
    unavailableCatalog: 'ದತ್ತಾಂಶವನ್ನು ಪಡೆಯಲಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಲು ಪುಟವನ್ನು ಮರುತೆರೆಯಿರಿ.',
    noCoverage: 'ಅಂದಾಜು ನೀಡಲು ಬೇಕಾದ ಜಿಲ್ಲೆ ಮತ್ತು ಬೆಳೆ ದತ್ತಾಂಶ ಲಭ್ಯವಿಲ್ಲ.',
    requesting: 'ಜಿಲ್ಲೆಯ ಇಳುವರಿ ಅಂದಾಜನ್ನು ಪಡೆಯಲಾಗುತ್ತಿದೆ…',
    requestError: 'ಅಂದಾಜನ್ನು ಪಡೆಯಲಾಗಲಿಲ್ಲ. ನಿಮ್ಮ ಆಯ್ಕೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
    results: 'ಇಳುವರಿ ಅಂದಾಜು', empty: 'ಅಂದಾಜು ಮತ್ತು ಲಭ್ಯವಿರುವ ದಾಖಲೆಗಳನ್ನು ನೋಡಲು ಜಿಲ್ಲೆ ಮತ್ತು ಋತುವನ್ನು ಆಯ್ಕೆಮಾಡಿ.',
    expected: 'ಜಿಲ್ಲೆಯ ನಿರೀಕ್ಷಿತ ಇಳುವರಿ', benchmark: 'ಜಿಲ್ಲೆಯ ಹಿಂದಿನ ಇಳುವರಿಯ ಆಧಾರ',
    planning: 'ಯೋಜನಾ ಸನ್ನಿವೇಶ', currentPlanning: 'ಪ್ರಸಕ್ತ ವರ್ಷದ ಸನ್ನಿವೇಶ',
    planningYield: 'ಯೋಜನಾ ಊಹೆಗಳ ಆಧಾರದ ಮೇಲೆ ಜಿಲ್ಲೆಯ ಇಳುವರಿ',
    planningHint: 'ಪ್ರಸಕ್ತ ಮತ್ತು ಮುಂದಿನ ವರ್ಷಗಳಿಗೆ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲದ ಕಡೆ ಹಿಂದಿನ ದಾಖಲೆಗಳನ್ನು ಬಳಸಲಾಗುತ್ತದೆ.',
    planningNote: 'ಕೆಳಗಿನ ಊಹೆಗಳ ಆಧಾರದ ಮೇಲೆ ಯೋಜನೆ ರೂಪಿಸಲು ಈ ಅಂದಾಜನ್ನು ಬಳಸಿ. ನಿಜವಾದ ಹವಾಮಾನ ಮತ್ತು ಇಳುವರಿ ಬದಲಾಗಬಹುದು.',
    noEstimate: 'ಅಂದಾಜು ಲಭ್ಯವಿಲ್ಲ', unavailable: 'ಲಭ್ಯವಿಲ್ಲ', nominal: 'ಗುರಿ ವ್ಯಾಪ್ತಿ',
    interval: 'ಅಂದಾಜಿನ ವ್ಯಾಪ್ತಿ', total: 'ಜಮೀನಿನ ಅಂದಾಜು ಒಟ್ಟು ಉತ್ಪಾದನೆ',
    historical: 'ಜಿಲ್ಲೆಯ ಹಿಂದಿನ ಇಳುವರಿಯ ಮಧ್ಯಕ', recorded: 'ದಾಖಲಾದ ಇಳುವರಿ',
    cutoff: 'ಬಳಸಿದ ಮಾಹಿತಿಯ ಕೊನೆಯ ದಿನ', quality: 'ದತ್ತಾಂಶದ ಗುಣಮಟ್ಟ', reliability: 'ವಿಶ್ವಾಸಾರ್ಹತೆ',
    scenarioValue: 'ಮಳೆ ಬದಲಾದರೆ ಅಂದಾಜು ಇಳುವರಿ', scenarioUnavailable: 'ಮಳೆಯ ಬದಲಾವಣೆಗೆ ಅಂದಾಜು ಲಭ್ಯವಿಲ್ಲ',
    warnings: 'ದತ್ತಾಂಶ ಮತ್ತು ವಿಶ್ವಾಸಾರ್ಹತೆಯ ಮಾಹಿತಿ', explanation: 'ಅಂದಾಜಿನ ಮೇಲೆ ಪ್ರಭಾವ ಬೀರುವ ಅಂಶಗಳು',
    scope: 'ಇದು ಜಿಲ್ಲೆಯ ಸರಾಸರಿ ಇಳುವರಿಯ ಅಂದಾಜು. ಪ್ರತಿ ಜಮೀನಿನ ಇಳುವರಿ ಬದಲಾಗಬಹುದು. ಮಳೆಯ ಬದಲಾವಣೆಯ ಅಂದಾಜುಗಳು ಮಾದರಿಯ ಒಳಾಂಶಗಳನ್ನು ಅವಲಂಬಿಸಿವೆ.',
    kg: 'ಕೆಜಿ', kgHa: 'ಕೆಜಿ/ಹೆಕ್ಟೇರ್',
  },
};

const stages = {
  presowing: ['Pre-sowing', 'ಬಿತ್ತನೆಗೂ ಮುನ್ನ'],
  early: ['Early season', 'ಆರಂಭಿಕ ಹಂತ'],
  earlyseason: ['Early season', 'ಆರಂಭಿಕ ಹಂತ'],
  mid: ['Mid-season', 'ಮಧ್ಯ ಹಂತ'],
  midseason: ['Mid-season', 'ಮಧ್ಯ ಹಂತ'],
  preharvest: ['Pre-harvest', 'ಕೊಯ್ಲಿಗೂ ಮುನ್ನ'],
  endofmonsoon: ['End of monsoon', 'ಮುಂಗಾರು ಅಂತ್ಯ'],
};

const seasons = {
  kharif: 'ಮುಂಗಾರು', rabi: 'ಹಿಂಗಾರು', summer: 'ಬೇಸಿಗೆ', zaid: 'ಬೇಸಿಗೆ', wholeyear: 'ಇಡೀ ವರ್ಷ',
};

const statusLabels = {
  'District archive': 'ಜಿಲ್ಲೆಯ ದಾಖಲೆ', 'Some inputs imputed': 'ಕೆಲವು ಒಳಾಂಶಗಳನ್ನು ಅಂದಾಜಿಸಲಾಗಿದೆ',
  'Archived scenario': 'ಹಿಂದಿನ ದಾಖಲೆಗಳನ್ನು ಆಧರಿಸಿದ ಸನ್ನಿವೇಶ',
  'Historical reference': 'ಹಿಂದಿನ ದಾಖಲೆಗಳ ಆಧಾರ', limited: 'ಸೀಮಿತ', evaluated: 'ಮೌಲ್ಯಮಾಪನ ಮಾಡಲಾಗಿದೆ',
};

const crops = {
  rice: 'ಭತ್ತ', paddy: 'ಭತ್ತ', maize: 'ಮೆಕ್ಕೆಜೋಳ', wheat: 'ಗೋಧಿ', jowar: 'ಜೋಳ',
  sorghum: 'ಜೋಳ', ragi: 'ರಾಗಿ', fingermillet: 'ರಾಗಿ', bajra: 'ಸಜ್ಜೆ', pearlmillet: 'ಸಜ್ಜೆ',
  smallmillets: 'ಸಿರಿಧಾನ್ಯಗಳು', arhartur: 'ತೊಗರಿ', tur: 'ತೊಗರಿ', pigeonpea: 'ತೊಗರಿ',
  gram: 'ಕಡಲೆ', bengalgram: 'ಕಡಲೆ', chickpea: 'ಕಡಲೆ', moonggreengram: 'ಹೆಸರುಕಾಳು',
  greengram: 'ಹೆಸರುಕಾಳು', urad: 'ಉದ್ದು', blackgram: 'ಉದ್ದು', horsegram: 'ಹುರುಳಿ',
  cowpealobia: 'ಅಲಸಂದೆ', cowpea: 'ಅಲಸಂದೆ', groundnut: 'ನೆಲಗಡಲೆ', sunflower: 'ಸೂರ್ಯಕಾಂತಿ',
  soyabean: 'ಸೋಯಾಬೀನ್', soybean: 'ಸೋಯಾಬೀನ್', sesamum: 'ಎಳ್ಳು', sesame: 'ಎಳ್ಳು',
  safflower: 'ಕುಸುಬೆ', castorseed: 'ಹರಳು', cottonlint: 'ಹತ್ತಿ', cotton: 'ಹತ್ತಿ',
  sugarcane: 'ಕಬ್ಬು', tobacco: 'ತಂಬಾಕು', potato: 'ಆಲೂಗಡ್ಡೆ', onion: 'ಈರುಳ್ಳಿ',
  tomato: 'ಟೊಮೇಟೊ', banana: 'ಬಾಳೆ', mango: 'ಮಾವು', arecanut: 'ಅಡಿಕೆ', coconut: 'ತೆಂಗು',
};

const districts = {
  bagalkot: 'ಬಾಗಲಕೋಟೆ', bagalkote: 'ಬಾಗಲಕೋಟೆ', bangalorerural: 'ಬೆಂಗಳೂರು ಗ್ರಾಮಾಂತರ',
  bengalururural: 'ಬೆಂಗಳೂರು ಗ್ರಾಮಾಂತರ', bengaluruurban: 'ಬೆಂಗಳೂರು ನಗರ', bangaloreurban: 'ಬೆಂಗಳೂರು ನಗರ',
  belgaum: 'ಬೆಳಗಾವಿ', belagavi: 'ಬೆಳಗಾವಿ', bellary: 'ಬಳ್ಳಾರಿ', ballari: 'ಬಳ್ಳಾರಿ',
  bidar: 'ಬೀದರ್', bijapur: 'ವಿಜಯಪುರ', vijayapura: 'ವಿಜಯಪುರ', chamarajanagar: 'ಚಾಮರಾಜನಗರ',
  chamarajanagara: 'ಚಾಮರಾಜನಗರ', chikballapur: 'ಚಿಕ್ಕಬಳ್ಳಾಪುರ', chikkaballapur: 'ಚಿಕ್ಕಬಳ್ಳಾಪುರ',
  chikmagalur: 'ಚಿಕ್ಕಮಗಳೂರು', chikkamagaluru: 'ಚಿಕ್ಕಮಗಳೂರು', chitradurga: 'ಚಿತ್ರದುರ್ಗ',
  dakshinkannad: 'ದಕ್ಷಿಣ ಕನ್ನಡ', dakshinakannada: 'ದಕ್ಷಿಣ ಕನ್ನಡ', davangere: 'ದಾವಣಗೆರೆ',
  davanagere: 'ದಾವಣಗೆರೆ', dharwad: 'ಧಾರವಾಡ', gadag: 'ಗದಗ', gulbarga: 'ಕಲಬುರಗಿ',
  kalaburagi: 'ಕಲಬುರಗಿ', hassan: 'ಹಾಸನ', haveri: 'ಹಾವೇರಿ', kodagu: 'ಕೊಡಗು',
  kolar: 'ಕೋಲಾರ', koppal: 'ಕೊಪ್ಪಳ', mandya: 'ಮಂಡ್ಯ', mysore: 'ಮೈಸೂರು', mysuru: 'ಮೈಸೂರು',
  raichur: 'ರಾಯಚೂರು', ramanagara: 'ರಾಮನಗರ', shimoga: 'ಶಿವಮೊಗ್ಗ', shivamogga: 'ಶಿವಮೊಗ್ಗ',
  tumkur: 'ತುಮಕೂರು', tumakuru: 'ತುಮಕೂರು', udupi: 'ಉಡುಪಿ', uttarkannad: 'ಉತ್ತರ ಕನ್ನಡ',
  uttarakannada: 'ಉತ್ತರ ಕನ್ನಡ', vijayanagar: 'ವಿಜಯನಗರ', vijayanagara: 'ವಿಜಯನಗರ', yadgir: 'ಯಾದಗಿರಿ',
};

const byId = id => document.getElementById(id);
const canonical = value => String(value).toLowerCase().replace(/[^a-z0-9]/g, '');
let language = 'en';
let catalog = [];
let scenarioYears = new Set();
let currentCropYear = null;
let result = null;
let statusKey = 'loadingCatalog';
let request = 0;
let busy = false;
const t = key => copy[language][key];

function label(kind, value) {
  const key = canonical(value);
  if (kind === 'stage') return stages[key]?.[language === 'kn' ? 1 : 0] ?? value;
  if (language === 'en') return value;
  return {district: districts, crop: crops, season: seasons}[kind]?.[key] ?? value;
}

function cropYear(start) {
  return String(start) + '–' + String(Number(start) + 1).slice(-2);
}

function yearLabel(start) {
  const year = Number(start);
  if (!scenarioYears.has(year)) return cropYear(year);
  const kind = year === currentCropYear ? 'currentPlanning' : 'planning';
  return cropYear(year) + ' · ' + t(kind);
}

function unique(values) {
  return [...new Set(values)].sort((a, b) => String(a).localeCompare(String(b)));
}

function setOptions(id, values, format = value => label(id, value)) {
  const select = byId(id);
  const previous = select.value;
  select.replaceChildren(...values.map(value => new Option(format(value), String(value))));
  if (values.some(value => String(value) === previous)) select.value = previous;
  select.disabled = !values.length;
}

function setStatus(key) {
  statusKey = key;
  byId('form-status').textContent = key ? t(key) : '';
}

function refreshOptions() {
  setOptions('stage', catalog.map(item => item.stage));
  const stage = catalog.find(item => item.stage === byId('stage').value);
  const groups = stage?.groups ?? [];
  setOptions('district', unique(groups.map(group => group.district)));
  const districtGroups = groups.filter(group => group.district === byId('district').value);
  setOptions('season', unique(districtGroups.map(group => group.season)));
  const seasonGroups = districtGroups.filter(group => group.season === byId('season').value);
  setOptions('crop', unique(seasonGroups.map(group => group.crop)));
  const cropGroups = seasonGroups.filter(group => group.crop === byId('crop').value);
  const years = unique(cropGroups.flatMap(group => group.years)).sort((a, b) => b - a);
  const previousYear = byId('year').value;
  setOptions('year', years, yearLabel);
  if (!years.includes(Number(previousYear)) && years.includes(currentCropYear)) {
    byId('year').value = String(currentCropYear);
  }
  const planningHint = byId('year-planning-hint');
  planningHint.hidden = !scenarioYears.has(Number(byId('year').value));
  planningHint.textContent = t('planningHint');
  byId('estimate').disabled = busy || !years.length;
}

function hasNumber(value) {
  return typeof value === 'number' && Number.isFinite(value);
}

function amount(value, unit = 'kgHa') {
  if (!hasNumber(value)) return t('unavailable');
  const format = new Intl.NumberFormat(language === 'kn' ? 'kn-IN' : 'en-IN', {maximumFractionDigits: 0});
  return format.format(value) + ' ' + t(unit);
}

function appendDetail(container, key, value) {
  const row = document.createElement('div');
  const term = document.createElement('dt');
  const description = document.createElement('dd');
  term.textContent = t(key);
  description.textContent = value;
  row.append(term, description);
  container.append(row);
}

function setList(list, region, values) {
  const entries = Array.isArray(values) ? values.filter(value => typeof value === 'string' && value) : [];
  const items = entries.map(value => {
    const item = document.createElement('li');
    item.textContent = value;
    return item;
  });
  byId(list).replaceChildren(...items);
  byId(region).hidden = !items.length;
}

function renderResult() {
  byId('result-data').hidden = !result;
  byId('result-empty').hidden = Boolean(result);
  if (!result) return;

  const {inputs, data} = result;
  const planning = data.prediction_context === 'planning_scenario';
  byId('result-caption').textContent = [
    label('district', inputs.district), label('crop', inputs.crop),
    label('season', inputs.season), planning ? yearLabel(inputs.year) : cropYear(inputs.year),
    label('stage', inputs.stage),
  ].join(' · ');
  const historical = data.prediction_method === 'district_historical_median';
  byId('result-heading-label').textContent = t(historical ? 'benchmark' : planning ? 'planningYield' : 'expected');
  const planningNote = byId('result-planning-note');
  planningNote.hidden = !planning;
  planningNote.textContent = t('planningNote');
  byId('expected-yield').textContent = hasNumber(data.expected_kg_ha) ? amount(data.expected_kg_ha) : t('noEstimate');

  const interval = byId('result-interval');
  interval.hidden = !hasNumber(data.lower_kg_ha) || !hasNumber(data.upper_kg_ha);
  if (!interval.hidden) {
    const level = hasNumber(data.nominal_interval_level)
      ? ' (' + Math.round(100 * data.nominal_interval_level) + '% ' + t('nominal') + ')' : '';
    interval.textContent = t('interval') + level + ' · ' + amount(data.lower_kg_ha) + ' – ' + amount(data.upper_kg_ha);
  }

  const details = byId('result-details');
  details.replaceChildren();
  appendDetail(details, 'recorded', amount(data.recorded_yield_kg_ha));
  appendDetail(details, 'historical', amount(data.historical_median_kg_ha));
  if (inputs.area_ha !== undefined) appendDetail(details, 'total', amount(data.expected_total_kg, 'kg'));
  if (inputs.rainfall_change_pct !== undefined) {
    appendDetail(details, 'scenarioValue', hasNumber(data.scenario_expected_kg_ha)
      ? amount(data.scenario_expected_kg_ha) : t('scenarioUnavailable'));
  }
  if (data.information_cutoff) appendDetail(details, 'cutoff', data.information_cutoff);
  const statusLabel = value => language === 'kn' ? statusLabels[value] ?? value : value;
  if (data.data_quality) appendDetail(details, 'quality', statusLabel(data.data_quality));
  if (data.reliability) appendDetail(details, 'reliability', statusLabel(data.reliability));
  setList('warning-list', 'result-warnings', data.warnings);
  setList('explanation-list', 'result-explanation', data.explanation);
}

function translate() {
  document.documentElement.lang = language;
  document.title = t('brand');
  document.querySelectorAll('[data-i18n]').forEach(element => {
    element.textContent = t(element.dataset.i18n);
  });
  document.querySelectorAll('[data-lang]').forEach(button => {
    button.setAttribute('aria-pressed', String(button.dataset.lang === language));
  });
  setStatus(statusKey);
  refreshOptions();
  renderResult();
}

async function loadCatalog() {
  try {
    const response = await fetch('/catalog');
    if (!response.ok) throw new Error('Catalog request failed');
    const data = await response.json();
    catalog = data.stages.filter(item => item.groups.length);
    scenarioYears = new Set(data.scenario_years ?? []);
    currentCropYear = data.current_crop_year ?? null;
    refreshOptions();
    setStatus(catalog.length ? '' : 'noCoverage');
  } catch {
    setStatus('unavailableCatalog');
  }
}

async function getEstimate(event) {
  event.preventDefault();
  const token = ++request;
  const inputs = Object.fromEntries(['stage', 'district', 'season', 'crop', 'year'].map(id => [id, byId(id).value]));
  inputs.year = Number(inputs.year);
  if (byId('area').value) inputs.area_ha = byId('area').valueAsNumber;
  if (byId('rainfall').value) inputs.rainfall_change_pct = byId('rainfall').valueAsNumber;
  busy = true;
  byId('estimate').disabled = true;
  setStatus('requesting');

  try {
    const response = await fetch('/predict', {
      method: 'POST',
      headers: {'Content-Type': 'application/json', 'Accept-Language': language},
      body: JSON.stringify(inputs),
    });
    if (!response.ok) throw new Error('Prediction request failed');
    const data = await response.json();
    if (token !== request) return;
    result = {inputs, data};
    renderResult();
    setStatus('');
  } catch {
    if (token === request) setStatus('requestError');
  } finally {
    if (token === request) {
      busy = false;
      refreshOptions();
    }
  }
}

function onSelection() {
  request += 1;
  busy = false;
  result = null;
  refreshOptions();
  renderResult();
  setStatus('');
}

document.querySelectorAll('[data-lang]').forEach(button => {
  button.addEventListener('click', () => {
    language = button.dataset.lang;
    translate();
  });
});
['stage', 'district', 'season', 'crop', 'year', 'area', 'rainfall'].forEach(id => {
  byId(id).addEventListener('change', onSelection);
});
byId('yield-form').addEventListener('submit', getEstimate);
loadCatalog();
