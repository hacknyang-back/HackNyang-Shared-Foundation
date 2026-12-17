// Honest state on screen: how fresh a value is, why something is missing, what a change really did. Rules: docs/STABILITY.md.
import { usageState, THRESHOLDS, gauge } from './hn-gauge.js';
import { scope } from './hn-runtime.js';
import { L } from './hn-labels.js';
import { h, icon } from './hn-dom.js';

const DOT = { ok: 'ok', warn: 'warn', crit: 'err' };
export const stateWord = s => L(['ok', 'warn', 'crit'].includes(s) ? s : 'unknown');
const clockText = ms => new Date(ms).toLocaleTimeString();

/** Freshness label. It turns stale BY ITSELF when no new sample arrives; an old value is never shown as the current one.
 *    f.ok({ at, now, source })   at: when the value was measured, now: the same clock's present time (give both when they come from
 *                                a server, so a wrong clock on this computer does not matter). source 'cached' = remembered, says so.
 *    f.fail(reason)              the last good time stays visible, the reason goes to the tooltip and f.reason
 *  watch: an element that gets data-hn-stale="true" while its values are not current. */
export function freshness({ staleAfter = 10000, watch = null, onChange = null } = {}) {
  const word = h('span'), el = h('span.hn-fresh', { role: 'status' }, h('span.hn-dot'), word), s = scope();
  let state = 'loading', at = null, due = 0, timer = 0, source = 'live';
  const f = { el, reason: '', get state() { return state; }, get at() { return at; } };
  function paint(next) {
    const changed = next !== state; state = next;
    const text = next === 'loading' ? L('loading') : next === 'live' ? L('live') : next === 'cached' ? L('cached', { t: clockText(at) }) : at === null ? L('failed') : L('stale', { t: clockText(at) });
    if (word.textContent !== text) word.textContent = text;         // a live region must not repeat itself every 2 s
    el.dataset.state = next; el.title = f.reason;
    if (watch) watch.dataset.hnStale = String(next === 'stale' || next === 'error');
    if (changed) onChange?.(next);
  }
  const check = () => { if ((state === 'live' || state === 'cached') && Date.now() >= due) paint('stale'); };
  f.ok = ({ at: t = Date.now(), now = Date.now(), source: src = 'live' } = {}) => {
    at = t; source = src; f.reason = '';
    const left = staleAfter - (now - t);
    due = Date.now() + left; clearTimeout(timer);
    if (left <= 0) return paint('stale');
    timer = setTimeout(check, left + 5);
    paint(source === 'cached' ? 'cached' : 'live');
  };
  f.fail = (reason = '') => { clearTimeout(timer); f.reason = String(reason?.message || reason); paint(at === null ? 'error' : 'stale'); };
  f.loading = () => { if (at === null) paint('loading'); };
  f.destroy = () => s.destroy();
  s.on(document, 'visibilitychange', check);                        // timers of a hidden tab may be late
  s.add(() => clearTimeout(timer));
  paint('loading');
  return f;
}

const BLOCK = { loading: 'clock', empty: 'list', error: 'alert', denied: 'lock', unsupported: 'info' };
/** A place without content says which of the five it is. "Could not be read" must never look like "there is nothing". */
export function block(kind, { title, detail, action } = {}) {
  return h('div.hn-block', { 'data-kind': kind, role: kind === 'error' ? 'alert' : 'status', 'aria-busy': kind === 'loading' ? 'true' : null },
    icon(BLOCK[kind] || 'info'), h('b', title || L(kind)), detail ? h('p', String(detail)) : null, action ? h('button.hn-btn', { type: 'button', onclick: action.run }, action.label) : null);
}

// the result vocabulary of LAC's ActionResult
const RESULT = { success: ['ok', 'check', 'rSuccess'], unverified: ['warn', 'alert', 'rUnverified'], no_change: ['', 'info', 'rNoChange'], failed: ['err', 'alert', 'rFailed'], permission_required: ['perm', 'lock', 'rDenied'],
  confirmation_required: ['warn', 'alert', 'rConfirm'], invalid: ['warn', 'alert', 'rInvalid'], unsupported: ['', 'info', 'rUnsupported'] };
export const RESULT_STATUS = Object.keys(RESULT);
/** What a change did. 'success' needs `observed` (what was read back from the system AFTER the change); without it the notice says
 *  "ran, but not confirmed". A failure always states a reason. undo: only when the product really can take the change back. */
export function result({ status, title, reason, observed, undo }) {
  const st = status === 'success' && (observed === undefined || observed === null || observed === '') ? 'unverified' : RESULT[status] ? status : 'failed';
  const [tone, ic, key] = RESULT[st], bad = st === 'failed';
  return h('div.hn-result', { 'data-status': st, 'data-tone': tone || null, role: bad ? 'alert' : 'status' }, icon(ic),
    h('div', h('b', title ? `${title} — ${L(key)}` : L(key)), reason || bad ? h('p', reason || L('noReason')) : null, st === 'success' ? h('p', String(observed)) : null),
    undo ? h('button.hn-btn.sm', { type: 'button', onclick: undo.run }, undo.label || L('undo')) : null);
}

/** Summary numbers, drawn as ring tiles in Classic and as large numbers in Ember from the same data.
 *  defs: [{ id, label, kind: 'usage' | 'value', unit, href, thresholds }]
 *    usage = a share of a known total in %; its state comes from the one shared rule (75 / 90, or the product's thresholds)
 *    value = a count or rate; no percentage is invented, the product passes the state (or none)
 *  set(id, { value, judge, state, note, foot })   judge: the value to judge by, e.g. the 30 s average, while `value` is shown */
export function metrics(defs) {
  const parts = new Map();
  const el = h('div.hn-metrics', defs.map(d => {
    const usage = d.kind === 'usage', th = d.thresholds || THRESHOLDS;
    const state = h('div.state'), num = h('b.hn-m-num'), foot = h('div.foot'), ring = usage ? gauge({ label: d.label }) : null, bar = usage ? h('i') : null;
    const track = usage ? h('div.hn-track', { role: 'meter', 'aria-label': d.label, 'aria-valuemin': 0, 'aria-valuemax': 100 }, bar, h('u'), h('u')) : null;
    if (usage) [th.warn, th.crit].forEach((v, k) => { track.children[k + 1].style.left = `${v}%`; });
    const card = h(d.href ? 'a.hn-panel.hn-metric.hn-m' : 'div.hn-panel.hn-metric.hn-m', { href: d.href, 'data-kind': usage ? 'usage' : 'value', title: usage ? `${L('warn')} ≥ ${th.warn}% · ${L('crit')} ≥ ${th.crit}%` : null },
      h('div.main', h('div.label', d.label), state), ring, num, track, foot);
    parts.set(d.id, { d, th, usage, state, num, foot, ring, bar, track, card });
    return card;
  }));
  const api = { el, set(id, { value, judge = value, state, note = '', foot = '' } = {}) {
    const p = parts.get(id); if (!p) return;
    const has = p.usage ? Number.isFinite(value) : value !== undefined && value !== null && value !== '';
    const st = !has ? 'unknown' : state || (p.usage ? usageState(judge, p.th) : null);
    const text = !has ? '—' : typeof value === 'number' ? (p.usage ? String(Math.round(value)) : value.toLocaleString()) : String(value);
    if (st) p.card.dataset.state = st; else delete p.card.dataset.state;
    p.num.replaceChildren(text, ...(has && (p.usage || p.d.unit) ? [h('small', p.usage ? '%' : p.d.unit)] : []));
    p.state.replaceChildren(...(st ? [h('span.hn-dot', { class: DOT[st] }), h('b', stateWord(st))] : []), ...(note ? [h('small', note)] : []));
    p.foot.textContent = foot;
    if (p.usage) {
      const words = has ? `${text}% — ${stateWord(st)}` : stateWord(st);
      p.ring.set(has ? value : NaN, st, { text: has ? text : '—', valuetext: words });
      p.bar.style.width = `${has ? Math.min(100, Math.max(0, value)) : 0}%`;
      p.track.dataset.state = st; p.track.setAttribute('aria-valuetext', words);
      if (has) p.track.setAttribute('aria-valuenow', Math.round(value)); else p.track.removeAttribute('aria-valuenow');
    }
  } };
  defs.forEach(d => api.set(d.id));
  return api;
}

/** One sentence for the whole screen, from the checks behind it: [{ label, state: ok|warn|crit|unknown|perm, value, href }]
 *  A check that could not be read is not "normal". 'perm' (the product may not do something) is listed but is not a fault of the system. */
export function verdict() {
  const say = h('h2'), list = h('ul.hn-checks'), el = h('section.hn-panel.hn-verdict', say, list);
  return { el, set(checks) {
    const n = s => checks.filter(c => c.state === s).length, crit = n('crit'), warn = n('warn'), unknown = checks.filter(c => !['ok', 'warn', 'crit', 'perm'].includes(c.state)).length;
    el.dataset.state = crit ? 'crit' : warn ? 'warn' : unknown || !checks.length ? 'unknown' : 'ok';
    say.textContent = crit ? L('critical', { n: crit }) : warn ? L('need', { n: warn }) : unknown ? L('unread', { n: unknown }) : checks.length ? L('allOk') : L('noChecks');
    list.replaceChildren(...checks.map(c => h('li', h(c.href ? 'a.hn-check' : 'div.hn-check', { href: c.href, 'data-state': c.state }, icon(c.state === 'ok' ? 'check' : c.state === 'perm' ? 'lock' : c.state === 'warn' || c.state === 'crit' ? 'alert' : 'info', 'sm'),
      h('span', c.label), h('b', [c.value, c.state === 'ok' || c.state === 'perm' ? null : stateWord(c.state)].filter(v => v !== undefined && v !== null && v !== '').join(' · '))))));
  } };
}

/** The place where pages appear. show(render): the page before it is ended first, a page that finishes late is dropped, an error is
 *  shown with its reason. render(container, scope) may return a clean-up function. → true when this page is the one on screen */
export function outlet(el) {
  let seq = 0, current = null;
  return {
    async show(render) {
      const my = ++seq, s = scope(), box = h('div.hn-page');
      current?.destroy(); current = s;
      el.replaceChildren(block('loading'));
      try {
        s.add(await render(box, s));
        if (my !== seq) return false;
        el.replaceChildren(box); el.scrollTop = 0;
        return true;
      } catch (e) {
        s.destroy();
        if (my !== seq) return false;
        console.error(e);
        el.replaceChildren(block('error', { detail: e?.message || e }));
        return false;
      }
    },
    destroy() { seq++; current?.destroy(); current = null; el.replaceChildren(); },
  };
}
