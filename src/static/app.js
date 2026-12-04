'use strict';

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const state = {
  encode: { file: null, preview: null, request: 0, controller: null, urls: [] },
  decode: { file: null, preview: null, request: 0, controller: null, urls: [] },
};
const tabs = ['encode', 'decode', 'compare'];
const methodNames = { lsb: 'LSB Sobel adaptive', 'dct-qim': 'DCT-QIM', pvd: 'PVD', emd: 'EMD' };
let activeTab = 'encode';
let decodedMessage = '';
let comparisonResult = null;
let comparisonController = null;
const number = (value, digits = 0) => new Intl.NumberFormat('vi-VN', {
  minimumFractionDigits: digits, maximumFractionDigits: digits,
}).format(value);

function announce(message) { $('#live-status').textContent = message; }
function themeLabel() {
  const dark = document.documentElement.dataset.theme === 'dark';
  $('#theme-toggle').setAttribute('aria-pressed', String(dark));
  $('#theme-toggle').setAttribute('aria-label', dark ? 'Bật nền sáng' : 'Bật nền tối');
  $('#theme-label').textContent = dark ? 'Nền sáng' : 'Nền tối';
}
themeLabel();
$('#theme-toggle').addEventListener('click', () => {
  const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem('stego-theme', next); } catch (_) { /* Storage may be disabled. */ }
  themeLabel();
});

function switchTab(mode) {
  activeTab = mode;
  for (const name of tabs) {
    const selected = name === mode;
    const tab = $(`#tab-${name}`);
    tab.classList.toggle('active', selected);
    tab.setAttribute('aria-selected', String(selected));
    tab.tabIndex = selected ? 0 : -1;
    $(`#panel-${name}`).hidden = !selected;
    const results = $(`#${name}-results`);
    if (results) results.hidden = !selected || !results.dataset.ready;
  }
}
$$('[role="tab"]').forEach(tab => {
  tab.addEventListener('click', () => switchTab(tab.id.replace('tab-', '')));
  tab.addEventListener('keydown', event => {
    if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    const index = tabs.indexOf(activeTab);
    const step = event.key === 'ArrowLeft' ? -1 : 1;
    const mode = event.key === 'Home' ? tabs[0] : event.key === 'End' ? tabs.at(-1) : tabs[(index + step + tabs.length) % tabs.length];
    switchTab(mode);
    $(`#tab-${mode}`).focus();
  });
});
$('#open-compare').addEventListener('click', () => {
  switchTab('compare');
  $('#compare-title').focus();
});
$('#compare-go-encode').addEventListener('click', () => {
  switchTab('encode');
  $('#tab-encode').focus();
});
$('#compare-case').addEventListener('change', event => {
  if (comparisonResult) showComparisonCase(comparisonResult, Number(event.target.value));
});

function updateThresholdLabel(mode) {
  const input = $(`#${mode}-threshold`);
  $(`#${mode}-threshold-value`).value = `T = ${input.value}`;
}

for (const mode of tabs) {
  $(`#${mode}-threshold`).addEventListener('input', () => updateThresholdLabel(mode));
}
$('#encode-threshold').addEventListener('change', () => clearResult('encode'));
const autoThreshold = $('#encode-auto-threshold');
function updateEncodeThresholdMode() {
  $('#encode-threshold-wrapper').hidden = autoThreshold.checked;
  $('#encode-threshold').disabled = autoThreshold.checked;
  $('#encode-threshold-note-auto').hidden = !autoThreshold.checked;
}
updateEncodeThresholdMode();
autoThreshold.addEventListener('change', () => {
  updateEncodeThresholdMode();
  clearResult('encode');
});
$('#decode-threshold').addEventListener('change', () => clearResult('decode'));
$('#manual-threshold').addEventListener('change', event => {
  $('#decode-auto-threshold').hidden = event.target.checked;
  $('#decode-threshold-wrapper').hidden = !event.target.checked;
  clearResult('decode');
});
$('#compare-threshold').addEventListener('input', () => {
  $('#compare-error').hidden = true;
  updateComparisonControls();
});
$('#compare-apply').addEventListener('click', recalculateComparison);

function busy(mode, loading) {
  const button = $(`#${mode}-submit`);
  button.disabled = loading;
  $('.spinner', button).hidden = !loading;
  $('.action-icon', button).hidden = loading;
  $('.button-text', button).textContent = loading ? 'Đang xử lý…' : mode === 'encode' ? 'Giấu tin vào ảnh' : 'Giải mã thông điệp';
  $(`#${mode}-form`).setAttribute('aria-busy', String(loading));
  if (mode === 'encode') $('#compare-empty-text').textContent = loading ? 'Đang nhúng và tính kết quả so sánh…' : 'Giấu tin vào một ảnh PNG để xem kết quả so sánh.';
}

function clearResult(mode) {
  const item = state[mode];
  item.request += 1;
  if (item.controller) item.controller.abort();
  item.controller = null;
  busy(mode, false);
  const section = $(`#${mode}-results`);
  section.hidden = true;
  delete section.dataset.ready;
  item.urls.forEach(url => URL.revokeObjectURL(url));
  item.urls = [];
  $(`#${mode}-error`).hidden = true;
  if (mode === 'decode') decodedMessage = '';
  if (mode === 'encode') showComparison(null);
}

function error(mode, message) {
  const node = $(`#${mode}-error`);
  node.textContent = message;
  node.hidden = false;
}

function selectFile(mode, file) {
  clearResult(mode);
  const item = state[mode];
  const input = $(`#${mode}-image`);
  if (file && !/\.png$/i.test(file.name) && file.type !== 'image/png') {
    selectFile(mode, null);
    error(mode, 'Vui lòng chọn một tệp ảnh PNG.');
    return;
  }
  if (item.preview) URL.revokeObjectURL(item.preview);
  item.file = file || null;
  item.preview = file ? URL.createObjectURL(file) : null;
  const zone = $(`#${mode}-drop`);
  $('.drop-empty', zone).hidden = !!file;
  $('.drop-preview', zone).hidden = !file;
  const meta = $(`#${mode}-file-meta`);
  meta.hidden = !file;
  const preview = $(`#${mode}-preview`);
  preview.onload = null;
  preview.onerror = null;
  if (!file) {
    input.value = '';
    preview.removeAttribute('src');
    return;
  }
  $('.file-name', meta).textContent = file.name;
  const size = file.size >= 1024 * 1024 ? `${number(file.size / 1024 / 1024, 2)} MB` : `${number(file.size / 1024, 1)} KB`;
  $('.file-size', meta).textContent = size;
  preview.onload = () => {
    if (item.file === file) $('.file-size', meta).textContent = `${preview.naturalWidth} × ${preview.naturalHeight} px · ${size}`;
  };
  preview.onerror = () => {
    if (item.file === file) error(mode, 'Không đọc được ảnh này. Hãy chọn một tệp PNG hợp lệ.');
  };
  preview.src = item.preview;
}

for (const mode of ['encode', 'decode']) {
  const zone = $(`#${mode}-drop`);
  const input = $(`#${mode}-image`);
  zone.addEventListener('click', event => { if (event.target !== input) input.click(); });
  zone.addEventListener('keydown', event => {
    if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); input.click(); }
  });
  input.addEventListener('change', () => { if (input.files[0]) selectFile(mode, input.files[0]); });
  let dragDepth = 0;
  zone.addEventListener('dragenter', event => { event.preventDefault(); dragDepth++; zone.classList.add('drag-over'); });
  zone.addEventListener('dragover', event => { event.preventDefault(); event.dataTransfer.dropEffect = 'copy'; });
  zone.addEventListener('dragleave', event => { event.preventDefault(); if (--dragDepth <= 0) zone.classList.remove('drag-over'); });
  zone.addEventListener('drop', event => {
    event.preventDefault(); dragDepth = 0; zone.classList.remove('drag-over');
    if (event.dataTransfer.files[0]) { input.value = ''; selectFile(mode, event.dataTransfer.files[0]); }
  });
}
$$('.remove-file').forEach(button => button.addEventListener('click', () => selectFile(button.dataset.mode, null)));
$('#encode-text').addEventListener('input', () => {
  $('#byte-count').textContent = `${number(new TextEncoder().encode($('#encode-text').value).length)} byte`;
  clearResult('encode');
});
for (const id of ['decode-cover', 'decode-meta', 'decode-expected']) {
  $(`#${id}`).addEventListener(id === 'decode-expected' ? 'input' : 'change', () => clearResult('decode'));
}
$('#has-expected').addEventListener('change', event => {
  $('#expected-wrapper').hidden = !event.target.checked;
  clearResult('decode');
});

function metricCard(label, value, unit = '') {
  const card = document.createElement('div');
  card.className = 'metric-card';
  const title = document.createElement('span'); title.className = 'metric-label'; title.textContent = label;
  const content = document.createElement('span'); content.className = 'metric-value'; content.textContent = value;
  if (unit) { const suffix = document.createElement('span'); suffix.className = 'metric-unit'; suffix.textContent = unit; content.append(suffix); }
  card.append(title, content);
  return card;
}

function showMetrics(mode, metrics) {
  const container = $(`#${mode}-metrics`);
  container.replaceChildren();
  const grid = document.createElement('div'); grid.className = 'metrics-grid';
  const valid = key => metrics[key] !== undefined && metrics[key] !== null;
  if (valid('payload')) grid.append(metricCard('Thông điệp', number(metrics.payload), 'byte'));
  if (mode === 'decode' && valid('threshold')) grid.append(metricCard('Ngưỡng Sobel', `T = ${number(metrics.threshold)}`));
  if (valid('capacity')) grid.append(metricCard('Dung lượng tối đa', number(metrics.capacity), 'byte'));
  if (valid('psnr')) grid.append(metricCard('PSNR', typeof metrics.psnr === 'number' ? number(metrics.psnr, 3) : String(metrics.psnr), 'dB'));
  if (valid('ssim')) grid.append(metricCard('SSIM', number(metrics.ssim, 6)));
  if (valid('ber')) grid.append(metricCard('BER', number(metrics.ber, 6)));
  if (valid('bpp')) grid.append(metricCard('Mật độ nhúng', number(metrics.bpp, 6), 'bpp'));
  if (valid('relative_capacity')) grid.append(metricCard('Dung lượng so với LSB 1-bit', number(metrics.relative_capacity, 3), 'lần'));
  if (grid.children.length) container.append(grid);
  if (valid('utilization')) {
    const ratio = Number(metrics.utilization);
    const percent = ratio > 0 && ratio < 0.000001 ? `${ratio.toExponential(2).replace('.', ',')}%` : `${number(ratio, ratio > 0 && ratio < 0.01 ? 6 : ratio < 1 ? 4 : 2)}%`;
    const section = document.createElement('div'); section.className = 'capacity-section';
    const heading = document.createElement('div'); heading.className = 'capacity-top';
    const label = document.createElement('span'); label.className = 'capacity-title'; label.textContent = 'Tỷ lệ sử dụng dung lượng';
    const value = document.createElement('span'); value.className = 'capacity-value'; value.textContent = percent;
    heading.append(label, value);
    const track = document.createElement('div'); track.className = 'capacity-track';
    track.setAttribute('role', 'progressbar'); track.setAttribute('aria-label', 'Tỷ lệ sử dụng dung lượng');
    track.setAttribute('aria-valuemin', '0'); track.setAttribute('aria-valuemax', '100'); track.setAttribute('aria-valuenow', String(Math.min(100, Math.max(0, ratio)))); track.setAttribute('aria-valuetext', percent);
    const fill = document.createElement('div'); fill.className = 'capacity-fill'; fill.style.width = `${Math.min(100, Math.max(0, ratio))}%`; track.append(fill);
    section.append(heading, track);
    if (valid('payload') && valid('capacity')) {
      const caption = document.createElement('p'); caption.className = 'capacity-caption';
      caption.textContent = `${number(metrics.payload)} / ${number(metrics.capacity)} byte đã sử dụng`;
      section.append(caption);
    }
    container.append(section);
  }
}

function comparisonChart(rows, key, title, unit, digits, scale) {
  const chart = document.createElement('figure');
  chart.className = 'benchmark-chart';
  const caption = document.createElement('figcaption');
  caption.textContent = title;
  const suffix = document.createElement('span');
  suffix.textContent = unit;
  caption.append(suffix);
  const plot = document.createElement('ul');
  plot.className = 'benchmark-plot';
  plot.style.setProperty('--method-count', rows.length);

  for (const row of rows) {
    const value = row[key];
    const column = document.createElement('li');
    column.dataset.method = row.method;
    const track = document.createElement('div');
    track.className = 'benchmark-track';
    const numeric = Number.isFinite(value);
    track.style.setProperty('--bar-height', `${numeric ? Math.max(0, 100 * value / scale) : value === '∞' ? 100 : 0}%`);
    const label = document.createElement('span');
    label.className = 'benchmark-value';
    label.textContent = numeric ? number(value, digits) : value ?? '—';
    const bar = document.createElement('span');
    bar.className = 'benchmark-bar';
    bar.hidden = !numeric || value <= 0;
    bar.setAttribute('aria-hidden', 'true');
    track.append(bar, label);
    const method = document.createElement('span');
    method.className = 'benchmark-method';
    method.textContent = methodNames[row.method];
    column.append(track, method);
    plot.append(column);
  }
  chart.append(caption, plot);
  return chart;
}

function comparisonTable(rows) {
  const columns = [
    ['payload', 0], ['capacity', 0], ['max_bpp', 6], ['bpp', 6],
    ['utilization', 4], ['ber', 8],
  ];
  const body = $('#compare-metrics');
  body.replaceChildren();
  for (const row of rows) {
    const line = document.createElement('tr');
    const method = document.createElement('th');
    method.scope = 'row';
    method.textContent = methodNames[row.method];
    line.append(method);
    for (const [key, digits] of columns) {
      const cell = document.createElement('td');
      cell.textContent = Number.isFinite(row[key]) ? number(row[key], digits) : '—';
      line.append(cell);
    }
    body.append(line);
  }
}

function updateComparisonControls() {
  const slider = $('#compare-threshold');
  const button = $('#compare-apply');
  const loading = Boolean(comparisonController);
  slider.disabled = loading;
  button.disabled = loading || !comparisonResult || Number(slider.value) === comparisonResult.threshold;
  button.textContent = loading ? 'Đang tính lại…' : 'Tính lại so sánh';
  $('#compare-case').disabled = loading || !comparisonResult || comparisonResult.cases.length === 1;
  $('#compare-content').setAttribute('aria-busy', String(loading));
}

function showComparison(comparison, selectedSize = comparison?.original_payload) {
  comparisonResult = comparison;
  $('#compare-empty').hidden = Boolean(comparison);
  $('#compare-content').hidden = !comparison;
  $('#open-compare').hidden = !comparison;
  const select = $('#compare-case');
  select.replaceChildren();
  if (!comparison) {
    comparisonController?.abort();
    comparisonController = null;
    $('#compare-error').hidden = true;
    $('#compare-charts').replaceChildren();
    comparisonTable([]);
    updateComparisonControls();
    return;
  }
  $('#compare-threshold').value = comparison.threshold;
  updateThresholdLabel('compare');
  const originalIndex = comparison.cases.findIndex(test => test.payload === comparison.original_payload);
  select.append(...comparison.cases.map((test, index) => {
    const size = `${number(test.payload)} byte`;
    return new Option(index === originalIndex ? `Thông điệp gốc · ${size}` : size, String(index));
  }));
  const selectedIndex = comparison.cases.findIndex(test => test.payload === selectedSize);
  const index = selectedIndex === -1 ? originalIndex : selectedIndex;
  select.value = String(index);
  showComparisonCase(comparison, index);
  updateComparisonControls();
}

function showComparisonCase(comparison, index) {
  const { payload, methods: rows } = comparison.cases[index];
  const label = payload === comparison.original_payload ? 'Thông điệp gốc' : 'Mẫu thử';
  $('#compare-summary').textContent = `${label} · ${number(payload)} byte · LSB Sobel adaptive với T = ${comparison.threshold}`;
  $('#compare-charts').replaceChildren(
    comparisonChart(rows, 'psnr', 'PSNR', 'dB', 2, comparison.psnr_scale),
    comparisonChart(rows, 'ssim', 'SSIM', '', 6, 1),
    comparisonChart(rows, 'utilization', 'Tỷ lệ sử dụng dung lượng', '%', 4, 100),
  );
  comparisonTable(rows);
  const full = rows.filter(row => row.capacity === payload);
  const limited = rows.filter(row => row.capacity < payload);
  const notes = [];
  if (full.length) {
    notes.push(`${full.map(row => methodNames[row.method]).join(', ')} đã đạt dung lượng tối đa.`);
  }
  if (limited.length) {
    const methods = limited.map(row => `${methodNames[row.method]} (tối đa ${number(row.capacity)} byte)`).join(', ');
    notes.push(`Lượng dữ liệu nhúng vượt dung lượng của ${methods}. Dấu — cho biết chỉ số chưa được đo.`);
  }
  const limit = $('#compare-limit');
  limit.textContent = notes.join(' ');
  limit.hidden = !notes.length;
  $('#compare-identical').hidden = !rows.some(row => row.psnr === '∞');
}

async function recalculateComparison() {
  if ($('#compare-apply').disabled) return;
  const threshold = $('#compare-threshold').value;
  const size = comparisonResult.cases[Number($('#compare-case').value)].payload;
  const form = new FormData();
  form.append('image', state.encode.file);
  form.append('text', $('#encode-text').value);
  form.append('threshold', threshold);
  form.append('size', size);

  const controller = new AbortController();
  comparisonController = controller;
  $('#compare-error').hidden = true;
  updateComparisonControls();
  announce(`Đang tính lại kết quả so sánh với T = ${threshold}.`);
  try {
    const data = await postForm('compare', form, controller.signal);
    if (comparisonController !== controller) return;
    showComparison(data, size);
    announce(`Đã cập nhật kết quả so sánh với T = ${data.threshold}.`);
  } catch (err) {
    if (comparisonController !== controller || err.name === 'AbortError') return;
    error('compare', requestError(err));
  } finally {
    if (comparisonController === controller) {
      comparisonController = null;
      updateComparisonControls();
    }
  }
}

function blobUrl(base64, type, mode) {
  const data = atob(base64.replace(/^data:[^,]*,/, ''));
  const bytes = new Uint8Array(data.length);
  for (let i = 0; i < data.length; i++) bytes[i] = data.charCodeAt(i);
  const url = URL.createObjectURL(new Blob([bytes], { type }));
  state[mode].urls.push(url);
  return url;
}

function showResult(mode, data) {
  showMetrics(mode, data.metrics || {});
  if (mode === 'encode') {
    showComparison(data.comparison);
    const metrics = data.metrics || {};
    const hasThreshold = metrics.threshold !== undefined && metrics.threshold !== null;
    $('#encode-selected-threshold').hidden = !hasThreshold;
    if (hasThreshold) {
      $('#encode-threshold-label').textContent = metrics.threshold_mode === 'auto'
        ? 'Ngưỡng tự động chọn theo PSNR' : 'Ngưỡng Sobel đã chọn';
      $('#encode-threshold-result').textContent = `T = ${number(metrics.threshold)}`;
    }
    $('#encode-readback').textContent = data.message || '(Thông điệp rỗng)';
    $('#result-cover').src = data.cover || state.encode.preview;
    $('#result-stego').src = data.image;
    $('#download-image').href = blobUrl(data.downloads.image, 'image/png', mode);
    $('#download-image').download = `${state.encode.file.name.replace(/\.png$/i, '')}_stego_t${data.metrics.threshold}.png`;
    $('#download-bundle').hidden = !data.downloads.bundle;
    if (data.downloads.bundle) $('#download-bundle').href = blobUrl(data.downloads.bundle, 'application/zip', mode);
  } else {
    decodedMessage = data.message || '';
    $('#decoded-text').textContent = decodedMessage || '(Thông điệp rỗng)';
    $('#copy-message span').textContent = 'Sao chép';
    $('#copy-message').classList.remove('copy-feedback');
  }
  const section = $(`#${mode}-results`);
  section.dataset.ready = 'true';
  section.hidden = activeTab !== mode;
  announce(mode === 'encode' ? 'Đã giấu thông điệp vào ảnh thành công.' : 'Đã trích xuất thông điệp.');
  if (activeTab === mode) {
    section.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth', block: 'start' });
    $(`#${mode}-result-title`).focus({ preventScroll: true });
  }
}

async function postForm(endpoint, form, signal) {
  const response = await fetch(`/api/${endpoint}`, { method: 'POST', body: form, signal });
  let data;
  try { data = await response.json(); }
  catch (err) {
    if (err.name === 'AbortError') throw err;
    throw new Error(response.status === 413 ? 'Tệp tải lên quá lớn. Hãy chọn ảnh có dung lượng nhỏ hơn.' : 'Không đọc được phản hồi từ máy chủ. Hãy thử lại.');
  }
  if (!response.ok) throw new Error(data.error || 'Không thể xử lý ảnh này.');
  return data;
}

function requestError(err) {
  return err instanceof TypeError ? 'Không kết nối được máy chủ. Kiểm tra ứng dụng đang chạy và thử lại.' : err.message;
}

async function submit(mode, event) {
  event.preventDefault();
  clearResult(mode);
  const item = state[mode];
  if (!item.file) { error(mode, 'Hãy chọn ảnh PNG trước khi tiếp tục.'); $(`#${mode}-drop`).focus(); return; }
  if (mode === 'encode' && !$('#encode-text').value.length) { error(mode, 'Hãy nhập thông điệp muốn giấu.'); $('#encode-text').focus(); return; }
  const form = new FormData();
  form.append('image', item.file);
  if (mode === 'encode') {
    form.append('text', $('#encode-text').value);
    form.append('threshold', autoThreshold.checked ? 'auto' : $('#encode-threshold').value);
  } else {
    if ($('#manual-threshold').checked) form.append('threshold', $('#decode-threshold').value);
    if ($('#decode-cover').files[0]) form.append('cover', $('#decode-cover').files[0]);
    if ($('#decode-meta').files[0]) form.append('meta', $('#decode-meta').files[0]);
    if ($('#has-expected').checked) form.append('expected', $('#decode-expected').value);
  }
  const request = item.request;
  const controller = new AbortController();
  item.controller = controller;
  busy(mode, true);
  announce('Đang xử lý ảnh.');
  try {
    const data = await postForm(mode, form, controller.signal);
    if (request !== item.request) return;
    showResult(mode, data);
  } catch (err) {
    if (err.name === 'AbortError' || request !== item.request) return;
    error(mode, requestError(err));
  } finally {
    if (request === item.request) { busy(mode, false); item.controller = null; }
  }
}
$('#encode-form').addEventListener('submit', event => submit('encode', event));
$('#decode-form').addEventListener('submit', event => submit('decode', event));
$('#copy-message').addEventListener('click', async () => {
  try {
    if (navigator.clipboard && window.isSecureContext) await navigator.clipboard.writeText(decodedMessage);
    else {
      const helper = document.createElement('textarea'); helper.value = decodedMessage; helper.className = 'sr-only'; document.body.append(helper); helper.select();
      const copied = document.execCommand('copy'); helper.remove(); if (!copied) throw new Error('copy');
      $('#copy-message').focus();
    }
    $('#copy-message span').textContent = 'Đã sao chép';
    $('#copy-message').classList.add('copy-feedback');
    announce('Đã sao chép thông điệp.');
  } catch (_) {
    $('#copy-message span').textContent = 'Chọn văn bản để sao chép';
    const selection = window.getSelection(); const range = document.createRange(); range.selectNodeContents($('#decoded-text')); selection.removeAllRanges(); selection.addRange(range);
    announce('Hãy sao chép phần văn bản đã được chọn.');
  }
});
