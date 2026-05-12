const $ = (id) => document.getElementById(id);

const elements = {
  pill: $('system-pill'),
  fps: $('fps'),
  camera: $('camera'),
  calibration: $('calibration'),
  marker: $('marker'),
  confidence: $('confidence'),
  mouse: $('mouse'),
  interaction: $('interaction'),
  screenPoint: $('screen-point'),
  markerMode: $('marker-mode'),
  brightness: $('brightness'),
  brightnessOut: $('brightness-out'),
  clickBrightness: $('click-brightness'),
  clickBrightnessOut: $('click-brightness-out'),
  confidenceRange: $('confidence-range'),
  confidenceOut: $('confidence-out'),
  smooth: $('smooth'),
  smoothOut: $('smooth-out'),
  dwell: $('dwell'),
};

let applyingState = false;

async function post(path, body = null) {
  const options = { method: 'POST', headers: { 'Content-Type': 'application/json' } };
  if (body) options.body = JSON.stringify(body);
  const response = await fetch(path, options);
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

async function patchSettings(values) {
  return post('/api/settings', { values });
}

function pillClass(state) {
  elements.pill.classList.remove('ok', 'warn', 'danger');
  if (state?.mouse?.enabled) elements.pill.classList.add('ok');
  else if (state?.calibration?.calibrated) elements.pill.classList.add('warn');
  else elements.pill.classList.add('danger');
}

function applySettingsToControls(settings) {
  applyingState = true;
  elements.markerMode.value = settings.marker_mode ?? 'led';
  elements.brightness.value = settings.brightness_threshold ?? 230;
  elements.brightnessOut.value = settings.brightness_threshold ?? '--';
  elements.clickBrightness.value = settings.click_brightness_threshold ?? 248;
  elements.clickBrightnessOut.value = settings.click_brightness_threshold ?? '--';
  elements.confidenceRange.value = settings.confidence_threshold ?? 0.75;
  elements.confidenceOut.value = Number(settings.confidence_threshold ?? 0.75).toFixed(2);
  elements.smooth.value = settings.smoothing_alpha ?? 0.35;
  elements.smoothOut.value = Number(settings.smoothing_alpha ?? 0.35).toFixed(2);
  elements.dwell.checked = Boolean(settings.enable_dwell_click);
  applyingState = false;
}

function renderState(state) {
  const settings = state.settings || {};
  const cam = state.camera || {};
  const cal = state.calibration || {};
  const det = state.detection || {};
  const mouse = state.mouse || {};
  const interaction = state.interaction || {};

  elements.fps.textContent = `FPS: ${cam.fps_measured ?? '--'}`;
  elements.camera.textContent = cam.opened ? `${cam.width}x${cam.height}` : 'No disponible';
  elements.calibration.textContent = cal.calibrated ? `OK (${(cal.points || []).length} puntos)` : (cal.message || 'Sin calibrar');
  elements.marker.textContent = det.found ? `${det.mode} detectado` : 'No detectado';
  elements.confidence.textContent = det.confidence !== undefined ? Number(det.confidence).toFixed(2) : '--';
  elements.mouse.textContent = mouse.enabled ? 'ACTIVO' : 'Inactivo';
  elements.interaction.textContent = `${interaction.state || '--'} ${interaction.message ? '· ' + interaction.message : ''}`;
  elements.screenPoint.textContent = state.screen_point ? `(${state.screen_point[0]}, ${state.screen_point[1]})` : '--';

  elements.pill.textContent = mouse.enabled ? 'Mouse activo' : (cal.calibrated ? 'Calibrado · mouse inactivo' : 'Sin calibrar');
  pillClass(state);
  applySettingsToControls(settings);
}

async function refresh() {
  try {
    const response = await fetch('/api/state');
    const state = await response.json();
    renderState(state);
  } catch (error) {
    elements.pill.textContent = 'Servidor no disponible';
    elements.pill.classList.add('danger');
  }
}

$('btn-calibrate').addEventListener('click', () => post('/api/calibration/start'));
$('btn-reset').addEventListener('click', () => post('/api/calibration/reset'));
$('btn-enable').addEventListener('click', () => post('/api/control/enable'));
$('btn-disable').addEventListener('click', () => post('/api/control/disable'));
$('btn-stop').addEventListener('click', () => post('/api/stop'));

elements.markerMode.addEventListener('change', (event) => patchSettings({ marker_mode: event.target.value }));
elements.brightness.addEventListener('input', (event) => {
  elements.brightnessOut.value = event.target.value;
  if (!applyingState) patchSettings({ brightness_threshold: Number(event.target.value) });
});
elements.clickBrightness.addEventListener('input', (event) => {
  elements.clickBrightnessOut.value = event.target.value;
  if (!applyingState) patchSettings({ click_brightness_threshold: Number(event.target.value) });
});
elements.confidenceRange.addEventListener('input', (event) => {
  elements.confidenceOut.value = Number(event.target.value).toFixed(2);
  if (!applyingState) patchSettings({ confidence_threshold: Number(event.target.value) });
});
elements.smooth.addEventListener('input', (event) => {
  elements.smoothOut.value = Number(event.target.value).toFixed(2);
  if (!applyingState) patchSettings({ smoothing_alpha: Number(event.target.value) });
});
elements.dwell.addEventListener('change', (event) => patchSettings({ enable_dwell_click: event.target.checked }));

refresh();
setInterval(refresh, 700);
