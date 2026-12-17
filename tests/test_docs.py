"""What the documents promise: every name they mention exists, and their code runs as printed."""
import re

import pytest
from conftest import ROOT, stored

DOCS = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]


def block(doc, lang, has):
    return next(b for b in re.findall(rf"```{lang}\n(.*?)```", (ROOT / doc).read_text(), re.S) if has in b)


def test_every_documented_name_exists(page, url):
    page.goto(url + "/tests/harness.html")
    names = set()
    for d in DOCS:
        text = d.read_text()
        names |= set(re.findall(r"\bHN\.(\w+)", text))
        for span in re.findall(r"`HN\.\w+[^\n|]*", text):                        # `HN.setDesign` `setTheme` … : the short names that follow on the line
            names |= set(re.findall(r"`(setTheme|toggleTheme|getDesign|getTheme)`", span))
    assert len(names) > 20 and [n for n in sorted(names) if page.evaluate("n => HN[n] === undefined", n)] == []
    shell = re.search(r"돌려주는 것: (.*)", (ROOT / "docs/ADAPTER.md").read_text())[1]
    page.evaluate("() => { window.s = HN.createShell(document.getElementById('app'), { brand: { name: 'x' }, nav: [{ id: 'a', label: 'a', icon: 'home', href: '#/a' }] }); }")
    assert [n for n in re.findall(r"`(\w+)", shell) if page.evaluate("n => s[n] === undefined", n)] == []
    scope = re.search(r"\| `HN\.scope\(\)` \| (.*?) \|", (ROOT / "docs/ADAPTER.md").read_text())[1]
    assert [n for n in re.findall(r"`(\w+)", scope) if page.evaluate("n => HN.scope()[n] === undefined", n)] == []
    icons = re.search(r"^내장: (.*)\.$", (ROOT / "docs/ADAPTER.md").read_text(), re.M)[1].split()
    assert [i for i in icons if not page.evaluate("i => HN.hasIcon(i)", i)] == []


def test_documented_classes_and_tokens_exist():
    css = (ROOT / "dist/hn-foundation.css").read_text()
    text = "\n".join(d.read_text() for d in DOCS)
    for prov in ("runtime", "config", "history"):
        assert f".hn-prov.{prov}" in css
    assert [c for c in set(re.findall(r"`\.(hn-[a-z-]+)", text)) if f".{c}" not in css] == []
    assert [t for t in set(re.findall(r"(--hn-[a-z-]+[a-z])\b(?!\*)", text)) if t + ":" not in css and t + " :" not in css] == []


def test_readme_code_runs_as_printed(page, url):
    page.goto(url + "/tests/harness.html")
    page.evaluate("""code => { window.session = { permissions: [] }; window.shown = []; window.pages = { dashboard: b => { shown.push('dashboard'); b.append('D'); }, settings: b => { shown.push('settings'); b.append('S'); } };
      const s = document.createElement('img'); s.remove(); (0, eval)(code); }""", block("README.md", "js", "createShell").replace("/static/mascot.png", "/examples/brands/sample-a.svg"))
    page.wait_for_timeout(100)
    assert page.evaluate("[shown, document.querySelector('main').textContent, document.querySelectorAll('[data-id=events]').length]") == [["dashboard"], "D", 0]
    page.evaluate("location.hash = '#/settings'"); page.wait_for_timeout(100)
    assert page.evaluate("[shown.at(-1), document.querySelector('main').textContent]") == ["settings", "S"]


def test_performance_code_runs_as_printed(page, url):
    page.goto(url + "/tests/harness.html"); page.clock.install()
    page.evaluate("""code => { window.target = { id: 1 }; window.n = 0; window.drawn = 0; window.draw = () => drawn++; window.getJSON = async () => { n++; return { at: 1000, now: 1000 }; };
      (0, eval)(code + ';window.dashboard = dashboard'); window.o = HN.outlet(document.getElementById('app')); o.show(dashboard); }""", block("docs/PERFORMANCE.md", "js", "createShare"))
    page.clock.run_for(6100); assert page.evaluate("[n, drawn]") == [4, 4]
    page.evaluate("o.show(b => { b.append('next'); })"); page.clock.run_for(9000); assert page.evaluate("[n, drawn]") == [4, 4]


def test_orbit_with_the_keys_a_product_already_uses(page, url):
    """docs/ADOPTION.md, Orbit 설정 이전"""
    page.add_init_script("if (location.protocol !== 'about:' && !localStorage.getItem('lac.design')) { localStorage.setItem('lac.design', 'orbit'); localStorage.setItem('lac.theme', 'dark'); }")
    page.goto(url + "/tests/harness.html")
    call = re.search(r"`(HN\.initLook\(\{ themeKey.*?\}\))`", (ROOT / "docs/ADOPTION.md").read_text())[1]
    page.evaluate(call)
    state = "[document.documentElement.dataset.design, document.documentElement.dataset.theme, localStorage.getItem('lac.design')]"
    assert page.evaluate(state) == ["classic", "dark", "orbit"]
    page.evaluate("HN.setTheme('light')"); assert page.evaluate(state) == ["classic", "light", "orbit"]       # brightness alone does not rewrite the layout
    page.evaluate("HN.setDesign('ember')"); assert page.evaluate(state) == ["ember", "light", "ember"]


def test_one_layout_icons_as_elements_and_small_helpers(page, url):
    stored(page, "one", "ember")
    page.goto(url + "/tests/harness.html")
    r = page.evaluate("""async () => { HN.initLook({ prefix: 'one', designs: ['classic'], design: 'classic' });
      HN.createShell(document.getElementById('app'), { brand: { name: 'x' }, active: 'a', nav: [{ id: 'a', label: 'a', href: '#/a', icon: () => { const e = document.createElement('i'); e.className = 'mine'; return e; } }] });
      const look = document.querySelector('button[aria-haspopup=dialog]'); if (look) look.click();
      const out = { design: document.documentElement.dataset.design, mine: document.querySelectorAll('.mine').length > 0, looks: [...document.querySelectorAll('.hn-pop [data-look]')].map(x => x.dataset.look).filter(x => x === 'ember') };
      const s = HN.scope(); let hits = 0; const el = document.createElement('div'); document.body.append(el); s.observe(new MutationObserver(() => hits++), el, { childList: true });
      el.append('1'); await 0; await new Promise(r => setTimeout(r)); s.destroy(); el.append('2'); await new Promise(r => setTimeout(r)); out.hits = hits;
      out.sustained = HN.sustained([100, ...Array(15).fill(10)]); return out; }""")
    assert r == {"design": "classic", "mine": True, "looks": [], "hits": 1, "sustained": 10}


@pytest.mark.parametrize("look", ["", "ember", "classic"])
def test_shell_rules_leave_pages_without_the_shell_alone(page, url, look):
    """A product that draws its own frame with HADS classes keeps its search, target and crumb, whatever data-design says."""
    html = """<div class="hn-shell"><aside class="hn-side"><button class="hn-search"><span>s</span></button><div class="hn-nav-label">l</div><nav class="hn-nav"><a href="#" aria-disabled="true">x</a></nav></aside>
      <header class="hn-topbar"><div class="hn-crumb"><b>c</b></div><button class="hn-target"><b>t</b></button><button class="hn-search"><span>s</span></button></header></div>"""
    # every computed property; transitions differ on purpose (reduced motion), and the foundation adds tokens
    read = "() => [...document.querySelectorAll('#app *')].map(e => { const s = getComputedStyle(e); return [e.className || e.tagName, s.display, Object.fromEntries([...s].filter(k => !k.startsWith('transition') && !k.startsWith('--')).map(k => [k, s.getPropertyValue(k)]))]; })"
    page.goto(url + "/tests/harness.html")
    page.evaluate("([h, d]) => { document.getElementById('app').innerHTML = h; if (d) document.documentElement.dataset.design = d; else delete document.documentElement.dataset.design; }", [html, look])
    ours = page.evaluate(read)
    page.evaluate("""async () => { const l = document.querySelector('link[rel=stylesheet]'); for (const f of ['hn-tokens', 'hn-components', 'hn-gauge']) { const n = document.createElement('link'); n.rel = 'stylesheet'; n.href = `/src/css/${f}.css`; const ok = new Promise(r => n.onload = r); document.head.append(n); await ok; } l.remove(); }""")
    page.wait_for_timeout(50)
    plain = page.evaluate(read)
    if look == "ember":                                                           # tokens and components follow Ember; the frame stays the product's own
        assert [x[:2] for x in ours] == [x[:2] for x in plain]
        assert page.evaluate("document.querySelector('.hn-side').getBoundingClientRect().width") > 64
    else:
        assert [(x[0], k, x[2][k], y[2][k]) for x, y in zip(ours, plain) for k in x[2] if x[2][k] != y[2][k]] == []
