// The frame around every page. The product describes its brand, menu, target and actions (docs/ADAPTER.md); this file knows none of them.
// One DOM serves Ember and Classic: switching is CSS, so <main> and everything in it is never rebuilt or moved.
//   Classic  labelled sidebar, path in the top bar            Ember  capsule icon rail with fly-outs, sub-menu pills in the top bar
// Origin: LAC v1.2.1 js/shell.js (which rebuilds the frame per design).
import { h, icon, hasIcon } from './hn-dom.js';
import { L } from './hn-labels.js';
import { scope } from './hn-runtime.js';
import { getDesign, getDesigns, setDesign, getTheme, setTheme } from './hn-look.js';

const keep = (where, k, v) => { try { const store = window[where]; if (v === undefined) return JSON.parse(store.getItem(k)); store.setItem(k, JSON.stringify(v)); } catch { /* blocked or broken: no memory */ } return null; };
const unsafe = href => /^\s*(javascript|data|vbscript):/i.test(href || '');

/** Problems of an adapter as a list of sentences ([] = fine). Run it in the product's tests. */
export function validateAdapter(cfg) {
  const bad = [], ids = new Set(), one = (it, where) => {
    if (!it.id || !it.label) bad.push(`${where}: id and label are required`);
    if (ids.has(it.id)) bad.push(`${where}: id "${it.id}" is used twice`); ids.add(it.id);
    if (!it.href && !it.disabled) bad.push(`${where} "${it.id}": href is missing`);
    if (unsafe(it.href)) bad.push(`${where} "${it.id}": href scheme is not allowed`);
    if (typeof it.icon === 'string' && !hasIcon(it.icon)) bad.push(`${where} "${it.id}": icon "${it.icon}" is not registered`);
  };
  if (!cfg?.brand?.name) bad.push('brand.name is required (the official product name)');
  if (cfg?.brand?.mascot && (!cfg.brand.mascot.src || !cfg.brand.mascot.alt)) bad.push('brand.mascot needs src and alt');
  if (!Array.isArray(cfg?.nav) || !cfg.nav.length) bad.push('nav needs at least one entry');
  (cfg?.nav || []).forEach((sec, i) => {
    if (!sec.icon) bad.push(`nav[${i}] "${sec.id}": icon is required (the Ember rail shows only the icon)`);
    else if (typeof sec.icon === 'string' && !hasIcon(sec.icon)) bad.push(`nav[${i}] "${sec.id}": icon "${sec.icon}" is not registered`);
    if (sec.items) { if (!sec.id || !sec.label) bad.push(`nav[${i}]: id and label are required`); sec.items.forEach(it => one(it, `nav[${i}]`)); } else one(sec, `nav[${i}]`);
  });
  return bad;
}

/** createShell(mount, adapter) → { el, main, setActive, setNav, setBadge, setTarget, setStatus, setUser, setImmersive, destroy } */
export function createShell(mount, cfg) {
  const s = scope(), prefix = cfg.storagePrefix || 'hn', can = cfg.can || (() => true);
  const phone = matchMedia('(max-width: 860px)');
  let sections = [], active = null, badges = new Map(), pillsOf = null;

  // ── fixed parts
  const b = cfg.brand, mascot = b.mascot ? h('img.hn-mascot', { src: b.mascot.src, alt: b.mascot.alt, width: 36, height: 36, draggable: 'false' }) : h('span.hn-mascot.placeholder', { 'aria-hidden': 'true' });
  const brand = h(b.href ? 'a.hn-brand' : 'div.hn-brand', { href: b.href, title: [b.family, b.name].filter(Boolean).join(' ') }, mascot, h('span.hn-wordmark', b.family ? h('span', b.family) : null, h('b', b.name)));
  const searchButton = () => cfg.search ? h('button.hn-search', { type: 'button', onclick: () => cfg.search.onOpen() }, icon('search', 'sm'), h('span', cfg.search.label || L('search')), cfg.search.shortcut ? h('span.hn-kbd', `Ctrl ${cfg.search.shortcut.toUpperCase()}`) : null) : null;
  const navEl = h('nav.hn-nav', { 'aria-label': L('menu') }), pills = h('nav.hn-pills'), crumb = h('div.hn-crumb');
  const card = h('div'), chip = h('div'), foot = h('div.hn-side-foot'), status = h('footer.hn-statusbar'), tools = h('div.hn-tools');
  const menuBtn = h('button.hn-btn.ghost.icon.hn-menu-btn', { type: 'button', title: L('openMenu'), 'aria-label': L('openMenu'), onclick: toggleMenu }, icon('menu'));
  const main = cfg.main || h('main'), given = { cls: main.className, parent: main.parentNode, next: main.nextSibling, tabindex: main.getAttribute('tabindex') };
  main.classList.add('hn-main'); if (!main.id) main.id = 'hn-main'; main.tabIndex = -1;
  const side = h('aside.hn-side', { id: `${main.id}-menu`, 'aria-label': L('menu') }, brand, card, searchButton(), navEl, foot);
  const actions = h('div.hn-actions', (cfg.actions || []).map(a => a instanceof Node ? a : h('button.hn-btn', { type: 'button', class: a.primary ? 'primary' : '', title: a.label, onclick: a.run }, a.icon ? icon(a.icon, 'sm') : null, h('span.lbl', a.label))));
  const frame = h('div.hn-frame', h('header.hn-topbar', menuBtn, chip, crumb, pills, h('span.spacer'), searchButton(), actions, tools), main, status);
  const el = h('div.hn-shell.hn', { 'data-hn-shell': '' },
    h('a.hn-skip', { href: `#${main.id}`, onclick: e => { e.preventDefault(); main.focus(); } }, L('skip')), side, frame, h('div.hn-backdrop', { onclick: () => drawer(false) }));
  menuBtn.setAttribute('aria-controls', side.id);

  // ── menu
  const visible = it => it.permission === undefined || can(it.permission, it);
  const label = (it, cls = 'lbl') => h(`span.${cls}`, it.label);
  const shown = (id, small) => { const v = badges.get(id) ?? ''; return small && v > 99 ? '99+' : v; };       // the rail has room for two digits
  const count = (id, small) => h('span.hn-count', { 'data-count': id }, shown(id, small));
  function link(it, withIcon = true) {
    const off = it.disabled || unsafe(it.href);
    return h('a', { href: off ? null : it.href, 'data-id': it.id, 'aria-disabled': off ? 'true' : null, title: typeof it.disabled === 'string' ? `${it.label} — ${it.disabled}` : it.label },
      withIcon ? icon(it.icon || 'list') : null, label(it), count(it.id));
  }
  function setNav(nav) {
    const focused = navEl.contains(document.activeElement) ? document.activeElement.dataset : null;
    sections = nav.map(x => x.items ? { ...x, items: x.items.filter(visible) } : { id: `s-${x.id}`, label: x.label, icon: x.icon, single: true, items: visible(x) ? [x] : [] }).filter(x => x.items.length);
    navEl.replaceChildren(...sections.map(sec => {
      const rail = h('a.hn-rail', { href: sec.items.find(i => !i.disabled)?.href, 'data-rail': sec.id, title: null }, icon(sec.icon || 'list'), label(sec, 'hn-sr'), sec.items.length === 1 ? count(sec.items[0].id, true) : null);
      return h('div.hn-nsec', { 'data-sec': sec.id, class: sec.single ? 'single' : '' }, sec.single ? null : h('div.hn-nav-label', sec.label), rail,
        h('div.hn-nsec-l', { role: 'group', 'aria-label': sec.label }, h('div.hn-nsec-t', sec.label), sec.items.map(it => link(it))));
    }));
    pillsOf = null; paintActive();
    if (focused) (focused.id ? navEl.querySelector(`a[data-id="${CSS.escape(focused.id)}"]`) : focused.rail ? navEl.querySelector(`a[data-rail="${CSS.escape(focused.rail)}"]`) : null)?.focus();
  }
  function paintActive() {
    const sec = sections.find(x => x.items.some(i => i.id === active)), item = sec?.items.find(i => i.id === active);
    const mark = box => box.querySelectorAll('a[data-id]').forEach(a => { if (a.dataset.id === active) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
    navEl.querySelectorAll('.hn-nsec').forEach(n => { const on = n.dataset.sec === sec?.id; n.classList.toggle('current', on); const r = n.querySelector('.hn-rail'); if (on) r.setAttribute('aria-current', 'true'); else r.removeAttribute('aria-current'); });
    if (pillsOf !== (sec?.id ?? '')) {            // the pills are rebuilt only when the section changes
      pillsOf = sec?.id ?? '';
      pills.replaceChildren(...(sec && sec.items.length > 1 ? sec.items.map(i => link(i, false)) : []));
      pills.setAttribute('aria-label', L('pages', { s: sec?.label || '' }));
      pills.hidden = !pills.children.length;
    }
    mark(navEl); mark(pills);
    crumb.replaceChildren(...(item ? [...(sec.single ? [] : [h('span.sec', `${sec.label} /`)]), h('b', item.label)] : []));
    if (sec) { const last = keep('sessionStorage', `${prefix}.nav.last`) || {}; if (last[sec.id] !== active) keep('sessionStorage', `${prefix}.nav.last`, { ...last, [sec.id]: active }); }
    const on = pills.querySelector('[aria-current]'); if (on && pills.clientWidth) pills.scrollLeft = Math.max(0, on.offsetLeft - pills.offsetLeft - 40);
    const row = navEl.querySelector('.hn-nsec.current a[data-id][aria-current]');       // keep the open page visible in a long menu, without scrolling the page
    if (row?.offsetParent && getComputedStyle(row.parentNode).position !== 'fixed') { const r = row.getBoundingClientRect(), n = navEl.getBoundingClientRect(); if (r.top < n.top || r.bottom > n.bottom) navEl.scrollTop += r.top - n.top - n.height / 2; }
  }
  function setActive(id) { active = id ?? null; paintActive(); }
  function setBadge(id, value) {
    if (value === undefined || value === null || value === 0) badges.delete(id); else badges.set(id, String(value));
    el.querySelectorAll(`[data-count="${CSS.escape(id)}"]`).forEach(c => { c.textContent = shown(id, !!c.closest('.hn-rail')); });
  }
  // the rail icon opens the page of its section that was used last
  s.on(navEl, 'click', e => {
    const rail = e.target.closest('.hn-rail');
    if (rail) { const sec = sections.find(x => x.id === rail.dataset.rail), it = sec?.items.find(i => i.id === (keep('sessionStorage', `${prefix}.nav.last`) || {})[sec.id] && !i.disabled); if (it && !unsafe(it.href)) rail.setAttribute('href', it.href); }
    if (e.target.closest('a[href]')) { fly(null); drawer(false); }
  });

  // ── Ember fly-outs: pointer or keyboard, Escape closes, never outside the window
  let open = null, closing = 0;
  const railMode = () => getDesign() === 'ember' && !phone.matches;
  function fly(sec) {
    clearTimeout(closing);
    if (open === sec) return;
    open?.classList.remove('open'); open = sec;
    if (!sec) return;
    const list = sec.querySelector('.hn-nsec-l'), r = sec.getBoundingClientRect(), hgt = list.offsetHeight;
    list.style.setProperty('--y', `${Math.round(Math.max(8, Math.min(r.top + r.height / 2 - hgt / 2, innerHeight - hgt - 8)))}px`);
    sec.classList.add('open');
  }
  s.on(navEl, 'pointerover', e => { if (e.pointerType !== 'touch' && railMode()) { const n = e.target.closest('.hn-nsec'); if (n) fly(n); } });
  s.on(navEl, 'pointerout', e => { if (open && !open.contains(e.relatedTarget)) { clearTimeout(closing); closing = setTimeout(() => { if (!open?.contains(document.activeElement)) fly(null); }, 140); } });
  s.on(navEl, 'focusin', e => { if (railMode() && e.target.matches(':focus-visible')) fly(e.target.closest('.hn-nsec')); });
  s.on(navEl, 'focusout', e => { if (!navEl.contains(e.relatedTarget)) fly(null); });
  s.on(navEl, 'scroll', () => fly(null));
  s.add(() => clearTimeout(closing));
  // arrow keys: between icons on the rail, between pages elsewhere; → enters the fly-out, ← returns to its icon
  s.on(navEl, 'keydown', e => {
    const a = e.target.closest('a'); if (!a) return;
    const sec = a.closest('.hn-nsec'), step = { ArrowDown: 1, ArrowUp: -1 }[e.key], rail = a.classList.contains('hn-rail');
    let to = null;
    if (step) { const all = [...(railMode() ? (rail ? navEl.querySelectorAll('.hn-rail') : sec.querySelectorAll('.hn-nsec-l a')) : navEl.querySelectorAll('.hn-nsec-l a'))]; to = all[(all.indexOf(a) + step + all.length) % all.length]; }
    else if (railMode() && e.key === 'ArrowRight' && rail) to = sec.querySelector('.hn-nsec-l a');
    else if (railMode() && e.key === 'ArrowLeft' && !rail) to = sec.querySelector('.hn-rail');
    if (to) { e.preventDefault(); if (railMode() && rail && e.key === 'ArrowRight') fly(sec); to.focus(); }
  });

  // ── drawer (phone) and folded menu (Classic)
  function drawer(on) {
    if (el.classList.contains('nav-open') === on) return;
    el.classList.toggle('nav-open', on); menuBtn.setAttribute('aria-expanded', String(on)); frame.inert = on;
    if (on) (navEl.querySelector('.hn-nsec-l a[aria-current]') || navEl.querySelector('.hn-nsec-l a'))?.focus();
    else if (side.contains(document.activeElement)) menuBtn.focus();
  }
  function toggleMenu() {
    if (phone.matches) return drawer(!el.classList.contains('nav-open'));
    const folded = el.classList.toggle('folded'); keep('localStorage', `${prefix}.nav`, folded ? 'rail' : 'full'); menuBtn.setAttribute('aria-expanded', String(!folded));
  }
  el.classList.toggle('folded', keep('localStorage', `${prefix}.nav`) === 'rail');
  const expanded = () => menuBtn.setAttribute('aria-expanded', String(phone.matches ? el.classList.contains('nav-open') : !el.classList.contains('folded')));
  s.on(phone, 'change', () => { drawer(false); fly(null); expanded(); });
  s.on(window, 'hn:design', () => { fly(null); paintActive(); });

  // ── look picker: the four modes
  let pop = null;
  const lookBtn = h('button.hn-btn.ghost.icon', { type: 'button', title: L('look'), 'aria-label': L('look'), 'aria-haspopup': 'dialog', 'aria-expanded': 'false', onclick: () => (pop ? closeLook(true) : openLook()) }, icon('look'));
  const themeBtn = h('button.hn-btn.ghost.icon', { type: 'button', onclick: () => setTheme(getTheme() === 'dark' ? 'light' : 'dark') });
  const paintTheme = () => { const dark = getTheme() === 'dark', tip = L(dark ? 'toLight' : 'toDark'); themeBtn.title = tip; themeBtn.setAttribute('aria-label', tip); themeBtn.replaceChildren(icon(dark ? 'sun' : 'moon')); pop?.paint(); };
  function closeLook(focus) { if (!pop) return; pop.el.remove(); pop.s.destroy(); pop = null; lookBtn.setAttribute('aria-expanded', 'false'); if (focus) lookBtn.focus(); }
  function openLook() {
    const ps = scope(), press = (n, on) => n.setAttribute('aria-pressed', String(on));
    const designs = getDesigns().map(d => h('button.hn-look', { type: 'button', 'data-look': d, onclick: () => setDesign(d) }, h(`span.hn-thumb.${d}`, { 'aria-hidden': 'true' }, h('i'), h('i'), h('i')), h('span', h('b', L(d)), h('small', L(`${d}Note`)))));
    const themes = ['light', 'dark'].map(t => h('button', { type: 'button', 'data-look': t, onclick: () => setTheme(t) }, L(t)));
    const box = h('div.hn-pop', { role: 'dialog', 'aria-label': L('look') }, h('div.hn-pop-h', h('b', L('look')), h('button.hn-btn.ghost.icon.sm', { type: 'button', 'aria-label': L('close'), onclick: () => closeLook(true) }, icon('close', 'sm'))),
      designs.length > 1 ? designs : null, h('div.hn-pop-r', h('span', L('brightness')), h('div.hn-seg', themes)));
    pop = { el: box, s: ps, paint() { designs.forEach(n => press(n, n.dataset.look === getDesign())); themes.forEach(n => press(n, n.dataset.look === getTheme())); } };
    const r = lookBtn.getBoundingClientRect(); box.style.right = `${Math.max(8, innerWidth - r.right)}px`; box.style.top = `${r.bottom + 8}px`;
    ps.on(document, 'pointerdown', e => { if (!box.contains(e.target) && !lookBtn.contains(e.target)) closeLook(false); });
    pop.paint(); el.append(box); lookBtn.setAttribute('aria-expanded', 'true');
    box.querySelector('[aria-pressed="true"]')?.focus({ preventScroll: true });
  }
  s.on(window, 'hn:theme', paintTheme); s.add(() => closeLook(false));
  tools.append(...(cfg.lookPicker === false ? [] : [themeBtn, lookBtn])); paintTheme();

  // ── keys: only what the shell itself opened, and the search shortcut the product asked for. Never inside data-hn-keys="own" (terminals, editors)
  s.on(document, 'keydown', e => {
    const own = e.target.closest?.('[data-hn-keys="own"]');
    if (e.key === 'Escape') { if (pop) { e.stopPropagation(); closeLook(true); } else if (el.classList.contains('nav-open')) drawer(false); else if (open && !own) { open.querySelector('.hn-rail')?.focus(); fly(null); } return; }
    if (cfg.search?.shortcut && !own && !e.defaultPrevented && (e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.key.toLowerCase() === cfg.search.shortcut.toLowerCase()) { e.preventDefault(); cfg.search.onOpen(); }
  });

  // ── parts the product updates
  /** What this screen reads and changes: { name, note, state, icon, onOpen } or null. Always visible in the top bar. */
  function setTarget(t) {
    const tip = t ? L('target', { n: t.name }) : '', make = (tag, ...kids) => h(`${t.onOpen ? 'button' : 'div'}.${tag}`, { type: t.onOpen ? 'button' : null, title: tip, 'aria-label': t.onOpen ? tip : null, 'data-state': t.state, onclick: t.onOpen }, ...kids);
    card.replaceChildren(...(t ? [make('hn-server-card', h('span.ic', icon(t.icon || 'server', 'sm')), h('span', h('b', t.name), t.note ? h('small', t.note) : null))] : []));
    chip.replaceChildren(...(t ? [make('hn-target', h('b', t.name), t.note ? h('span', t.note) : null)] : []));
  }
  function setUser(u) {
    foot.hidden = !u;
    foot.replaceChildren(...(u ? [h('span.hn-avatar', { 'aria-hidden': 'true' }, [...u.name][0].toUpperCase()), h('span.who', { title: u.name }, u.name), u.onLogout ? h('button.hn-btn.ghost.icon.sm', { type: 'button', title: L('logout'), 'aria-label': L('logout'), onclick: u.onLogout }, icon('logout', 'sm')) : null].filter(Boolean) : []));
  }
  function setStatus(...nodes) { const list = nodes.flat().filter(n => n !== null && n !== undefined); status.replaceChildren(...list); status.hidden = !list.length; el.classList.toggle('no-status', !list.length); }
  function setImmersive(on) { drawer(false); fly(null); closeLook(false); el.dataset.immersive = String(!!on); }

  // ── which page: hash, path or told by the product
  function fromAddress() {
    const here = cfg.routing === 'path' ? location.pathname : location.hash.split('?')[0], all = sections.flatMap(x => x.items).filter(i => i.href && !i.disabled);
    const path = i => (cfg.routing === 'path' ? new URL(i.href, location.href).pathname : i.href.split('?')[0]);
    const hit = all.filter(i => here === path(i) || here.startsWith(`${path(i).replace(/\/$/, '')}/`)).sort((x, y) => path(y).length - path(x).length)[0];
    if (hit || cfg.routing === 'hash') setActive(hit?.id);
    cfg.onRoute?.(hit || null);
  }

  for (const p of validateAdapter(cfg)) console.warn(`[hn-shell] ${p}`);
  active = cfg.active ?? null;
  setTarget(cfg.target); setUser(cfg.user); setStatus(cfg.status); setNav(cfg.nav || []);
  mount.replaceChildren(el); expanded(); paintActive();
  const shell = { el, main, setActive, setNav, setBadge, setTarget, setStatus, setUser, setImmersive,
    destroy() {        // a <main> that the product brought goes back where it was
      s.destroy(); el.remove(); main.classList.remove('hn-main');
      if (cfg.main) { if (given.tabindex === null) main.removeAttribute('tabindex'); given.parent?.insertBefore(main, given.next?.parentNode === given.parent ? given.next : null); }
    } };
  if (cfg.routing === 'hash') s.on(window, 'hashchange', fromAddress);
  if (cfg.routing === 'hash' || cfg.routing === 'path') queueMicrotask(() => { if (!s.destroyed) fromAddress(); });     // after the caller has the shell in hand
  return shell;
}
