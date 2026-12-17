#!/usr/bin/env python3
"""Measure a page of a product: the four modes on four widths, script errors, names of controls, hidden tab, leaks, start-up.

  pip install playwright && playwright install chromium
  python3 tools/audit_page.py URL [--prefix dac] [--routes '#/a,#/b'] [--state login.json] [--seconds 8] [--allow-hidden N] [--json]

  --prefix   storage prefix given to initLook (keys <prefix>.design / <prefix>.theme)
  --routes   hash routes of the same page: each is checked, and the leak check walks through them (without them: no leak check)
  --state    Playwright storage state of a signed-in session. It holds a live session: keep it out of Git
It only opens, switches and reads pages. It clicks nothing, so it is safe on a system that can be changed. exit 1 when something failed."""
from __future__ import annotations

import argparse
import json
import statistics
import sys

from playwright.sync_api import sync_playwright

WIDTHS = [390, 820, 1280, 1440]
MODES = [(d, t) for d in ("ember", "classic") for t in ("light", "dark")]
CHECK = """() => { const bad = [], W = innerWidth, name = e => (e.getAttribute('aria-label') || e.labels?.[0]?.textContent || e.textContent || e.title || e.placeholder || e.value || '').trim();
  if (document.documentElement.scrollWidth > W) bad.push(`page is ${document.documentElement.scrollWidth}px wide`);
  const m = document.querySelector('main'); if (!m) bad.push('no <main>'); else if (m.scrollWidth > m.clientWidth + 1) bad.push(`<main> scrolls sideways (${m.scrollWidth} > ${m.clientWidth})`);
  document.querySelectorAll('a[href], button, input:not([type=hidden]), select, textarea').forEach(e => { if (e.offsetParent && !name(e) && !e.querySelector('img[alt]:not([alt=""])')) bad.push('control without a name: ' + e.outerHTML.slice(0, 80)); });
  document.querySelectorAll('img:not([alt])').forEach(e => bad.push('img without alt: ' + e.getAttribute('src'))); return [...new Set(bad)]; }"""
HIDDEN = "v => { Object.defineProperty(document, 'hidden', { value: v, configurable: true }); Object.defineProperty(document, 'visibilityState', { value: v ? 'hidden' : 'visible', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"
START = "() => { const n = performance.getEntriesByType('navigation')[0], f = performance.getEntriesByName('first-contentful-paint')[0], o = { dcl: n.domContentLoadedEventEnd, fcp: f ? f.startTime : null }; for (const e of performance.getEntriesByType('mark')) if (e.name.startsWith('hn:')) o[e.name.slice(3)] = e.startTime; return o; }"


def audit(browser, url: str, prefix: str = "hn", routes: list[str] | None = None, state: str | None = None, seconds: int = 8, allow_hidden: int = 0) -> dict:
    routes, failed, report = routes or [""], [], {}

    def open_page(design, theme, width=1440):
        ctx = browser.new_context(viewport={"width": width, "height": 844 if width < 500 else 900}, storage_state=state)
        ctx.add_init_script(f"if (location.protocol !== 'about:') {{ localStorage.setItem('{prefix}.design', '{design}'); localStorage.setItem('{prefix}.theme', '{theme}'); }}")
        p = ctx.new_page()
        p.on("pageerror", lambda e: failed.append(f"script error: {e}"))
        p.on("console", lambda m: m.type == "error" and failed.append(f"console: {m.text}"))
        return ctx, p

    for design, theme in MODES:
        for width in WIDTHS:
            ctx, p = open_page(design, theme, width)
            for r in routes:
                p.goto("about:blank")
                p.goto(url + r)
                p.wait_for_timeout(400)
                got = p.evaluate("[document.documentElement.dataset.design, document.documentElement.dataset.theme]")
                if got != [design, theme]:
                    failed.append(f"{design}-{theme}: the page shows {got} (is --prefix right?)")
                failed += [f"{design}-{theme} {width}px {r}: {x}" for x in p.evaluate(CHECK)]
            ctx.close()

    loads = []
    for _ in range(5):                                   # a new context each time: nothing cached
        ctx, p = open_page("ember", "light")
        p.goto(url)
        p.wait_for_timeout(600)
        loads.append(p.evaluate(START))
        ctx.close()
    report["start_ms_median_of_5"] = {k: round(statistics.median(v)) for k in loads[0] if len(v := [x[k] for x in loads if x.get(k) is not None]) == 5}

    ctx, p = open_page("ember", "light")
    p.goto(url)
    p.wait_for_timeout(1000)
    asked: list[str] = []
    p.on("request", lambda r: asked.append(r.url.split("?")[0]))
    p.wait_for_timeout(seconds * 1000)
    shown = len(asked)
    p.evaluate(HIDDEN, True)
    p.wait_for_timeout(500)                              # what was on its way may arrive
    asked.clear()
    p.wait_for_timeout(seconds * 1000)
    report["requests"] = {"seconds": seconds, "shown": shown, "hidden": len(asked)}
    if len(asked) > allow_hidden:
        failed.append(f"a hidden tab made {len(asked)} requests in {seconds} s: {', '.join(sorted(set(asked))[:3])}")
    p.evaluate(HIDDEN, False)

    if len(routes) > 1:
        cdp = ctx.new_cdp_session(p)
        cdp.send("Performance.enable")

        def count():
            p.evaluate("r => { location.hash = r; }", routes[0])
            p.wait_for_timeout(500)
            for _ in range(3):
                cdp.send("HeapProfiler.collectGarbage")
            m = {x["name"]: x["value"] for x in cdp.send("Performance.getMetrics")["metrics"]}
            return m["Nodes"], m["JSEventListeners"], round(m["JSHeapUsedSize"] / 1e6, 2)

        def walk(n):
            for _ in range(n):
                for r in routes:
                    p.evaluate("r => { location.hash = r; }", r)
                    p.wait_for_timeout(120)
        walk(3)
        a = count()
        walk(10)
        b = count()
        report["ten_rounds"] = {"nodes": [a[0], b[0]], "listeners": [a[1], b[1]], "heap_mb": [a[2], b[2]]}
        if b[0] - a[0] > 50 or b[1] - a[1] > 9:          # one leaked page per round is far more than this
            failed.append(f"ten rounds through the pages left {b[0] - a[0]:.0f} nodes and {b[1] - a[1]:.0f} listeners behind")
    ctx.close()
    report["failed"] = list(dict.fromkeys(failed))
    return report


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("url")
    a.add_argument("--prefix", default="hn")
    a.add_argument("--routes", default="")
    a.add_argument("--state")
    a.add_argument("--seconds", type=int, default=8)
    a.add_argument("--allow-hidden", type=int, default=0)
    a.add_argument("--json", action="store_true")
    o = a.parse_args()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        r = audit(b, o.url, o.prefix, [x for x in o.routes.split(",") if x] or None, o.state, o.seconds, o.allow_hidden)
        b.close()
    if o.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        for k, v in r.items():
            print(f"{k}: " + ("\n  " + "\n  ".join(v) if k == "failed" and v else "none" if k == "failed" else json.dumps(v)))
    return bool(r["failed"])


if __name__ == "__main__":
    sys.exit(main())
