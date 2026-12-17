// Doing less: timers that stop with the tab, requests that are made once, pages that leave nothing behind, start-up marks.
// No product code, no URLs, no caching: what may be remembered, and for how long, is a decision of each product (docs/PERFORMANCE.md).

/** A timer that runs only while the tab is shown. → stop()
 *  A hidden tab asks nothing; when it is shown again fn runs at once, so the screen is current before the next tick.
 *  If fn returns a promise, ticks are skipped until it settles (a slow server is never asked twice at the same time), but not longer
 *  than stuckAfter. onShow: what to run on return (default fn, false = nothing). Origin: LAC v1.2.1 js/visible.js. */
export function every(ms, fn, { onShow = fn, stuckAfter = Math.max(30000, ms * 5) } = {}) {
  let id = null, run = 0, busySince = 0, stopped = false;
  const call = f => {
    const my = ++run, r = f();
    if (r && typeof r.then === 'function') { busySince = Date.now(); const free = () => { if (my === run) busySince = 0; }; r.then(free, free); } else busySince = 0;
  };
  const tick = () => { if (!busySince || Date.now() - busySince > stuckAfter) call(fn); };
  const start = () => { if (id === null && !stopped) id = setInterval(tick, ms); };
  const halt = () => { if (id !== null) { clearInterval(id); id = null; } };
  const changed = () => { if (document.hidden) halt(); else { if (onShow) call(onShow); start(); } };
  document.addEventListener('visibilitychange', changed);
  if (!document.hidden) start();
  return () => { stopped = true; halt(); document.removeEventListener('visibilitychange', changed); };
}

/** Same question asked twice at the same moment → one request. Nothing is kept after the answer.
 *  READS ONLY, and the key must name everything the answer depends on (target, user, parameters).
 *  share.drop(key?) after a change: a read that started before the change must not answer a question asked after it. */
export function createShare() {
  const flying = new Map();
  const share = (key, fn) => {
    if (flying.has(key)) return flying.get(key);
    const p = Promise.resolve().then(fn).finally(() => { if (flying.get(key) === p) flying.delete(key); });
    flying.set(key, p);
    return p;
  };
  share.drop = key => { if (key === undefined) flying.clear(); else flying.delete(key); };
  return share;
}

/** Only the newest question counts. run(fn) → { current, value }; current is false when a newer run (or cancel()) overtook it,
 *  so the answer for server A is never painted under the name of server B. */
export function latest() {
  let n = 0;
  return {
    async run(fn) {
      const my = ++n;
      try { const value = await fn(); return { current: my === n, value }; }
      catch (e) { if (my !== n) return { current: false }; throw e; }
    },
    cancel() { n++; },
  };
}

/** Everything a page or widget starts, ended by one call. Adding to a destroyed scope cleans up at once. */
export function scope() {
  const undo = []; let ac = null, dead = false;
  const s = {
    get destroyed() { return dead; },
    get signal() { if (!ac) { ac = new AbortController(); if (dead) ac.abort(); } return ac.signal; },      // for fetch(url, { signal })
    add(fn) { if (typeof fn === 'function') { if (dead) fn(); else undo.push(fn); } return fn; },
    on(target, type, fn, opts) { if (!dead) { target.addEventListener(type, fn, opts); undo.push(() => target.removeEventListener(type, fn, opts)); } },
    every(ms, fn, opts) { if (!dead) undo.push(every(ms, fn, opts)); },
    timeout(ms, fn) { if (dead) return; const id = setTimeout(fn, ms); undo.push(() => clearTimeout(id)); },
    observe(observer, ...args) { if (dead) return observer; observer.observe(...args); undo.push(() => observer.disconnect()); return observer; },
    destroy() { if (dead) return; dead = true; ac?.abort(); for (const f of undo.splice(0).reverse()) { try { f(); } catch (e) { console.error(e); } } },
  };
  return s;
}

const seen = new Map();
/** Start-up marks, first call wins: mark('data') when real values are on screen, mark('interactive') when the main action works. */
export function mark(name) { if (!seen.has(name)) { seen.set(name, Math.round(performance.now())); performance.mark?.(`hn:${name}`); } return seen.get(name); }
/** What this page load cost, in ms since navigation. Compare medians of several loads on ONE machine, never across machines. */
export function startupReport() {
  const nav = performance.getEntriesByType('navigation')[0], paint = n => { const e = performance.getEntriesByName(n)[0]; return e ? Math.round(e.startTime) : null; };
  const res = performance.getEntriesByType('resource'), ms = v => (v ? Math.round(v) : null);
  return { firstByte: ms(nav?.responseStart), domContentLoaded: ms(nav?.domContentLoadedEventEnd), load: ms(nav?.loadEventEnd), firstPaint: paint('first-paint'), firstContentfulPaint: paint('first-contentful-paint'),
    marks: Object.fromEntries(seen), requests: res.length + 1, transferBytes: (nav?.transferSize || 0) + res.reduce((s, r) => s + (r.transferSize || 0), 0) };
}
