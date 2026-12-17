// Layout and brightness, stored and applied in one place. Two independent choices make the four modes:
//   layout      <html data-design="ember|classic">      key hn.design
//   brightness  <html data-theme="light|dark">          key hn.theme     (no choice: the OS setting, followed live)
// Events on window: 'hn:theme' after every change (charts redraw), 'hn:design' before it when the layout changed.
// Origin: LAC v1.2.1 js/theme.js + HADS 1.0.0 js/hn-theme.js (the HNTheme API and its key keep working, see HNTheme below).
export const DESIGNS = ['ember', 'classic'];
export const THEMES = ['light', 'dark'];
// A stored layout that is not part of the standard any more. It is read as its replacement and the stored value is left
// alone until the user chooses again, so going back to an older product version still finds the old choice.
export const RETIRED = { orbit: 'classic' };

const look = { themeKey: 'hn.theme', designKey: 'hn.design', designs: DESIGNS, design: 'ember', managed: false, wired: false, labels: null };
const memory = new Map();          // private mode / blocked storage: the choice still works for this page
const read = k => { try { const v = localStorage.getItem(k); if (v !== null) return v; } catch { /* blocked */ } return memory.get(k) ?? null; };
const write = (k, v) => { memory.set(k, v); try { localStorage.setItem(k, v); memory.delete(k); } catch { /* blocked */ } };
const osDark = () => typeof matchMedia === 'function' && matchMedia('(prefers-color-scheme: dark)').matches;
const root = () => document.documentElement;

export const getTheme = () => { const v = read(look.themeKey); return THEMES.includes(v) ? v : osDark() ? 'dark' : 'light'; };
export function getDesign() {
  if (!look.managed) return root().dataset.design === 'ember' ? 'ember' : 'classic';
  const v = read(look.designKey), known = RETIRED[v] || v;
  return look.designs.includes(known) ? known : look.designs.includes(look.design) ? look.design : look.designs[0];
}
export const getDesigns = () => [...look.designs];

function paintButtons() {
  const next = root().dataset.theme === 'dark' ? 'light' : 'dark', tip = look.labels?.[next] || (next === 'dark' ? 'Switch to dark mode' : 'Switch to light mode');
  document.querySelectorAll('[data-hn-theme-toggle]').forEach(b => { b.title = tip; b.setAttribute('aria-label', tip); });
}
function apply(theme = getTheme()) {
  const design = getDesign(), changed = look.managed && root().dataset.design !== design;
  root().dataset.theme = theme;
  if (look.managed) root().dataset.design = design;
  paintButtons();
  if (changed) window.dispatchEvent(new Event('hn:design'));
  window.dispatchEvent(new Event('hn:theme'));
}
function wire() {
  if (look.wired) return;
  look.wired = true;
  document.addEventListener('click', e => { if (e.target.closest?.('[data-hn-theme-toggle]')) toggleTheme(); });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', paintButtons, { once: true });
  matchMedia?.('(prefers-color-scheme: dark)').addEventListener?.('change', () => { if (!THEMES.includes(read(look.themeKey))) apply(); });
  window.addEventListener('storage', e => { if (e.key === look.themeKey || (look.managed && e.key === look.designKey)) apply(); });   // another tab of the same product
}
/** Call once, as early as possible (in <head>: no flash of the wrong mode).
 *  prefix: storage key prefix, use one per product when products share an origin · themeKey/designKey: exact keys of an existing product
 *  designs: layouts this product offers (subset of DESIGNS) · design: the one for a browser without a choice · labels: {dark, light} of the toggle */
export function initLook({ prefix, themeKey, designKey, designs, design, labels } = {}) {
  if (prefix) { look.themeKey = `${prefix}.theme`; look.designKey = `${prefix}.design`; }
  if (themeKey) look.themeKey = themeKey;
  if (designKey) look.designKey = designKey;
  if (designs) { const ok = designs.filter(d => DESIGNS.includes(d)); if (ok.length) look.designs = ok; }
  if (design) look.design = design;
  if (labels) look.labels = labels;
  look.managed = true;
  wire(); apply();
}
export function setTheme(v, { store = true } = {}) {
  if (!THEMES.includes(v)) return;
  if (store) write(look.themeKey, v);
  apply(v);
}
export const toggleTheme = () => setTheme(root().dataset.theme === 'dark' ? 'light' : 'dark');
export function setDesign(v) {
  if (!look.managed || !look.designs.includes(v)) return;
  const same = v === getDesign() && read(look.designKey) === v;
  if (same) return;
  write(look.designKey, v);
  apply();
}
/** The HADS 1.0.0 API. A page that only uses this keeps the Classic look: no data-design is ever set. */
export const HNTheme = {
  current: () => (root().dataset.theme === 'dark' ? 'dark' : 'light'),
  set: (theme, store) => setTheme(theme, { store: store !== false }),
  toggle: toggleTheme,
  init(o = {}) { if (o.key) look.themeKey = o.key; if (o.labels) look.labels = o.labels; wire(); apply(); },
};
