"""The foundation in a real browser.  pip install -r requirements-dev.txt && playwright install chromium firefox && pytest tests"""
import functools
import json

import pytest
from conftest import ROOT, stored, watch

EX = (ROOT / "examples").as_uri()
MODES = [(d, t) for d in ("ember", "classic") for t in ("light", "dark")]
NAV = """[{id:'one',label:'하나',icon:'home',items:[{id:'a',label:'가',href:'#/a'},{id:'b',label:'나',href:'#/b'},{id:'c',label:'다',href:'#/c',permission:'x'}]},
  {id:'two',label:'둘',icon:'server',items:[{id:'d',label:'라',href:'#/d'},{id:'e',label:'마',href:'#/e'}]},{id:'f',label:'바',icon:'settings',href:'#/f'}]"""


def css(p, sel, prop):
    return p.eval_on_selector(sel, f"e => getComputedStyle(e)['{prop}']")


def harness(p, url, extra="", design="ember", theme="light", nav=NAV):
    stored(p, "t", design, theme)
    p.goto(url + "/tests/harness.html")
    p.evaluate(f"""() => {{ window.routes = []; window.shell = HN.createShell(document.getElementById('app'), {{ brand: {{ name: '시험' }}, nav: {nav}, storagePrefix: 't', routing: 'hash', onRoute: i => routes.push(i && i.id), {extra} }}); }}""")
    p.wait_for_timeout(50)


# ───────────────────────────── the four modes
@pytest.mark.parametrize("design,theme", MODES)
def test_each_mode_is_its_own_layout(page, design, theme):
    stored(page, "sample-a", design, theme)
    page.goto(EX + "/product-a.html")
    page.wait_for_selector(".hn-metrics")
    assert page.evaluate("[document.documentElement.dataset.design, document.documentElement.dataset.theme, getComputedStyle(document.documentElement).colorScheme]") == [design, theme, theme]
    side = page.locator(".hn-side").bounding_box()
    if design == "ember":
        assert (side["x"], side["y"], side["width"]) == (14, 14, 64) and css(page, ".hn-side", "borderTopLeftRadius") == "32px"          # floating capsule
        cur = page.locator(".hn-nsec.current .hn-rail")
        box = cur.bounding_box()
        assert box["width"] == box["height"] == 44 and css(page, ".hn-nsec.current .hn-rail", "borderTopLeftRadius") == "50%"             # the circle
        assert css(page, ".hn-nsec.current .hn-rail", "backgroundColor") != css(page, ".hn-side", "backgroundColor")
        assert page.locator(".hn-pills a").count() == 2 and page.locator(".hn-pills").is_visible() and not page.locator(".hn-nav-label").first.is_visible()
        assert float(css(page, ".hn-m-num", "fontSize")[:-2]) >= 64 and page.locator(".hn-track").first.bounding_box()["width"] > 100 and not page.locator(".hn-gauge").first.is_visible()
    else:
        assert side["width"] == 236 and page.locator(".hn-nav-label").first.is_visible() and not page.locator(".hn-pills").is_visible()
        assert page.locator(".hn-rail:visible").count() == 0 and page.locator(".hn-gauge").first.is_visible()
        assert page.locator(".hn-nsec-l a:visible").count() == 9              # 10 pages, one hidden by its permission
    assert page.locator(".hn-brand img").is_visible() and page.locator(".hn-brand img").get_attribute("alt")


def test_picker_offers_exactly_four_modes_and_keeps_the_choice(page):
    stored(page, "sample-a", theme="light")
    page.goto(EX + "/product-a.html")
    page.click("button[aria-haspopup=dialog]")
    assert page.eval_on_selector_all(".hn-pop [data-look]", "a => a.map(x => x.dataset.look)") == ["ember", "classic", "light", "dark"]
    page.click("[data-look=classic]"); page.click("[data-look=dark]")
    assert page.locator(".hn-pop").is_visible()                               # stays open to compare
    assert page.eval_on_selector_all(".hn-pop [aria-pressed=true]", "a => a.map(x => x.dataset.look)") == ["classic", "dark"]
    page.keyboard.press("Escape")
    assert page.evaluate("document.activeElement.getAttribute('aria-haspopup')") == "dialog" and page.locator(".hn-pop").count() == 0
    page.reload()
    assert page.evaluate("({...document.documentElement.dataset})") == {"design": "classic", "theme": "dark"}


@pytest.mark.parametrize("saved,shown", [("orbit", "classic"), ("neon", "ember"), ("classic", "classic"), (None, "ember")])
def test_stored_layouts_of_the_past(page, url, saved, shown):
    stored(page, "t", saved)
    page.goto(url + "/tests/harness.html")
    assert page.evaluate("[document.documentElement.dataset.design, localStorage.getItem('t.design')]") == [shown, saved]                  # read as its replacement, not overwritten
    page.evaluate("HN.setDesign('ember')")
    assert page.evaluate("[document.documentElement.dataset.design, localStorage.getItem('t.design')]") == ["ember", "ember"]


def test_brightness_follows_the_system_until_chosen(chromium, url):
    ctx = chromium.new_context(color_scheme="dark"); p = ctx.new_page(); p.goto(url + "/tests/harness.html")
    theme = lambda: (p.wait_for_timeout(100), p.evaluate("document.documentElement.dataset.theme"))[1]
    assert theme() == "dark"
    p.emulate_media(color_scheme="light"); assert theme() == "light"
    p.evaluate("HN.setTheme('light')"); p.emulate_media(color_scheme="dark"); assert theme() == "light"
    q = ctx.new_page(); q.goto(url + "/tests/harness.html"); q.evaluate("HN.setTheme('dark')"); p.wait_for_timeout(100)
    assert theme() == "dark"                                                  # a second tab of the same product follows
    ctx.close()


def test_blocked_storage_still_switches(page, url):
    page.add_init_script("Object.defineProperty(window, 'localStorage', { get() { throw new Error('blocked') } }); Object.defineProperty(window, 'sessionStorage', { get() { throw new Error('blocked') } })")
    harness_js = "HN.createShell(document.getElementById('app'), { brand: { name: 'x' }, nav: " + NAV + ", active: 'a' })"
    page.goto(url + "/tests/harness.html"); page.evaluate(f"() => {{ {harness_js} }}")
    page.evaluate("HN.setDesign('classic'); HN.setTheme('dark')")
    assert page.evaluate("({...document.documentElement.dataset})") == {"design": "classic", "theme": "dark"}


def test_switching_never_touches_the_page(page):
    stored(page, "sample-a", "ember", "light")
    page.goto(EX + "/product-a.html#/console")
    page.fill("textarea", "저장하지 않은 글"); page.focus("textarea")
    page.evaluate("""() => { window.kept = document.querySelector('textarea'); window.moves = 0;
      new MutationObserver(l => window.moves += l.length).observe(document.querySelector('main'), { childList: true, subtree: true }); }""")
    for d, t in MODES * 2:
        page.evaluate(f"HN.setDesign('{d}'); HN.setTheme('{t}')")
    assert page.evaluate("[kept.isConnected, kept.value, document.activeElement === kept, moves]") == [True, "저장하지 않은 글", True, 0]


# ───────────────────────────── menu
def test_menu_click_active_state_and_last_page(page, url):
    harness(page, url)
    assert page.evaluate("routes") == [None]
    page.evaluate("location.hash = '#/b'"); page.wait_for_timeout(50)
    state = "() => [...document.querySelectorAll('[aria-current=page]')].map(a => a.dataset.id)"
    assert page.evaluate(state) == ["b", "b"]                                  # menu and pills
    page.click("[data-rail=two]"); page.wait_for_timeout(50)
    assert page.evaluate("location.hash") == "#/d" and page.locator(".hn-nsec.current").get_attribute("data-sec") == "two"
    assert page.eval_on_selector_all(".hn-pills a", "a => a.map(x => x.textContent)") == ["라", "마"]
    page.click("[data-rail=one]"); page.wait_for_timeout(50)
    assert page.evaluate("location.hash") == "#/b"                             # the page of that section used last
    page.click("[data-rail=s-f]"); page.wait_for_timeout(50)
    assert page.evaluate("location.hash") == "#/f" and not page.locator(".hn-pills").is_visible()       # single entry: no pills
    page.evaluate("location.hash = '#/b/detail/7?tab=1'"); page.wait_for_timeout(50)
    assert page.evaluate("routes.at(-1)") == "b"


@pytest.mark.parametrize("motion", ["reduce", "no-preference"], indirect=True)
def test_flyout_by_pointer(page, url):
    harness(page, url)
    page.hover("[data-rail=two]")
    fly = page.locator("[data-sec=two] .hn-nsec-l")
    assert fly.is_visible()
    page.hover("[data-sec=two] .hn-nsec-l a[data-id=e]")                       # crossing the gap keeps it open
    page.wait_for_timeout(250); assert fly.is_visible()
    page.click("[data-sec=two] .hn-nsec-l a[data-id=e]"); page.wait_for_timeout(200)
    assert page.evaluate("location.hash") == "#/e" and not fly.is_visible()


@pytest.mark.parametrize("motion", ["reduce", "no-preference"], indirect=True)
def test_keyboard_reaches_everything(page, url):
    harness(page, url)
    at = lambda: page.evaluate("(a => a.dataset.rail || a.dataset.id || a.className)(document.activeElement)")
    page.keyboard.press("Tab"); assert at() == "hn-skip" and page.locator(".hn-skip").bounding_box()["y"] >= 0
    page.keyboard.press("Tab"); assert at() == "one" and page.locator("[data-sec=one] .hn-nsec-l").is_visible()
    page.keyboard.press("Tab"); assert at() == "a"                             # Tab walks into the open fly-out
    page.keyboard.press("ArrowDown"); assert at() == "b"
    page.keyboard.press("ArrowLeft"); assert at() == "one"
    page.keyboard.press("ArrowDown"); assert at() == "two"
    page.keyboard.press("ArrowRight"); assert at() == "d"
    page.keyboard.press("Escape"); page.wait_for_timeout(200); assert at() == "two" and not page.locator("[data-sec=two] .hn-nsec-l").is_visible()
    page.keyboard.press("ArrowRight"); page.keyboard.press("Enter"); page.wait_for_timeout(50)
    assert page.evaluate("location.hash") == "#/d"
    page.evaluate("HN.setDesign('classic')"); page.focus(".hn-nsec-l a[data-id=b]"); page.keyboard.press("ArrowDown")
    assert at() == "c"                                                        # Classic: one list through all sections
    page.focus(".hn-skip"); page.keyboard.press("Enter"); assert page.evaluate("document.activeElement.id") == "hn-main"


def test_focus_ring_is_visible(page, url):
    for design in ("ember", "classic"):
        harness(page, url, design=design)
        page.evaluate(f"HN.setDesign('{design}')")
        for _ in range(3):
            page.keyboard.press("Tab")
            assert page.evaluate("(e => getComputedStyle(e).outlineStyle + parseFloat(getComputedStyle(e).outlineWidth))(document.activeElement)") == "solid2"


def test_long_menu_scrolls_and_flyouts_stay_inside(page, url):
    page.set_viewport_size({"width": 1200, "height": 560})
    nav = "Array.from({length:18},(_,i)=>({id:'s'+i,label:'구역 '+i,icon:'box',items:Array.from({length:6},(_,k)=>({id:`p${i}-${k}`,label:`화면 ${i}-${k}`,href:`#/p${i}-${k}`}))}))"
    harness(page, url, nav=nav)
    assert page.evaluate("(n => n.scrollHeight > n.clientHeight)(document.querySelector('.hn-nav'))")
    for i in (0, 9, 17):
        page.locator(f"[data-rail=s{i}]").scroll_into_view_if_needed(); page.wait_for_timeout(30)
        page.hover(f"[data-rail=s{i}]")
        box = page.locator(f"[data-sec=s{i}] .hn-nsec-l").bounding_box()
        assert box["y"] >= 0 and box["y"] + box["height"] <= 560 and box["x"] >= 78 and page.locator(f"[data-sec=s{i}] .hn-nsec-l a").last.is_visible()
    assert page.locator(".hn-side").bounding_box()["height"] <= 560


def test_classic_menu_folds_and_remembers(page, url):
    harness(page, url, design="classic")
    page.click(".hn-menu-btn")
    assert page.locator(".hn-side").bounding_box()["width"] == 64 and page.locator(".hn-menu-btn").get_attribute("aria-expanded") == "false"
    assert page.get_by_role("link", name="나", exact=True).count() == 1         # an icon link keeps its name
    page.evaluate("shell.destroy()"); harness(page, url, design="classic")
    assert page.locator(".hn-side").bounding_box()["width"] == 64


def test_badges_permissions_and_updates(page, url):
    harness(page, url, "active: 'a', can: p => p !== 'x'")
    assert page.locator("a[data-id=c]").count() == 0
    page.evaluate("shell.setBadge('f', 128); shell.setBadge('b', 3)")
    assert page.locator("[data-rail=s-f] .hn-count").text_content() == "99+" and page.locator(".hn-nsec-l a[data-id=f] .hn-count").text_content() == "128"
    page.focus("[data-rail=two]")
    page.evaluate("shell.setNav([{id:'two',label:'둘',icon:'server',items:[{id:'d',label:'라',href:'#/d'},{id:'z',label:'새',href:'#/z',disabled:'지원 안 함'}]}])")
    assert page.evaluate("document.activeElement.dataset.rail") == "two"        # a menu update does not lose the keyboard position
    assert page.locator(".hn-nsec-l a[data-id=z]").get_attribute("href") is None and "지원 안 함" in page.locator(".hn-nsec-l a[data-id=z]").get_attribute("title")


def test_adapter_text_is_never_markup(page, url):
    evil = "<img src=x onerror=window.hit=1>"
    page.goto(url + "/tests/harness.html")
    page.evaluate("""evil => { HN.createShell(document.getElementById('app'), { brand: { name: evil, family: evil }, user: { name: evil }, target: { name: evil, note: evil }, active: 'a',
      nav: [{ id: 's', label: evil, icon: 'home', items: [{ id: 'a', label: evil, href: '#/a' }, { id: 'b', label: 'b', href: ' javascript:window.hit=1' }] }] });
      document.body.append(HN.block('error', { title: evil, detail: evil }), HN.result({ status: 'failed', title: evil, reason: evil })); }""", evil)
    page.wait_for_timeout(100)
    assert page.evaluate("window.hit") is None and page.locator("img").count() == 0 and page.locator(".hn-nsec-l a[data-id=b]").get_attribute("href") is None


def test_validate_adapter(page, url):
    page.goto(url + "/tests/harness.html")
    assert page.evaluate(f"HN.validateAdapter({{brand:{{name:'x'}},nav:{NAV}}})") == []
    bad = " ".join(page.evaluate("HN.validateAdapter({brand:{mascot:{src:'a'}},nav:[{id:'s',label:'s',items:[{id:'a',label:'a',href:'#'},{id:'a',label:'b'}]},{id:'q',label:'q',icon:'nope',href:'javascript:1'}]})"))
    for word in ("brand.name", "mascot", "icon is required", "used twice", "href is missing", "not registered", "scheme"):
        assert word in bad, word


def test_shell_adopts_and_returns_the_products_main(page):
    stored(page, "sample-b", "ember", "light")
    page.goto(EX + "/product-b.html")
    assert page.evaluate("[document.querySelectorAll('main').length, document.querySelector('.hn-frame > main').id, document.querySelector('[aria-current=page]').dataset.id]") == [1, "page", "tickets"]
    page.evaluate("shell.destroy()")
    assert page.evaluate("[document.body.firstElementChild.id, document.querySelector('.hn-shell'), document.getElementById('page').hasAttribute('tabindex')]") == ["page", None, False]


# ───────────────────────────── screens
@pytest.mark.parametrize("width", [390, 820, 1180, 1440, 1920])
@pytest.mark.parametrize("design,theme", MODES)
def test_nothing_overflows(page, design, theme, width):
    page.set_viewport_size({"width": width, "height": 844 if width < 500 else 900})
    for prefix, pages in (("sample-a", ["product-a.html#/dashboard", "product-a.html#/states", "product-a.html#/nodes"]), ("sample-b", ["product-b.html"])):
        stored(page, prefix, design, theme)
        for pg in pages:
            page.goto("about:blank"); page.goto(f"{EX}/{pg}"); page.wait_for_selector(".hn-page h1")
            over = page.evaluate("""() => { const W = innerWidth, m = document.querySelector('main'), bad = [];
              if (document.documentElement.scrollWidth > W) bad.push('page ' + document.documentElement.scrollWidth); if (m.scrollWidth > m.clientWidth) bad.push('main ' + m.scrollWidth + '>' + m.clientWidth);
              for (const e of document.querySelectorAll('.hn-topbar > *, .hn-topbar button')) { const r = e.getBoundingClientRect(); if (r.width && (r.right > W + 1 || r.left < -1)) bad.push(e.className); }
              return bad; }""")
            assert over == [], f"{pg} {width}"


@pytest.mark.parametrize("motion", ["reduce", "no-preference"], indirect=True)
@pytest.mark.parametrize("design", ["ember", "classic"])
def test_phone_drawer(page, design):
    page.set_viewport_size({"width": 390, "height": 844}); stored(page, "sample-a", design, "light")
    page.goto(EX + "/product-a.html"); page.wait_for_selector(".hn-metrics")
    side = page.locator(".hn-side"); assert not side.is_visible()
    page.click(".hn-menu-btn")
    assert side.is_visible() and page.evaluate("[document.querySelector('.hn-frame').inert, document.activeElement.dataset.id]") == [True, "dashboard"]
    assert page.locator(".hn-nav-label:visible").count() == 4 if design == "classic" else page.locator(".hn-nsec-t:visible, .hn-nav-label:visible").count() >= 4
    page.keyboard.press("Escape"); page.wait_for_timeout(250)
    assert not side.is_visible() and page.evaluate("document.activeElement.classList.contains('hn-menu-btn')")
    page.click(".hn-menu-btn"); page.click(".hn-nsec-l a[data-id=nodes]"); page.wait_for_timeout(250)
    assert not side.is_visible() and page.evaluate("[location.hash, document.querySelector('.hn-frame').inert]") == ["#/nodes", False]
    page.click(".hn-menu-btn"); page.mouse.click(380, 500); page.wait_for_timeout(250); assert not side.is_visible()
    page.click(".hn-menu-btn"); page.set_viewport_size({"width": 1200, "height": 800}); page.wait_for_timeout(50)
    assert page.evaluate("document.querySelector('.hn-frame').inert") is False     # turning the tablet must not lock the page


def test_immersive_gives_the_window_to_the_page(page):
    stored(page, "sample-a", "ember", "dark"); page.goto(EX + "/product-a.html#/console")
    page.fill("textarea", "x")
    page.evaluate("shell.setImmersive(true)")
    assert page.locator("main").bounding_box() == {"x": 0, "y": 0, "width": 1440, "height": 900} and page.locator(".hn-side").is_hidden()
    page.evaluate("shell.setImmersive(false)"); assert page.locator(".hn-side").is_visible() and page.input_value("textarea") == "x"


def test_keys_belong_to_the_terminal(page):
    page.on("dialog", lambda d: (page.problems.append("dialog"), d.dismiss()))
    stored(page, "sample-a", "ember", "light"); page.goto(EX + "/product-a.html#/console")
    page.evaluate("() => { window.got = []; document.querySelector('textarea').addEventListener('keydown', e => got.push(e.key)); document.addEventListener('keydown', e => window.stopped = e.defaultPrevented); }")
    page.focus("textarea"); page.keyboard.press("Control+k"); assert page.evaluate("stopped") is False
    page.keyboard.press("Escape"); page.keyboard.press("ArrowUp")
    assert page.evaluate("[got.includes('Escape'), document.activeElement.tagName]") == [True, "TEXTAREA"]


def test_names_landmarks_and_ids(page):
    for design in ("ember", "classic"):
        stored(page, "sample-a", design, "light"); page.goto("about:blank"); page.goto(EX + "/product-a.html"); page.wait_for_selector(".hn-metrics")
        page.evaluate(f"HN.setDesign('{design}')"); page.click("button[aria-haspopup=dialog]")
        bad = page.evaluate("""() => { const out = [], text = e => (e.getAttribute('aria-label') || e.textContent || e.title || '').trim();
          document.querySelectorAll('a[href], button, input, textarea, [role=meter], nav, aside, [role=dialog], [role=group]').forEach(e => { if (!text(e)) out.push(e.outerHTML.slice(0, 90)); });
          document.querySelectorAll('img').forEach(e => { if (!e.hasAttribute('alt')) out.push('img ' + e.src); });
          const ids = [...document.querySelectorAll('[id]')].map(e => e.id); if (new Set(ids).size !== ids.length) out.push('duplicate id');
          if (document.querySelectorAll('main').length !== 1) out.push('main'); if (document.querySelectorAll('h1').length !== 1) out.push('h1'); return out; }""")
        assert bad == []
        small = page.evaluate("[...document.querySelectorAll('button, .hn-nav a')].filter(e => e.offsetParent && (e.getBoundingClientRect().height < 28 || e.getBoundingClientRect().width < 24)).map(e => e.outerHTML.slice(0, 80))")
        assert small == []


# ───────────────────────────── honest state
def test_old_values_stop_looking_current(page, url):
    page.goto(url + "/tests/harness.html"); page.clock.install()
    r = page.evaluate("""() => { const box = document.createElement('div'); document.body.append(box); window.f = HN.freshness({ staleAfter: 10000, watch: box, onChange: s => (window.log ||= []).push(s) }); window.box = box;
      f.ok(); return [f.state, f.el.textContent, box.dataset.hnStale]; }""")
    assert r == ["live", "실시간", "false"]
    page.clock.run_for(10100)                                                 # nobody calls anything: silence alone makes it stale
    assert page.evaluate("[f.state, f.el.textContent.includes('이후 갱신 안 됨'), box.dataset.hnStale]") == ["stale", True, "true"]
    assert page.evaluate("f.ok({ at: 5e12, now: 5e12 + 2000 }), f.state") == "live"          # a server clock far from ours
    assert page.evaluate("f.ok({ at: 1000, now: 60000 }), f.state") == "stale"
    assert page.evaluate("f.ok({ source: 'cached' }), [f.state, f.el.textContent.startsWith('보관된 값')]") == ["cached", True]
    assert page.evaluate("f.fail(new Error('시간 초과')), [f.state, f.reason, f.el.title]") == ["stale", "시간 초과", "시간 초과"]
    assert page.evaluate("(x => (x.fail('거부됨'), [x.state, x.el.textContent]))(HN.freshness())") == ["error", "읽지 못함"]


def test_broken_source_in_the_example(page):
    stored(page, "sample-a", "ember", "light"); page.clock.install(); page.goto(EX + "/product-a.html"); page.clock.run_for(3000)
    assert page.locator(".hn-fresh").get_attribute("data-state") == "live"
    before = page.locator(".hn-m-num").first.text_content()
    page.click("text=연결 끊기"); page.clock.run_for(9000)
    assert page.locator(".hn-fresh").get_attribute("data-state") == "stale" and "끊겼습니다" in page.locator(".hn-fresh").get_attribute("title")
    assert page.locator(".hn-metrics").get_attribute("data-hn-stale") == "true" and page.locator(".hn-m-num").first.text_content() != "0%" and before
    page.click("text=연결 복구"); page.clock.run_for(3000)
    assert page.locator(".hn-fresh").get_attribute("data-state") == "live"


def test_result_needs_an_observation_and_a_reason(page, url):
    page.goto(url + "/tests/harness.html")
    st = lambda o: page.evaluate("o => (e => [e.dataset.status, e.dataset.tone || null, e.textContent])(HN.result(o))", o)
    assert st({"status": "success"})[:2] == ["unverified", "warn"]
    ok = st({"status": "success", "observed": "enabled"}); assert ok[:2] == ["success", "ok"] and "enabled" in ok[2]
    bad = st({"status": "failed"}); assert bad[0] == "failed" and "사유가 전달되지 않았습니다" in bad[2]
    assert st({"status": "permission_required", "reason": "r"})[:2] == ["permission_required", "perm"]
    assert st({"status": "what"})[0] == "failed"                               # an unknown answer is not a success


def test_metrics_and_verdict(page, url):
    page.goto(url + "/tests/harness.html")
    r = page.evaluate("""() => { const m = HN.metrics([{ id: 'u', label: 'CPU', kind: 'usage' }, { id: 'n', label: '건수', kind: 'value', unit: '건' }, { id: 'own', label: '연결', kind: 'usage', thresholds: { warn: 50, crit: 60 } }]);
      const st = id => { const c = m.el.children[{ u: 0, n: 1, own: 2 }[id]]; return [c.dataset.state || null, c.querySelector('.hn-m-num').textContent, c.querySelector('[role=meter].hn-track')?.getAttribute('aria-valuenow') ?? null]; };
      const out = [st('u'), st('n')];
      for (const v of [74.9, 75, 90, 0]) { m.set('u', { value: v }); out.push(st('u')); }
      m.set('u', { value: 99, judge: 20 }); out.push(st('u')); m.set('u', { value: NaN }); out.push(st('u')); m.set('n', { value: 0 }); out.push(st('n')); m.set('own', { value: 55 }); out.push(st('own')); return out; }""")
    assert r == [["unknown", "—", None], ["unknown", "—", None], ["ok", "75%", "75"], ["warn", "75%", "75"], ["crit", "90%", "90"], ["ok", "0%", "0"], ["ok", "99%", "99"], ["unknown", "—", None], [None, "0건", None], ["warn", "55%", "55"]]
    v = page.evaluate("""() => { const v = HN.verdict(), t = c => (v.set(c), [v.el.dataset.state, v.el.querySelector('h2').textContent]);
      return [t([{ label: 'a', state: 'ok' }]), t([{ label: 'a', state: 'ok' }, { label: 'b' }]), t([{ label: 'a', state: 'ok' }, { label: 'b', state: 'perm' }]), t([{ label: 'a', state: 'warn' }, { label: 'b', state: 'crit' }]), t([])]; }""")
    assert v == [["ok", "모든 항목이 정상입니다"], ["unknown", "확인하지 못한 항목 1개"], ["ok", "모든 항목이 정상입니다"], ["crit", "위험 항목 1개"], ["unknown", "점검 결과 없음"]]


# ───────────────────────────── doing less
HIDE = "v => { Object.defineProperty(document, 'hidden', { value: v, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"


def test_a_hidden_tab_asks_nothing(page, url):
    page.goto(url + "/tests/harness.html"); page.clock.install()
    page.evaluate("() => { window.n = 0; window.stop = HN.every(1000, () => { n++; }); }")
    page.clock.run_for(3100); assert page.evaluate("n") == 3
    page.evaluate(HIDE, True); page.clock.run_for(20000); assert page.evaluate("n") == 3
    page.evaluate(HIDE, False); assert page.evaluate("n") == 4                  # back in view: at once, not after the next tick
    page.clock.run_for(1100); assert page.evaluate("n") == 5
    page.evaluate("stop()"); page.evaluate(HIDE, True); page.evaluate(HIDE, False); page.clock.run_for(5000); assert page.evaluate("n") == 5


def test_a_slow_answer_is_not_asked_twice(page, url):
    page.goto(url + "/tests/harness.html"); page.clock.install()
    page.evaluate("() => { window.n = 0; window.free = null; HN.every(1000, () => { n++; return new Promise(r => { free = r; }); }, { stuckAfter: 8000 }); }")
    page.clock.run_for(5500); assert page.evaluate("n") == 1
    page.evaluate("free()"); page.clock.run_for(1100); assert page.evaluate("n") == 2
    page.clock.run_for(7000); assert page.evaluate("n") == 2
    page.clock.run_for(2500); assert page.evaluate("n") == 3                    # a request that hangs for ever does not stop the screen


def test_share_latest_and_scope(page, url):
    page.goto(url + "/tests/harness.html")
    r = page.evaluate("""async () => { const out = {}, wait = (ms, v) => new Promise(r => setTimeout(r, ms, v)); let n = 0;
      const share = HN.createShare(), ask = () => share('k', async () => { n++; return wait(20, n); });
      out.same = await Promise.all([ask(), ask(), ask()]); out.again = await ask();
      const old = ask(); share.drop('k'); const fresh = ask(); out.drop = await Promise.all([old, fresh]);
      out.fails = await Promise.allSettled([share('x', () => Promise.reject(new Error('no'))), share('x', () => 1)]).then(a => a.map(x => x.status)); out.recovers = await share('x', () => 2);
      const l = HN.latest(), a = l.run(() => wait(40, 'A')), b = l.run(() => wait(5, 'B')); out.latest = [(await b), (await a).current];
      out.lateError = await Promise.all([l.run(() => wait(20).then(() => { throw new Error('old') })), l.run(() => 1)]).then(a => a.map(x => x.current));
      const s = HN.scope(); let hits = 0, undone = []; s.on(window, 'ping', () => hits++); s.add(() => undone.push(1)); s.add(() => undone.push(2)); s.timeout(5, () => hits += 100); const sig = s.signal;
      dispatchEvent(new Event('ping')); s.destroy(); s.destroy(); dispatchEvent(new Event('ping')); s.add(() => undone.push(3)); s.on(window, 'ping', () => hits++); dispatchEvent(new Event('ping')); await wait(20);
      out.scope = [hits, undone, sig.aborted, s.destroyed]; return out; }""")
    assert r["same"] == [1, 1, 1] and r["again"] == 2 and r["drop"] == [3, 4]
    assert r["fails"] == ["rejected", "rejected"] and r["recovers"] == 2
    assert r["latest"] == [{"current": True, "value": "B"}, False] and r["lateError"] == [False, True]
    assert r["scope"] == [1, [2, 1, 3], True, True]


def test_outlet_drops_late_pages_and_shows_reasons(page, url):
    page.goto(url + "/tests/harness.html")
    r = page.evaluate("""async () => { const el = document.createElement('div'); document.body.append(el); const o = HN.outlet(el), log = [], err = console.error; console.error = () => {};
      const slow = o.show(async (b, s) => { s.add(() => log.push('slow ended')); await new Promise(r => setTimeout(r, 30)); b.append('slow'); return () => log.push('slow cleaned'); });
      const kind = el.firstChild.dataset.kind, quick = o.show(b => { b.append('quick'); return () => log.push('quick cleaned'); });
      const done = await Promise.all([slow, quick]), text = el.textContent; const failed = await o.show(() => { throw new Error('서버 응답 없음'); }); console.error = err;
      return { kind, done, text, failed, log, error: [el.firstChild.dataset.kind, el.textContent.includes('서버 응답 없음')] }; }""")
    assert r == {"kind": "loading", "done": [False, True], "text": "quick", "failed": False, "log": ["slow ended", "slow cleaned", "quick cleaned"], "error": ["error", True]}


def test_no_leak_after_long_use(page):
    stored(page, "sample-a", "ember", "light"); page.goto(EX + "/product-a.html"); page.wait_for_selector(".hn-metrics")
    cdp = page.context.new_cdp_session(page); cdp.send("Performance.enable")

    def counts():
        page.evaluate("location.hash = '#/nodes'"); page.wait_for_timeout(120)
        for _ in range(3):
            cdp.send("HeapProfiler.collectGarbage")
        m = {x["name"]: x["value"] for x in cdp.send("Performance.getMetrics")["metrics"]}
        return m["Nodes"], m["JSEventListeners"]

    def round_trip(n):
        page.evaluate("""async n => { const wait = ms => new Promise(r => setTimeout(r, ms)); for (let i = 0; i < n; i++) {
          for (const id of ['dashboard', 'states', 'nodes', 'console']) { location.hash = '#/' + id; await wait(15); }
          HN.setDesign('classic'); HN.toggleTheme(); document.querySelector('button[aria-haspopup=dialog]').click(); document.querySelector('button[aria-haspopup=dialog]').click(); HN.setDesign('ember'); HN.toggleTheme(); } }""", n)
    round_trip(3); first = counts(); round_trip(25); last = counts()
    assert last[0] - first[0] <= 5 and last[1] - first[1] <= 2, (first, last)


def test_shell_destroy_leaves_nothing(page, url):
    page.add_init_script("""const add = EventTarget.prototype.addEventListener, rm = EventTarget.prototype.removeEventListener; window.live = 0;
      const global = t => t === window || t === document || t instanceof MediaQueryList;
      EventTarget.prototype.addEventListener = function (...a) { if (global(this)) live++; return add.apply(this, a); }; EventTarget.prototype.removeEventListener = function (...a) { if (global(this)) live--; return rm.apply(this, a); };""")
    page.goto(url + "/tests/harness.html")
    r = page.evaluate(f"""() => {{ const before = live; for (let i = 0; i < 5; i++) {{ const s = HN.createShell(document.getElementById('app'), {{ brand: {{ name: 'x' }}, nav: {NAV}, routing: 'hash' }}); document.querySelector('button[aria-haspopup=dialog]').click(); s.destroy(); }} return [live - before, document.getElementById('app').children.length]; }}""")
    assert r == [0, 0]


def test_startup_report(page):
    page.goto(EX + "/product-a.html"); page.wait_for_selector(".hn-metrics"); page.wait_for_load_state("load")
    r = page.evaluate("HN.startupReport()")
    assert r["firstContentfulPaint"] > 0 and r["domContentLoaded"] > 0 and {"interactive", "data"} <= set(r["marks"])


# ───────────────────────────── fits other products
def test_hads_pages_look_the_same_with_the_new_files(chromium):
    """HADS 1.0.0 pages, unchanged, once with their own files and once with ours: the same picture, the same theme switch, no Ember."""
    fx = ROOT / "tests/fixtures/hads-1.0.0"
    new = {"hn-tokens.css": "dist/hn-foundation.css", "hn-components.css": "src/css/brands/_template.css", "hn-gauge.css": "src/css/hn-gauge.css", "hn-theme.js": "dist/hn-foundation.js"}
    shots = {}
    for which in ("old", "new"):
        ctx = chromium.new_context(viewport={"width": 1366, "height": 768}, color_scheme="light", reduced_motion="reduce"); p = ctx.new_page(); p.problems = []; p.on("pageerror", lambda e: p.problems.append(str(e)))
        p.route("**/fonts/*", lambda r: r.abort())
        if which == "new":
            for old, ours in new.items():
                p.route(f"**/{old}", functools.partial(lambda path, r: r.fulfill(path=path), str(ROOT / ours)))
        for name in ("dashboard", "files"):
            for theme in ("light", "dark"):
                p.goto((fx / f"examples/{name}.html").as_uri()); p.evaluate("localStorage.clear()"); p.reload()
                if theme == "dark":
                    p.click("[data-hn-theme-toggle]"); p.mouse.move(0, 0); p.evaluate("document.activeElement.blur()")
                    assert p.evaluate("[localStorage.getItem('hn.theme'), document.documentElement.dataset.theme]") == ["dark", "dark"]
                p.wait_for_timeout(100)
                assert p.evaluate("document.documentElement.dataset.design") is None
                shots[which, name, theme] = p.screenshot()
        assert p.problems == []
        ctx.close()
    for name in ("dashboard", "files"):
        for theme in ("light", "dark"):
            assert shots["old", name, theme] == shots["new", name, theme], f"{name} {theme}"
    assert shots["old", "dashboard", "light"] != shots["old", "dashboard", "dark"]


def test_brand_changes_the_brand_and_nothing_else(page):
    stored(page, "sample-a", "classic", "light"); page.goto(EX + "/product-a.html"); page.wait_for_selector(".hn-metrics")
    tokens = lambda: page.evaluate("k => k.map(x => getComputedStyle(document.documentElement).getPropertyValue(x).trim())", keys)
    keys = ["--hn-" + k for k in json.loads((ROOT / "dist/tokens.json").read_text())["modes"]["classic-light"]]
    a = tokens(); page.evaluate("document.querySelector('link[href*=sample-a]').href = 'brands/sample-b.css'"); page.wait_for_timeout(200); b = tokens()
    assert sorted(k for k, x, y in zip(keys, a, b) if x != y) == ["--hn-brand", "--hn-brand-ring", "--hn-brand-soft", "--hn-brand-strong", "--hn-brand-text"]


def test_tokens_json_is_what_the_browser_computes(page, url):
    modes = json.loads((ROOT / "dist/tokens.json").read_text())["modes"]
    page.goto(url + "/tests/harness.html")
    norm = lambda s: s.replace(" ", "").lower()
    for d, t in MODES:
        page.evaluate(f"HN.setDesign('{d}'); HN.setTheme('{t}')")
        want = modes[f"{d}-{t}"]
        got = page.evaluate("k => Object.fromEntries(k.map(x => [x, getComputedStyle(document.documentElement).getPropertyValue('--hn-' + x).trim()]))", list(want))
        assert {k: norm(v) for k, v in got.items()} == {k: norm(v) for k, v in want.items()}, (d, t)


def test_es_module_has_the_same_api(page, url):
    page.goto(url + "/tests/harness.html")
    r = page.evaluate("async () => { const a = await import('/dist/hn-foundation.esm.js'), b = await import('/src/js/index.js'), k = o => Object.keys(o).filter(x => x !== 'version').sort().join(); return [k(a) === k(HN), k(b) === k(HN), a.version === HN.version, a.usageState(90)]; }")
    assert r == [True, True, True, "crit"]


def test_english_labels(page, url):
    page.goto(url + "/tests/harness.html"); page.evaluate("document.documentElement.lang = 'en'")
    assert page.evaluate("[HN.block('empty').textContent, HN.stateWord('warn')]") == ["Nothing to show", "Caution"]
    page.evaluate("HN.setLabels({ empty: 'No tickets' })"); assert page.evaluate("HN.block('empty').textContent") == "No tickets"


@pytest.mark.parametrize("engine", ["chromium", "firefox"])
def test_examples_open_as_files(pw, engine):
    b = getattr(pw, engine).launch(); p = b.new_page(viewport={"width": 1366, "height": 768}); p.problems = []; watch(p)
    for name, sel in (("index", "h1"), ("product-a", ".hn-metrics"), ("product-b", ".hn-metrics"), ("terminal", "pre")):
        p.goto(f"{EX}/{name}.html"); p.wait_for_selector(sel)
    p.goto(EX + "/product-a.html"); p.wait_for_selector(".hn-metrics")
    p.hover("[data-rail=resources]"); p.click("[data-sec=resources] .hn-nsec-l a[data-id=volumes]"); p.wait_for_selector("text=저장 공간-01")
    for d, t in MODES:
        p.evaluate(f"HN.setDesign('{d}'); HN.setTheme('{t}')")
        assert p.locator(".hn-side").bounding_box()["width"] == (64 if d == "ember" else 236)
    assert p.evaluate("[...document.fonts].filter(f => f.status === 'loaded').length") >= 1
    b.close(); assert p.problems == []
