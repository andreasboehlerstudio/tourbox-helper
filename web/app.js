'use strict';

const main = document.querySelector('#main');
const dialog = document.querySelector('#dialog');
const toast = document.querySelector('#toast');
const search = document.querySelector('#search');
const controls = [
  ['top', 'Quer'], ['side', ''], ['scroll', ''], ['knob', ''], ['dial', ''],
  ['c1', 'C1'], ['c2', 'C2'], ['tour', ''], ['tall', ''], ['short', ''],
  ['up', '↑'], ['down', '↓'], ['left', '←'], ['right', '→'],
];
const dials = ['knob', 'scroll', 'dial'];
const layouts = { de: 'Deutsch · QWERTZ', us: 'US · QWERTY', fr: 'Französisch · AZERTY',
  jp: 'Japanisch · JIS', unknown: 'Unbekannt' };
const providers = { bundled: 'Starter-Kit', gallery: 'TourBox-Galerie', direct: 'Community',
  release: 'GitHub Releases', local: 'Eigene Datei', console: 'TourBox Console' };
const defaultView = location.hash.slice(1);
const launchSelection = new URLSearchParams(location.search);
const systemDark = matchMedia('(prefers-color-scheme: dark)');
let view = ['profile', 'starter', 'sources', 'settings'].includes(defaultView) ? defaultView : 'programs';
let app = 'Blender';
let selected = 'blender-starter';
let button = 'knob_press';
let slot = 0;
let state = null;
let toastTimer;
let busyAction = '';
let busyInstall = '';
let renderedApps = '';
let showAllApps = false;
let nativeAppearance;

function setTheme() {
  const preference = state?.preferences.appearance || 'system';
  const dark = preference === 'dark' || (preference === 'system' && systemDark.matches);
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  const switcher = document.querySelector('#theme-switch');
  switcher.textContent = dark ? '☼' : '☾';
  switcher.setAttribute('aria-label', t(dark ? 'Helle Darstellung' : 'Dunkle Darstellung'));
  switcher.title = switcher.getAttribute('aria-label');
  if (preference !== nativeAppearance) {
    window.webkit?.messageHandlers?.appearance?.postMessage(preference);
    nativeAppearance = preference;
  }
}

systemDark.addEventListener('change', setTheme);
localizePage('system');
setTheme();

function fold(value) {
  return value.toLocaleLowerCase().normalize('NFD').replace(/\p{Diacritic}/gu, '');
}

function matches(...values) {
  const phrase = fold(values.join(' '));
  return fold(search.value).trim().split(/\s+/).every(term => phrase.includes(term));
}

function profileMatches(profile) {
  return matches(profile.app, presetTitle(profile), profile.title, profile.author);
}

const h = value => String(value ?? '').replace(/[&<>"']/g, char =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]);
const tr = (message, values) => h(t(message, values));
const date = value => value ? new Date(value).toLocaleString(uiLanguage, { dateStyle: 'medium', timeStyle: 'short' }) : '';
const shortLabel = (label, kind = '') => `<span class="status ${kind}">${h(label)}</span>`;
const mark = name => {
  const icon = state.appIcons?.[name];
  return `<span class="app-mark" aria-hidden="true">${icon ?
    `<img src="${h(icon)}" loading="lazy" decoding="async" alt="">` : ''}</span>`;
};

document.addEventListener('error', event => {
  if (event.target.matches?.('.app-mark img')) event.target.hidden = true;
}, true);

async function readState(draw = true) {
  const response = await fetch('/api/state', { cache: 'no-store' });
  if (!response.ok) throw new Error(t('Die lokale App ist nicht erreichbar.'));
  const next = await response.json();
  if (draw && JSON.stringify(next) === JSON.stringify(state)) return;
  if (!state && view === 'profile') {
    const requested = next.profiles.find(item => item.id === launchSelection.get('preset'));
    const index = Number(launchSelection.get('datei'));
    if (requested) {
      selected = requested.id;
      app = requested.app;
      slot = Number.isInteger(index) && requested.current?.files[index] ? index : 0;
      const bindings = requested.current?.files[slot]?.bindings || {};
      button = requested.id === 'blender-starter' ? 'knob_press' :
        Object.keys(bindings).find(key => next.buttons[key]) || 'knob_press';
    }
  }
  state = next;
  localizePage(state.preferences.uiLanguage || 'system');
  if (!state.apps.includes(app) && view === 'programs') {
    app = state.apps.find(name => profilesFor(name).length) || state.apps[0] || '';
  }
  if (!draw || dialog.open || main.contains(document.activeElement) &&
      ['INPUT', 'SELECT', 'SUMMARY'].includes(document.activeElement.tagName)) {
    updateHeader();
    return;
  }
  render();
}

async function action(route, body, headers = {}) {
  const binary = body instanceof ArrayBuffer;
  const response = await fetch('/api/' + route, {
    method: 'POST',
    headers: { 'X-Profile-Token': state.token, 'Content-Type': binary ? 'application/octet-stream' : 'application/json', ...headers },
    body: binary ? body : JSON.stringify(body),
  });
  const result = await response.json();
  if (!response.ok) {
    const message = result.error || 'Aktion fehlgeschlagen.';
    throw new Error(t(message));
  }
  return result;
}

function notify(text, error = false) {
  clearTimeout(toastTimer);
  toast.textContent = text;
  toast.classList.toggle('bad', error);
  toast.hidden = false;
  toastTimer = setTimeout(() => { toast.hidden = true; }, 4800);
}

function activeProfile() {
  const choices = state.profiles.filter(profile => profile.app === app);
  return choices.find(profile => profile.id === selected) || choices[0];
}

function profilesFor(name) {
  return state.profiles.filter(profile => profile.app === name && profile.compatible);
}

function select(profile) {
  if (!profile) return;
  selected = profile.id;
  app = profile.app;
  slot = 0;
  button = profile.id === 'blender-starter' ? 'knob_press' :
    Object.keys(profile.current?.files[0]?.bindings || {}).find(key => state.buttons[key]) || 'knob_press';
  navigate('profile');
}

function navigate(next) {
  view = next;
  history.replaceState(null, '', '#' + view);
  render();
}

function updateHeader() {
  const label = state.layout;
  const node = document.querySelector('#layout-status');
  node.textContent = t(label.label) + (label.manual ? ' · ' + t('manuell') : '');
  node.title = label.id;
  const refresh = document.querySelector('#refresh');
  refresh.disabled = state.running;
  refresh.querySelector('span').textContent = state.running ? t('Updates werden geprüft …') : t('Updates prüfen');
}

function render() {
  setTheme();
  if (!state) return;
  const focused = document.activeElement?.outerHTML;
  updateHeader();
  document.querySelectorAll('[data-view]').forEach(node => {
    const active = node.dataset.view === view;
    node.classList.toggle('active', active);
    if (node.tagName === 'BUTTON') node.setAttribute('aria-current', active ? 'page' : 'false');
  });
  const counts = new Map();
  for (const profile of state.profiles.filter(item => item.compatible && profileMatches(item))) {
    counts.set(profile.app, (counts.get(profile.app) || 0) + 1);
  }
  const searching = Boolean(search.value.trim());
  const apps = state.apps.filter(name => counts.has(name) || ((searching || showAllApps || !counts.size) && matches(name))).sort(
    (a, b) => Number(counts.has(b)) - Number(counts.has(a)) || (a === 'Blender' ? -1 : b === 'Blender' ? 1 : a.localeCompare(b, uiLanguage)));
  const showEmptyApps = !searching && state.apps.some(name => !counts.has(name));
  if (view === 'programs' && !apps.includes(app)) app = apps[0] || '';
  const items = `<p class="app-header">${tr('Installiert')} <span>${state.apps.length}</span></p>` + apps.map(name =>
    `<button type="button" class="${name === app && ['profile', 'programs'].includes(view) ? 'active' : ''}" data-app="${h(name)}">
      ${mark(name)} <span class="app-text">${h(name)}</span><span class="app-count" aria-label="${tr('{count} Presets', { count: counts.get(name) || 0 })}">${counts.get(name) || '–'}</span></button>`).join('') +
    (showEmptyApps ? `<button type="button" class="apps-more" data-action="all-apps" aria-expanded="${showAllApps}">
      ${showAllApps ? t('Weniger anzeigen') : t('Programme ohne Presets anzeigen')}</button>` : '');
  if (items !== renderedApps) {
    document.querySelector('#app-list').innerHTML = items;
    renderedApps = items;
  }
  const pages = { programs: renderPrograms, profile: renderProfile, starter: renderStarter, sources: renderSources, settings: renderSettings };
  main.innerHTML = pages[view]();
  if (focused && focused.includes('data-control=')) {
    const prior = [...main.querySelectorAll('[data-control]')].find(item => item.outerHTML === focused);
    if (prior) prior.focus({ preventScroll: true });
  }
}

function installButton(profile, file) {
  if (!profile.compatible || file && !file.directInstall || !file && !profile.directDownload) return '';
  if (file?.active) return `<span class="installed-note">${tr('Installiert und aktiv')}</span>`;
  const pending = busyInstall === profile.id + ':' + (file?.slot ?? '');
  const label = pending ? t('Wird installiert …') : file?.linked ? t('Aktivieren') :
    file?.repair?.length ? t('Anpassen & installieren') : t('Installieren');
  return `<button type="button" class="primary" data-action="install" data-id="${h(profile.id)}"
    data-slot="${file?.slot ?? ''}" data-version="${profile.current?.id ?? ''}" ${busyInstall ? 'disabled' : ''}>${h(label)}</button>`;
}

function modelHint(profile) {
  if (profile.models.length) return profile.models.join(' / ');
  if (profile.modelHint?.length) return profile.modelHint.join(' / ') + ' ' + t('laut Titel');
  return t('Modell nicht angegeben');
}

function presetTitle(profile) {
  if (profile.provider === 'console') {
    return t('Offizielles Photoshop-Preset · {language}', { language: t(state.photoshopLanguages[profile.language]) });
  }
  // Gallery authors retain control of the names they publish.
  return profile.starter && ['bundled', 'gallery'].includes(profile.provider) ? t(profile.title) : profile.title;
}

function photoshopLanguage() {
  return `<label class="profile-language" for="photoshop-language">${tr('Photoshop-Sprache')}
    <select id="photoshop-language" data-change="photoshopLanguage">${Object.entries(state.photoshopLanguages)
      .map(([id, label]) => `<option value="${id}" ${id === state.preferences.photoshopLanguage ? 'selected' : ''}>${tr(label)}</option>`).join('')}
    </select></label>`;
}

function renderPrograms() {
  const available = profilesFor(app).filter(profileMatches);
  const count = available.length;
  const info = app ? [state.appVersions[app], count === 1 ? t('1 verfügbares Preset') : t('{count} verfügbare Presets', { count })]
    .filter(Boolean).join(' · ') : '';
  const rows = available.map(profile => `<article class="source-row">
    <div class="source-title">
      <div><strong>${h(presetTitle(profile))}</strong><span class="row-meta">${tr(providers[profile.provider])}
        ${profile.provider !== 'bundled' ? ' · ' + h(profile.provider === 'console' ? modelHint(profile) : t(profile.author)) : ''}
        ${app === 'Photoshop' && profile.provider !== 'console' ? ' · ' + h(modelHint(profile)) : ''}
        ${profile.current?.files.some(file => file.repair?.length) ? ' · ' + tr('Pinsel-Fix verfügbar') : ''}</span></div>
    </div>
    <div class="actions">${profile.diff ? shortLabel(t('Update geladen'), 'check') : ''}
      <button type="button" class="secondary" data-action="open" data-id="${h(profile.id)}">${tr('Belegung ansehen')}</button>
      ${(profile.current?.files.length || 0) <= 1 ? installButton(profile, profile.current?.files[0]) : ''}
    </div></article>`).join('');
  return heading(app || t('Programme'), info,
    (app === 'Photoshop' ? photoshopLanguage() : '') +
    `<button type="button" class="plain" data-action="scan">${tr('Programme neu erkennen')}</button>`) +
    (state.galleryError ? `<p class="callout">${tr('TourBox-Galerie gerade nicht erreichbar. Gespeicherte Liste wird angezeigt.')}</p>` : '') +
    (rows ? `<div class="table-frame">${rows}</div>` :
      `<p class="panel profile-empty">${search.value ? t('Keine passenden Presets.') : app ? t('Für dieses Programm sind in deinen Quellen keine Presets verfügbar.') : t('Keine installierten Programme gefunden.')}</p>`);
}

function heading(title, meta, controls = '') {
  return `<section class="page-title"><div><h1>${h(title)}</h1>${meta ? `<p class="subtitle">${h(meta)}</p>` : ''}</div>
    ${controls && `<div class="actions">${controls}</div>`}</section>`;
}

function shortcut(binding) {
  if (!binding) return '—';
  if (binding.type === 'key') {
    const labels = state.os === 'macOS' ? { win: 'Ctrl', ctrl: '⌘', shift: 'Shift', alt: '⌥' } :
      { win: 'Win', ctrl: 'Ctrl', shift: 'Shift', alt: 'Alt' };
    return [...(binding.mods || []).map(mod => labels[mod] || mod), binding.key].join(' + ');
  }
  if (binding.type === 'rotary') {
    return [binding.cw, binding.ccw].map(part => part.mouse || shortcut({ type: 'key', ...part })).join(' / ');
  }
  return { mouse: t('Mausaktion'), raw: t('In Console prüfen'), builtin: t('App-Funktion'),
    macro: t('Makro'), tourmenu: 'TourMenu' }[binding.type] || '—';
}

function profileBadge(profile) {
  if (!profile.compatible) return shortLabel(t('Andere Plattform oder Modell'), 'wait');
  if (profile.error) return shortLabel(t('Quelle derzeit nicht erreichbar'), 'check');
  if (profile.diff) return shortLabel(t('Update geladen'), 'check');
  if (profile.current) return '';
  return shortLabel(profile.following ? t('Wartet auf Download') : t('Verfügbar'), 'wait');
}

function matchingLayout(profile, file) {
  const effective = state.layout.effective;
  if (file?.repair?.length) return '';
  if (effective === 'unknown') return t('Systemlayout nicht erkannt. Du kannst es in den Einstellungen auswählen.');
  if (profile.provider === 'console') return '';
  if (profile.layout === 'us' && effective !== 'us') return t('Englisches Preset. Prüfe Sonderzeichen sowie Y und Z.');
  if (profile.layout === 'jp' && effective !== 'jp') return t('Für japanisches JIS belegt. Prüfe die Tastenkürzel vor dem Einsatz.');
  if (profile.layout === 'unknown') return t('Tastaturlayout der Quelle unbekannt. Prüfe die Kürzel vor dem Import.');
  return '';
}

function renderControlGrid(file) {
  const bindings = file.bindings;
  return controls.map(([key, text]) => {
    const isDial = dials.includes(key);
    const pressed = button === key || (isDial && button === key + '_press');
    const chosen = isDial && (bindings[key + '_press'] || !bindings[key]) ? key + '_press' : key;
    const cls = [key, isDial && key !== 'scroll' ? 'round' : '', key === 'scroll' ? 'wheel' : '',
      !bindings[key] && !(isDial && bindings[key + '_press']) ? 'unbound' : '', pressed ? 'selected' : ''].join(' ');
    return `<button type="button" class="ctl ${cls}" aria-pressed="${pressed}" data-control="${chosen}"
      aria-label="${tr(state.buttons[key])}" title="${tr(state.buttons[key])}">${tr(text)}</button>`;
  }).join('');
}

function renderInspector(profile, file) {
  const binding = file.bindings[button];
  const known = state.starter[profile.id]?.[button];
  const cache = profile.test?.digest === profile.current.id && profile.test.slot === slot ? profile.test : null;
  const check = cache?.results[button];
  const confirmed = profile.manual[profile.current.id + ':' + slot + ':' + state.layout.effective + ':' + button];
  const dial = button.replace('_press', '');
  const toggles = dials.includes(dial) ? `<div class="control-toggle" aria-label="${tr('Drehbewegung oder Klick')}">
    <button class="${button === dial ? 'active' : ''}" data-control="${dial}" type="button">${tr('Drehen')}</button>
    <button class="${button !== dial ? 'active' : ''}" data-control="${dial}_press" type="button">${tr('Drücken')}</button>
  </div>` : '';
  const heading = t(known?.label) || (check?.matches.length === 1 ? check.matches[0].name : null);
  const keys = binding?.type === 'key' || binding?.type === 'rotary' ? shortcut(binding) : null;
  const title = heading || (binding ? shortcut(binding) : t('Nicht belegt'));
  const foot = binding && binding.type !== 'raw' ?
    `<div class="inspector-foot"><button type="button" class="secondary" data-action="guided">${tr('Taste testen')}</button></div>` : '';
  return `<section class="panel inspector">
    <div class="panel-header"><h2>${tr('Belegung')}</h2></div>
    <div class="inspector-content">
      <p class="control-name">${tr(state.buttons[button] || button)}</p>
      ${toggles}
      <h2>${h(title)}</h2>
      ${known?.description ? `<p class="body-text">${tr(known.description)}</p>` : ''}
      ${keys && keys !== title ? `<span class="kbd">${h(keys)}</span>` : ''}
      ${check?.status === 'match' ? shortLabel(t('In Blender-Standardbelegung gefunden')) :
        check?.status === 'check' ? shortLabel(t('In Blender manuell prüfen'), 'check') : ''}
      ${typeof confirmed === 'boolean' ? shortLabel(confirmed ? t('Von dir bestätigt') : t('Funktion prüfen'), confirmed ? '' : 'check') : ''}
      ${check?.matches.length ? `<details><summary>${tr('Blender-Befehle')}</summary><ul>${check.matches.map(row =>
        `<li>${h(row.name)} <small>${h(row.scope)}</small></li>`).join('')}</ul></details>` : ''}
    </div>
    ${foot}
  </section>`;
}

function renderProfile() {
  const profile = activeProfile();
  if (!profile) return heading(app, '') + `<div class="panel profile-empty">${tr('Füge unter Quellen ein Preset für diese App hinzu.')}</div>`;
  if (slot >= (profile.current?.files.length || 0)) slot = 0;
  const file = profile.compatible ? profile.current?.files[slot] : null;
  const profileList = state.profiles.filter(item => item.app === app);
  const tablet = file?.format === '.tbx';
  const fileRoute = profile.current ? `/api/file/${profile.id}/${profile.current.id}/${slot}` : '';
  const importAction = tablet ? `<a class="secondary" href="${fileRoute}" download>${tr('Tablet-Datei speichern')}</a>` :
    (profile.current ? `<a class="secondary" href="${fileRoute}" download>${tr('Original speichern')}</a>` : '') +
    (installButton(profile, file) || (file ? `<button type="button" class="primary" data-action="download">${tr('Import vorbereiten')}</button>` : ''));
  const title = heading(app, state.appVersions[app] ? state.appVersions[app] + ' · ' + state.os : state.os,
    (app === 'Blender' && file && !tablet
      ? `<button type="button" class="secondary" data-action="test" ${busyAction === 'test' ? 'disabled' : ''}>${busyAction === 'test' ? 'Blender prüft …' : 'Mit Blender prüfen'}</button>` : '') +
    (app === 'Photoshop' && file && !tablet && !file.opaque ?
      `<button type="button" class="secondary" data-action="check-photoshop" ${busyAction ? 'disabled' : ''}>
        ${busyAction === 'photoshop' ? t('Wird geprüft …') : t('Belegung prüfen')}</button>` : '') + importAction);
  const selectors = `<div class="profile-line"><label for="profile-picker">${tr('Preset')}</label>
    <select id="profile-picker" data-change="preset">${profileList.map(item =>
      `<option value="${h(item.id)}" ${profile.id === item.id ? 'selected' : ''}>${h(presetTitle(item))} · ${tr(item.author)}</option>`).join('')}</select>
    ${profile.current?.files.length > 1 ? `<label for="file-picker">${tr('Datei')}</label><select id="file-picker" data-change="file">${
      profile.current.files.map((item, index) => `<option value="${index}" ${slot === index ? 'selected' : ''}>${h(item.name)}</option>`).join('')}</select>` : ''}
    ${profileBadge(profile)}
  </div>`;
  const blocked = matchingLayout(profile, file);
  const alert = blocked ? `<p class="callout">${h(blocked)}</p>` : '';
  const repair = file?.repair?.length ? `<section class="panel repair-panel">
    <div><h2>${tr(layouts[state.layout.effective])}</h2>
    <p>${tr('Der Launcher ersetzt diese Kürzel durch die Photoshop-Mausgeste. Halte den Zeiger beim Drehen über der Leinwand.')}</p>
    <ul>${file.repair.map(change => `<li>${tr(state.buttons[change.control] || (['0x06', '0x07'].includes(change.control) ? 'Tastenkombination am Drehknopf' : 'Weitere Reglereinstellung'))}
      · ${tr(change.label)} · <code>${h(change.before)}</code></li>`).join('')}</ul></div>
    <a class="secondary" href="${fileRoute}?adapted=1" download>${tr('Mit Pinsel-Fix speichern')}</a>
  </section>` : '';
  const diagnostics = profile.error ? `<p class="callout" title="${h(profile.error)}">${tr('Download fehlgeschlagen. Gespeicherte Dateien bleiben verfügbar.')}</p>` : '';
  const links = `<div class="sublinks"><button type="button" class="quiet" data-view="programs">${tr('Alle Presets für {app}', { app })}</button>
    <span>${tr(providers[profile.provider])} · ${tr(profile.author)}</span>
    <span>${h(modelHint(profile))}${profile.modelSource ? ' · ' + tr('Angabe von {source}', { source: t(profile.modelSource) }) : ''}</span>
    ${profile.languages?.length ? `<span>${tr('Preset-Sprache')} ${h(profile.languages.map(language => t(language)).join(' / '))}</span>` : ''}
    ${profile.page ? `<a href="${h(profile.page)}" target="_blank" rel="noopener noreferrer">${tr('Original öffnen ↗')}</a>` : ''}
    ${profile.checked ? `<span>${tr('Geprüft {date}', { date: date(profile.checked) })}</span>` : ''}
    ${profile.history.length > 1 ? `<button type="button" class="quiet" data-action="history">${tr('Versionen')}</button>` : ''}
  </div>`;
  const update = profile.diff ? `<section class="details-block"><details open><summary>${tr('Update bereit')} · ${
    profile.diff.length ? tr('{count} erkannte Änderungen', { count: profile.diff.length }) : tr('Datei geändert')}</summary>
    ${profile.diff.length ? `<ul>${profile.diff.slice(0, 15).map(row =>
      `<li>${tr(row.button)} · ${tr(row.before)} → ${tr(row.after)}</li>`).join('')}</ul>` : `<p>${tr('Belegungen in TourBox Console prüfen.')}</p>`}
    <button type="button" class="quiet" data-action="apply-update">${tr('Neue Version auswählen')}</button>
  </details></section>` : '';
  if (!file) return title + selectors + alert + diagnostics + `<div class="panel profile-empty">
    <p>${profile.compatible ? profile.provider === 'console' ?
      t('Dieses Original wird aus einer lokal installierten TourBox Console geladen.') :
      t('Für dieses Preset liegt noch keine lokale Datei vor.') : t('Das Preset passt zu einer anderen Plattform oder einem anderen Modell.')}</p>
    ${profile.compatible && profile.provider !== 'console' ? `<button class="quiet" type="button" data-action="fetch" data-id="${h(profile.id)}">${tr('Preset laden')}</button>` : ''}</div>` + links;
  if (tablet) return title + selectors + `<p class="panel profile-empty">${tr('Diese .tbx-Datei ist für die TourBox-App auf dem Tablet vorgesehen.')}</p>` + links;
  const currentTest = profile.test?.digest === profile.current.id && profile.test.slot === slot ? profile.test : null;
  const versionChanged = currentTest && currentTest.version !== state.appVersions.Blender;
  const results = currentTest ? Object.values(currentTest.results) : [];
  const usable = results.filter(result => result.status === 'match').length;
  const report = versionChanged ? `<p class="callout">${tr('Blender-Version geändert. Kürzel erneut prüfen.')}</p>` : currentTest ?
    `<p class="callout positive">${tr('Blender {version} · {found} von {total} lesbaren Tastenkürzeln in der Standardbelegung gefunden.',
      { version: currentTest.version, found: usable, total: results.length })}</p>` : '';
  const extra = profile.id === 'blender-starter' ? [] : Object.keys(file.bindings).filter(key => !controls.some(row => row[0] === key) && !dials.some(d => d + '_press' === key));
  if (file.opaque) return title + selectors + alert + diagnostics + repair + `<div class="panel profile-empty">${tr('Die Preset-Datei ist verfügbar. Dieses Tabellenformat lässt sich in TourBox Console einsehen.')}</div>` + update + links;
  const check = app === 'Photoshop' ? renderBrushCheck(profile) : '';
  return title + selectors + alert + diagnostics + repair + check + `<div class="board">
    <section class="panel device-panel">
      <div class="panel-header"><h2>TourBox ${h(state.preferences.model)}</h2></div>
      <div class="device-pad"><div class="device" aria-label="${tr('TourBox-Bedienelemente')}">${renderControlGrid(file)}</div></div>
    </section>
    ${renderInspector(profile, file)}
  </div>` + report + update + (extra.length ? `<section class="details-block"><details><summary>${tr('Weitere Belegungen ({count})', { count: extra.length })}</summary>
    <ul>${extra.map(key => `<li><button type="button" class="quiet" data-control="${h(key)}">${h(key)} · ${h(shortcut(file.bindings[key]))}</button></li>`).join('')}</ul>
    </details></section>` : '') + links;
}

function validBrushCheck(profile) {
  const report = profile?.brushCheck;
  return report && report.digest === profile.current?.id && report.slot === slot
    && report.layout === state.layout.effective && report.language === state.preferences.photoshopLanguage ? report : null;
}

function renderBrushCheck(profile) {
  const report = validBrushCheck(profile);
  if (!report) return '';
  const checked = report.results.length;
  return `<section class="panel test-panel">
    <div class="panel-header"><h2>${tr('Belegungsprüfung')}</h2><span>${h(report.version || t('Adobe-Standardbelegung fehlt'))}</span></div>
    ${checked ? report.results.map(row => {
      const manual = report.manual[String(row.code)];
      const status = typeof manual === 'boolean' && row.active !== false ? shortLabel(manual ? t('Am Gerät bestätigt') : t('Am Gerät fehlgeschlagen'), manual ? '' : 'check')
        : row.active === true ? shortLabel(t('In TourBox aktiv')) : shortLabel(row.active === false ? t('Aktives Preset weicht ab') : t('Aktive Belegung unbekannt'), 'wait');
      return `<div class="source-row test-row"><div><strong>${tr(row.label)}</strong>
        <span class="row-meta">${row.defaults ? tr('Adobe-Standard') + ' · ' + h(row.defaults.join(' / ')) : tr('Adobe-Standardkürzel unbekannt')}${row.adapted ? ' · ' + tr('Mausgeste vorbereitet') : ''}</span>
        </div><div class="actions">${status}<button class="secondary" type="button" data-action="test-brush"
          data-code="${row.code}" ${row.active === false ? 'disabled' : ''}>${tr('Am Gerät testen')}</button></div></div>`;
    }).join('') : `<p class="profile-empty">${tr('Dieses Preset enthält keine erkennbaren englischen Pinselpaare.')}</p>`}
  </section>`;
}

function renderStarter() {
  const shortlist = state.profiles.filter(item => item.starter && item.compatible && state.apps.includes(item.app));
  const result = shortlist.map(profile => `<article class="card">
    <div class="card-top">${mark(profile.app)} <div><h3>${h(profile.app)}</h3><span class="meta">${h(presetTitle(profile))} · ${tr(profile.author)}</span></div></div>
    ${profileBadge(profile)}
    <div class="actions"><button type="button" data-action="open" data-id="${h(profile.id)}" class="secondary">
      ${profile.current ? t('Ansehen') : t('Auswählen')}</button></div>
  </article>`).join('');
  return heading(t('Starter-Kit'), t('Vorschläge für deine installierten Programme.'),
    `<button type="button" class="primary" data-action="refresh">${tr('Starter-Kit aktualisieren')}</button>`) +
    (result ? `<div class="card-grid">${result}</div>` : `<p class="panel profile-empty">${tr('Für dieses Modell wurden keine passenden Starter-Presets gefunden.')}</p>`);
}

function renderSources() {
  const rows = state.profiles.filter(item => item.provider !== 'bundled' && profileMatches(item));
  function row(item) {
    return `<article class="source-row"><div class="source-title">${mark(item.app)}
      <div><strong>${h(item.app)} · ${h(presetTitle(item))}</strong><span class="row-meta">${tr(item.author)} · ${h((item.systems || []).join(' / ') || t('Plattform prüfen'))}</span></div>
      </div><div class="actions">
        <button type="button" class="plain" data-action="open" data-id="${h(item.id)}">${tr('Öffnen')}</button>
        ${['local', 'console'].includes(item.provider) ? '' : `<label class="row-meta"><input type="checkbox" data-change="follow"
          data-id="${h(item.id)}" ${item.following ? 'checked' : ''}> ${tr('Abonniert')}</label>`}
        ${item.page ? `<a class="quiet" href="${h(item.page)}" target="_blank" rel="noopener noreferrer">${tr('Original ↗')}</a>` : ''}
      </div></article>`;
  }
  return heading(t('Quellen'), t('Abonnierte Downloads werden automatisch geprüft.'),
    `<button type="button" class="secondary" data-action="local">${tr('Datei hinzufügen')}</button><button type="button" class="primary" data-action="add">${tr('Quelle hinzufügen')}</button>`) +
    `<div class="section-head"><h2>${tr('Offizielle Presets')}</h2></div>
    <div class="table-frame">${rows.filter(item => item.provider === 'console').map(row).join('')}</div>
    <div class="section-head"><h2>${tr('TourBox-Galerie')}</h2><a href="${h(state.gallery)}" target="_blank" rel="noopener noreferrer">${tr('Galerie öffnen ↗')}</a></div>
    <div class="table-frame">${rows.filter(item => item.provider === 'gallery').map(row).join('')}</div>
    <div class="section-head"><h2>${tr('Community und eigene Dateien')}</h2><a href="https://www.reddit.com/r/tourbox/" target="_blank" rel="noopener noreferrer">${tr('Community öffnen ↗')}</a></div>
    <div class="table-frame">${rows.filter(item => ['local', 'direct', 'release'].includes(item.provider)).map(row).join('')}</div>`;
}

function renderSettings() {
  const preferences = state.preferences;
  const options = Object.entries({ auto: t('Vom System übernehmen'), ...layouts })
    .filter(([id]) => id !== 'unknown').map(([id, label]) =>
      `<option value="${id}" ${id === preferences.layout ? 'selected' : ''}>${tr(label)}</option>`).join('');
  return heading(t('Einstellungen'), state.os) + `<div class="panel formula">
    <div class="setting-row"><div><label for="ui-language">${tr('App-Sprache')}</label></div>
      <select id="ui-language" data-change="uiLanguage">${Object.entries({ system: t('Wie System'), ...languages })
        .map(([id, label]) => `<option value="${id}" ${id === (preferences.uiLanguage || 'system') ? 'selected' : ''}>${h(label)}</option>`).join('')}</select></div>
    <div class="setting-row"><div><label for="system-layout">${tr('Tastaturlayout')}</label>
      <p>${tr('System')} · ${tr(layouts[state.layout.detected])}${state.layout.id ? ' · ' + h(state.layout.id) : ''}</p></div>
      <select id="system-layout" data-change="layout">${options}</select></div>
    <div class="setting-row"><div><label for="model">${tr('TourBox-Modell')}</label><p>${tr('Bestimmt, welche Starter-Presets vorgeschlagen werden.')}</p></div>
      <select id="model" data-change="model">${['Elite', 'NEO', 'Elite Plus', 'Lite'].map(item =>
        `<option value="${item}" ${item === preferences.model ? 'selected' : ''}>${item}</option>`).join('')}</select></div>
    <div class="setting-row"><div><label for="appearance">${tr('Darstellung')}</label></div>
      <select id="appearance" data-change="appearance">${Object.entries({ system: t('Wie System'), light: t('Hell'), dark: t('Dunkel') })
        .map(([id, label]) => `<option value="${id}" ${id === (preferences.appearance || 'system') ? 'selected' : ''}>${label}</option>`).join('')}</select></div>
    <div class="setting-row"><div><label for="automatic">${tr('Automatische Downloads')}</label>
      <p>${tr('Beim Start und alle {hours} Stunden, solange die App läuft.', { hours: state.intervalHours })}</p></div>
      <input id="automatic" type="checkbox" data-change="auto" ${preferences.auto ? 'checked' : ''}></div>
  </div>`;
}

function showDialog(content) {
  dialog.innerHTML = content;
  dialog.showModal();
}

function inputDialog(local) {
  const title = local ? t('Preset-Datei hinzufügen') : t('Quelle hinzufügen');
  const source = local ? `<label>${tr('Datei auswählen')}<input type="file" name="file" accept=".tb,.tbx,.zip" required></label>` :
    `<label>${tr('Link')}<input type="url" name="url" placeholder="https://…" required></label><label>${tr('GitHub-Dateiname (optional)')}<input name="asset" placeholder="Preset.tb"></label>`;
  showDialog(`<h2>${title}</h2><p>${local ? t('Öffnet eine vorhandene TourBox-Preset-Datei.') :
    t('TourBox-Teil-Link, direkter Preset-Download oder GitHub-Releases-Seite.')}</p>
    <form data-form="${local ? 'local' : 'add'}">${source}
      <label>${tr('Ziel-App')}<input name="app" placeholder="${tr('z. B. Blender')}"></label>
      <p class="error" hidden></p>
      <div class="actions"><button type="button" class="secondary" data-action="close">${tr('Abbrechen')}</button>
      <button class="primary" type="submit">${tr('Hinzufügen')}</button></div></form>`);
}

async function handleClick(target) {
  const current = activeProfile();
  const id = target.dataset.id || current?.id;
  const selectedFile = current?.current?.files[slot];
  const command = target.dataset.action;
  if (command === 'open') return select(state.profiles.find(item => item.id === id));
  if (command === 'toggle-theme') {
    await action('settings', { appearance: document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark' });
    await readState(false);
    return render();
  }
  if (command === 'all-apps') {
    showAllApps = !showAllApps;
    render();
    document.querySelector('.apps-more')?.focus({ preventScroll: true });
    return;
  }
  if (command === 'install') {
    if (busyInstall) return;
    const targetSlot = target.dataset.slot === '' ? null : Number(target.dataset.slot);
    busyInstall = id + ':' + (targetSlot ?? '');
    render();
    try {
      const result = await action('install', { id, slot: targetSlot, version: target.dataset.version || null });
      notify(t(result.repairs?.length ? 'Preset mit Pinsel-Fix für {app} aktiv.' :
        'Preset in TourBox installiert und für {app} aktiv.', { app: result.app }));
    } finally {
      busyInstall = '';
      await readState(false);
      render();
    }
    return;
  }
  if (command === 'close') return dialog.close();
  if (command === 'add' || command === 'local') return inputDialog(command === 'local');
  if (command === 'history') {
    return showDialog(`<h2>${tr('Gespeicherte Versionen')}</h2><div class="table-frame">${current.history.map(item =>
      `<div class="source-row"><span>${h(item.tag || date(item.date))}</span>
      <button type="button" class="secondary" data-action="select-version" data-version="${h(item.id)}"
      ${item.id === current.current.id ? 'disabled' : ''}>${item.id === current.current.id ? 'Ausgewählt' : 'Auswählen'}</button></div>`).join('')}</div>
      <div class="actions"><button class="secondary" type="button" data-action="close">${tr('Schließen')}</button></div>`);
  }
  if (command === 'download' && selectedFile) {
    const path = '/api/file/' + current.id + '/' + current.current.id + '/' + slot +
      (selectedFile.repair?.length ? '?adapted=1' : '');
    const result = await action('handoff', { id, slot });
    let copied = result.copied;
    if (!copied) {
      try {
        await navigator.clipboard.writeText(result.path);
        copied = true;
      } catch {
        // The path remains selectable if this browser disables clipboard access.
      }
    }
    const picker = state.os === 'macOS' ? '⌘ + ⇧ + G' : 'Alt + D';
    return showDialog(`<h2>${tr('TourBox-Import vorbereitet')}</h2>
      <p>${result.opened ? t('TourBox Console wurde geöffnet.') : t('Öffne TourBox Console.')}
      ${tr('Klicke über der Preset-Liste auf Importieren. Öffne im Dateidialog mit {keys} die Pfadeingabe und füge diesen Pfad ein. Verknüpfe danach das Preset mit {app}.',
        { keys: picker, app })}</p>
      <label>${copied ? t('Dateipfad kopiert') : t('Dateipfad')}<input readonly value="${h(result.path)}"></label>
      <div class="actions"><button type="button" class="secondary" data-action="close">${tr('Schließen')}</button>
      <a class="quiet" href="${h(path)}" download>${tr('Preset-Datei speichern')}</a></div>`);
  }
  if (command === 'guided' && selectedFile) {
    const action = t(state.starter[current.id]?.[button]?.label) || shortcut(selectedFile.bindings[button]);
    return showDialog(`<h2>${tr('{control} testen', { control: t(state.buttons[button] || button) })}</h2>
      <p>${tr('Öffne {app} mit dem importierten Preset und drücke die Taste.', { app })}
      ${tr('Erwartete Belegung')} · <strong>${h(action)}</strong></p>
      ${app === 'Blender' ? `<p>${tr('Teste im 3D-Viewport an einem Beispielobjekt. Für Mesh-Befehle wechsle in Edit Mode.')}</p>` : ''}
      <div class="actions"><button type="button" class="secondary" data-action="mark-failed">${tr('Hat nicht geklappt')}</button>
      <button type="button" class="primary" data-action="mark-works">${tr('Funktioniert')}</button></div>`);
  }
  if (command === 'check-photoshop') {
    if (busyAction) return;
    busyAction = 'photoshop';
    render();
    try {
      await action('check-photoshop', { id, slot });
      notify(t('Photoshop-Belegung geprüft.'));
    } finally {
      busyAction = '';
      await readState(false);
      render();
    }
    return;
  }
  if (command === 'test-brush') {
    const row = validBrushCheck(current)?.results.find(item => item.code === Number(target.dataset.code));
    if (!row) return;
    const control = row.control === 'knob' ? t('Drehe den Drehknopf in beide Richtungen.') :
      t('Halte die im Preset belegte Zusatztaste und drehe den Regler in beide Richtungen.');
    return showDialog(`<h2>${tr('{control} testen', { control: t(row.label) })}</h2>
      <p>${tr('Öffne in Photoshop eine Testleinwand und wähle einen runden Pinsel. Halte den Mauszeiger über die Leinwand.')}
      ${h(control)} ${tr(row.label === 'Pinselgröße' ? 'Prüfe, ob sich die Größe sichtbar verändert.' : 'Prüfe, ob sich die Härte sichtbar verändert.')}</p>
      <div class="actions"><button type="button" class="secondary" data-action="brush-failed" data-code="${row.code}">${tr('Keine Änderung')}</button>
      <button type="button" class="primary" data-action="brush-works" data-code="${row.code}">${tr('Funktioniert')}</button></div>`);
  }
  if (command === 'brush-failed' || command === 'brush-works') {
    await action('confirm-brush', { id, slot, code: Number(target.dataset.code), works: command === 'brush-works' });
    dialog.close();
    await readState(false);
    return render();
  }
  if (command === 'test') {
    if (busyAction) return;
    busyAction = 'test';
    render();
    try {
      const result = await action('test', { id, slot });
      notify(t('Blender {version} geprüft.', { version: result.version }));
    } finally {
      busyAction = '';
      await readState(false);
      render();
    }
    return;
  }
  if (command === 'scan') {
    await action('scan', {});
  } else if (command === 'refresh' || command === 'fetch') {
    const result = await action('refresh', command === 'fetch' ? { id } : {});
    notify(result.started ? t('Quellen werden geprüft.') : t('Keine weitere Prüfung gestartet.'));
  } else if (command === 'apply-update' || command === 'select-version') {
    await action('version', { id, version: target.dataset.version || current.latest.id });
    if (dialog.open) dialog.close();
    notify(t('Version ausgewählt. Die Datei ist bereit für TourBox Console.'));
  } else if (command === 'mark-failed' || command === 'mark-works') {
    await action('mark', { id, slot, button, works: command === 'mark-works' });
    dialog.close();
    notify(t('Testergebnis gespeichert.'));
  }
  await readState(false);
  render();
}

document.addEventListener('click', event => {
  const target = event.target.closest('[data-view],[data-app],[data-control],[data-action]');
  if (!target || !state) return;
  if (target.dataset.view) {
    event.preventDefault();
    navigate(target.dataset.view);
  } else if (target.dataset.app) {
    app = target.dataset.app;
    navigate('programs');
  } else if (target.dataset.control) {
    button = target.dataset.control;
    render();
    [...main.querySelectorAll('[data-control]')].find(node => node.dataset.control === button)?.focus({ preventScroll: true });
  } else {
    handleClick(target).catch(error => notify(error.message, true));
  }
});

search.addEventListener('input', () => {
  if (state) navigate('programs');
});
search.addEventListener('keydown', event => {
  if (event.key === 'Enter' && state && view === 'programs') {
    const first = profilesFor(app).find(profileMatches);
    if (first) select(first);
  }
});
document.addEventListener('keydown', event => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault();
    search.focus();
    search.select();
  }
});

document.addEventListener('change', async event => {
  const target = event.target;
  const type = target.dataset.change;
  if (!type) return;
  try {
    if (type === 'preset') return select(state.profiles.find(item => item.id === target.value));
    if (type === 'file') {
      slot = Number(target.value);
    } else if (type === 'follow') {
      await action('follow', { id: target.dataset.id, enabled: target.checked });
    } else {
      await action('settings', { [type]: type === 'auto' ? target.checked : target.value });
    }
    await readState(false);
    render();
  } catch (error) {
    notify(error.message, true);
  }
});

dialog.addEventListener('submit', async event => {
  event.preventDefault();
  const form = event.target;
  const submit = form.querySelector('[type=submit]');
  const fields = Object.fromEntries(new FormData(form));
  const message = form.querySelector('.error');
  submit.disabled = true;
  message.hidden = true;
  try {
    const result = form.dataset.form === 'local' ?
      await action('local', await fields.file.arrayBuffer(),
        { 'X-Filename': encodeURIComponent(fields.file.name), 'X-App': encodeURIComponent(fields.app) }) :
      await action('add', fields);
    dialog.close();
    await readState(false);
    select(state.profiles.find(item => item.id === result.id));
  } catch (error) {
    message.textContent = error.message;
    message.hidden = false;
  } finally {
    submit.disabled = false;
  }
});

dialog.addEventListener('close', render);
readState().catch(error => { main.textContent = error.message; });
setInterval(() => readState().catch(() => {}), 2500);
