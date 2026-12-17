// Small DOM helpers. Text always becomes a text node: nothing here parses HTML, so a name coming from data cannot inject markup.
/** h('button.hn-btn.primary', { onclick, title }, icon('check'), 'Save') */
export function h(tag, props, ...children) {
  if (props instanceof Node || Array.isArray(props) || typeof props !== 'object') { children.unshift(props); props = null; }
  const [name, ...cls] = tag.split('.'), el = document.createElement(name || 'div');
  if (cls.length) el.className = cls.join(' ');
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2).toLowerCase(), v);
    else if (k === 'class') el.className = `${el.className} ${v}`.trim();
    else el.setAttribute(k, v === true ? '' : v);
  }
  el.append(...children.flat(Infinity).filter(c => c !== undefined && c !== null && c !== false));
  return el;
}

// Drawn for this package on a 24 grid: path data only. Products add their own with registerIcons().
const ICONS = {
  menu: ['M4 7h16M4 12h16M4 17h16'], search: ['M4 10.5a6.5 6.5 0 1 0 13 0a6.5 6.5 0 1 0-13 0', 'M15.5 15.5 20 20'], close: ['M6 6l12 12M18 6 6 18'],
  sun: ['M8 12a4 4 0 1 0 8 0a4 4 0 1 0-8 0', 'M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4'], moon: ['M19.5 14.5A8 8 0 0 1 9.5 4.5a8 8 0 1 0 10 10z'],
  look: ['M4 5h16v14H4z', 'M9 5v14M9 11h11'], logout: ['M10 4H5v16h5', 'M10 12h10M16.5 8.5 20 12l-3.5 3.5'], check: ['M5 12.5 10 17.5 19 7'], alert: ['M12 4 3 19.5h18z', 'M12 10v4.5M12 17v.1'],
  info: ['M4 12a8 8 0 1 0 16 0a8 8 0 1 0-16 0', 'M12 11v5M12 8v.1'], lock: ['M6 11h12v9H6z', 'M8.5 11V8a3.5 3.5 0 0 1 7 0v3'], clock: ['M4 12a8 8 0 1 0 16 0a8 8 0 1 0-16 0', 'M12 7.5V12l3 2'], refresh: ['M19 12a7 7 0 1 1-2.2-5.1', 'M19.5 3.5v4h-4'],
  home: ['M4 11 12 4l8 7', 'M6.5 9.5V20h11V9.5'], list: ['M9 6.5h11M9 12h11M9 17.5h11M4.5 6.5h.1M4.5 12h.1M4.5 17.5h.1'], chart: ['M4 4v16h16', 'M8 15l3.5-4.5 3 2.5L19 7'], server: ['M4 4.5h16v6H4zM4 13.5h16v6H4z', 'M7.5 7.5h.1M7.5 16.5h.1'],
  data: ['M5 6.5c0-1.7 3.1-3 7-3s7 1.3 7 3-3.1 3-7 3-7-1.3-7-3z', 'M5 6.5v11c0 1.7 3.1 3 7 3s7-1.3 7-3v-11M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3'], shield: ['M12 3.5 5 6v5.5c0 4.4 3 7.6 7 9 4-1.4 7-4.6 7-9V6z'], user: ['M8 8a4 4 0 1 0 8 0a4 4 0 1 0-8 0', 'M4.5 20c.6-4 3.6-6 7.5-6s6.9 2 7.5 6'],
  terminal: ['M3.5 5h17v14h-17z', 'M7 9.5l3 2.5-3 2.5M12.5 15H17'], settings: ['M4 8h9M17 8h3M4 16h3M11 16h9', 'M13 8a2 2 0 1 0 4 0a2 2 0 1 0-4 0M7 16a2 2 0 1 0 4 0a2 2 0 1 0-4 0'], ticket: ['M4 6.5h16v4a1.5 1.5 0 0 0 0 3v4H4v-4a1.5 1.5 0 0 0 0-3z', 'M14 7v10'], box: ['M4 7.5 12 3.5l8 4v9l-8 4-8-4z', 'M4 7.5l8 4 8-4M12 11.5v9'],
};
/** { name: ['path data', …] } — path data only (24×24, stroked), no markup */
export function registerIcons(map) { for (const [k, v] of Object.entries(map)) ICONS[k] = Array.isArray(v) ? v : [v]; }
export const hasIcon = name => Object.hasOwn(ICONS, name);
/** name of a registered icon, or a function returning an element (an icon library of the product) */
export function icon(name, cls = '') {
  if (typeof name === 'function') return name();
  const NS = 'http://www.w3.org/2000/svg', s = document.createElementNS(NS, 'svg');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('class', `hn-i ${cls}`.trim()); s.setAttribute('aria-hidden', 'true');
  for (const d of hasIcon(name) ? ICONS[name] : ICONS.info) { const p = document.createElementNS(NS, 'path'); p.setAttribute('d', d); s.append(p); }
  return s;
}
