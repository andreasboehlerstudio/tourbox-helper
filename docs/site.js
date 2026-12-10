'use strict';

const themeButton = document.querySelector('.theme-button');
const themeColor = document.querySelector('meta[name="theme-color"]');

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  const dark = theme === 'dark';
  const label = dark ? 'Helle Darstellung' : 'Dunkle Darstellung';
  themeButton.setAttribute('aria-label', label);
  themeButton.title = label;
  themeColor.content = dark ? '#101822' : '#f7f9fd';
}

try {
  if (localStorage.getItem('tourbox-site-theme') === 'light') applyTheme('light');
} catch {
  // The switch still works when storage is disabled.
}

themeButton.hidden = false;
themeButton.addEventListener('click', () => {
  const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  applyTheme(theme);
  try { localStorage.setItem('tourbox-site-theme', theme); } catch { /* Optional preference. */ }
});

const comparison = {
  de: ['QWERTZ', 'Photoshop-Mausgeste', 'Für Pinselgröße und Pinselhärte auf einer deutschen Tastatur.'],
  fr: ['AZERTY', 'Photoshop-Mausgeste', 'Die gleiche Anpassung funktioniert für erkannte englische Pinselbelegungen auf AZERTY.'],
  us: ['US QWERTY', 'Originalkürzel', 'Bei US QWERTY bleibt das englische Kürzelpaar wie im Originalpreset belegt.'],
};

document.querySelector('.layout-options').addEventListener('change', event => {
  const layout = comparison[event.target.value];
  if (!layout) return;
  document.querySelector('#demo-layout').textContent = layout[0];
  document.querySelector('#demo-result').textContent = layout[1];
  document.querySelector('#demo-note').textContent = layout[2];
});

const shots = [...document.querySelectorAll('[data-gallery]')];
const viewer = document.querySelector('.lightbox');
const shotLabels = {
  blender: 'Blender · Geräteansicht',
  library: 'Photoshop · Preset-Bibliothek',
  photoshop: 'Photoshop · Belegungsprüfung',
  settings: 'Sprache und Darstellung',
};
let slide = 0;
let trigger = null;

function showShot(index) {
  slide = (index + shots.length) % shots.length;
  const selected = shots[slide];
  const image = viewer.querySelector('.lightbox-image');
  image.src = selected.href;
  image.alt = selected.querySelector('img').alt;
  viewer.querySelector('#shot-title').textContent = shotLabels[selected.dataset.gallery];
  viewer.querySelector('.lightbox-position').textContent = (slide + 1) + ' / ' + shots.length;
}

if (typeof viewer.showModal === 'function') {
  shots.forEach((element, index) => {
    element.setAttribute('aria-haspopup', 'dialog');
    element.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      trigger = element;
      showShot(index);
      viewer.showModal();
      document.body.classList.add('viewer-open');
      viewer.querySelector('.close-gallery').focus();
    });
  });
  viewer.querySelectorAll('[data-step]').forEach(button => button.addEventListener('click', () =>
    showShot(slide + Number(button.dataset.step))));
  viewer.addEventListener('keydown', event => {
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      showShot(slide + (event.key === 'ArrowLeft' ? -1 : 1));
    }
  });
  viewer.addEventListener('close', () => {
    document.body.classList.remove('viewer-open');
    trigger?.focus();
  });
}
