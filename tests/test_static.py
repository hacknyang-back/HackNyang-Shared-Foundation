"""Checks that need nothing but Python 3.10+: run on a fresh clone with  python3 -m unittest tests.test_static"""
import gzip
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import check_contrast  # noqa: E402

HADS = ROOT / "tests/fixtures/hads-1.0.0"
SHIPPED = [p for d in ("src", "dist") for p in (ROOT / d).rglob("*") if p.is_file()]
BUDGET = {"hn-foundation.css": (60_000, 11_500), "hn-foundation.js": (44_000, 15_500), "hn-tokens.css": (8_500, 2_700)}      # raw, gzip -9


def nocomment(s: str) -> str:
    return re.sub(r"/\*.*?\*/", "", s, flags=re.S)


def run(*a, cwd=ROOT):
    return subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, cwd=cwd)


class Build(unittest.TestCase):
    def test_dist_is_what_src_produces(self):
        r = run("tools/build.py", "--check")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_size_budget(self):
        for f, (raw, gz) in BUDGET.items():
            b = (ROOT / "dist" / f).read_bytes()
            self.assertLessEqual(len(b), raw, f)
            self.assertLessEqual(len(gzip.compress(b, 9)), gz, f + " gzip")

    def test_tokens_json_follows_the_cascade(self):
        m = json.loads((ROOT / "dist/tokens.json").read_text())["modes"]
        self.assertEqual(sorted(m), ["classic-dark", "classic-light", "ember-dark", "ember-light"])
        self.assertEqual([m[k]["bg-page"] for k in sorted(m)], ["#0b0b0d", "#e9e8ec", "#151311", "#eeebe6"])
        self.assertEqual(m["ember-dark"]["r-panel"], "20px")
        self.assertNotIn("var(", json.dumps(m))


class Neutral(unittest.TestCase):
    """Nothing of LAC, no product, no server: what may never be in the package."""
    FORBIDDEN = {
        "LAC API, header, event, key or class": r"/api/|X-LAC|X-CSRF|['\"`]lac[.:]|\blac-|lac/static|lac\.core|\.wm-a",
        "privileged or system code": r"\bsudo\b|systemctl|systemd|/usr/local|/etc/|subprocess|lac-helper|sudoers|polkit",
        "network access": r"fetch\((?!url, \{ signal \}\))|XMLHttpRequest|WebSocket|EventSource|sendBeacon|https?://(?!www\.w3\.org/2000/svg)",
        "mascot or product asset": r"prompt-\d|Prompt\b|\.png|#059669|#34d399",
        "HTML from strings or code from strings": r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function",
        "secrets": r"password|passwd|BEGIN [A-Z ]*PRIVATE KEY|ghp_|github_pat_|api[_-]?key",
    }

    def test_shipped_files(self):
        for p in SHIPPED:
            s = p.read_text()
            code = nocomment(s)
            if p.suffix == ".js":
                code = re.sub(r"(?<!:)//[^\n]*", "", code)
            for what, rx in self.FORBIDDEN.items():
                hit = re.search(rx, code)
                self.assertIsNone(hit, f"{p.relative_to(ROOT)}: {what}: {hit and hit[0]}")

    def test_no_binary_besides_the_fonts(self):
        ls = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], capture_output=True, text=True, cwd=ROOT)
        files = [ROOT / f for f in ls.stdout.split("\n") if f] if ls.returncode == 0 and ls.stdout else [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
        odd = [str(p.relative_to(ROOT)) for p in files if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".db", ".sqlite", ".pem", ".key", ".env"} or (p.suffix == ".woff2" and p.parent.name != "fonts")]
        self.assertEqual(odd, [])

    def test_only_four_modes(self):
        self.assertIn("DESIGNS = ['ember', 'classic']", (ROOT / "src/js/hn-look.js").read_text())
        for p in SHIPPED:
            if p.suffix == ".css":
                self.assertNotIn("orbit", p.read_text().lower(), p.name)
                self.assertLessEqual(set(re.findall(r'data-design="(\w+)"', p.read_text())), {"ember"}, p.name)


class Css(unittest.TestCase):
    def test_no_colour_literals_outside_tokens(self):
        for p in (ROOT / "src/css").glob("*.css"):
            if "tokens" not in p.name:
                self.assertEqual(re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(", nocomment(p.read_text())), [], p.name)

    def test_every_token_used_is_defined(self):
        css = "".join(nocomment(p.read_text()) for p in (ROOT / "src/css").glob("*.css"))
        self.assertEqual(set(re.findall(r"var\((--hn-[\w-]+)", css)) - set(re.findall(r"(--hn-[\w-]+)\s*:", css)), set())

    def test_state_and_brand_colours_are_not_set_by_a_layout(self):
        s = nocomment((ROOT / "src/css/hn-tokens-modes.css").read_text())
        self.assertEqual(re.findall(r"--hn-(?:ok|warn|err|info|perm|brand)(?:-[\w]+)?\s*:", s), [])

    def test_ember_rules_cannot_reach_classic(self):
        s = re.sub(r"@media[^{]*\{", "", nocomment((ROOT / "src/css/hn-ember.css").read_text()))
        for sel in re.findall(r"([^{}]+)\{[^{}]*\}", s):
            for one in re.split(r",(?![^(]*\))", sel):
                self.assertTrue(one.strip().startswith('[data-design="ember"]'), one.strip())

    def test_contrast_of_all_modes_and_sample_brands(self):
        for brand in (None, ROOT / "examples/brands/sample-a.css", ROOT / "examples/brands/sample-b.css"):
            self.assertEqual(check_contrast.check(brand)[0], [])

    def test_the_contrast_check_refuses_a_bad_brand(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.css"
            p.write_text(':root, [data-theme="light"] { --hn-brand: #ffee88; --hn-brand-text: #ffee88; --hn-ok: #ff0000; }')
            bad = " ".join(check_contrast.check(p)[0])
        self.assertIn("--hn-ok does not belong", bad)
        self.assertIn("brand-text on bg-panel", bad)


class Hads(unittest.TestCase):
    def test_reused_files_are_the_originals(self):
        for a, b in (("src/css/hn-tokens.css", "css/hn-tokens.css"), ("src/css/hn-components.css", "css/hn-components.css"), ("src/css/hn-fonts.css", "css/hn-fonts.css"), ("src/css/brands/_template.css", "css/brands/_template.css"), ("src/js/hn-gauge.js", "js/hn-gauge.js")):
            self.assertEqual((ROOT / a).read_bytes(), (HADS / b).read_bytes(), a)

    def test_the_gauge_differs_only_in_its_transition(self):
        a, b = ((p / "hn-gauge.css").read_text().splitlines() for p in (ROOT / "src/css", HADS / "css"))
        self.assertEqual([("transition" in x) for x, y in zip(a, b) if x != y], [True])


class Vendor(unittest.TestCase):
    def test_copy_check_edit_update(self):
        with tempfile.TemporaryDirectory() as d:
            to = Path(d) / "static/hn"
            to.mkdir(parents=True)
            (to / "product.css").write_text("own")
            self.assertEqual(run("tools/vendor.py", to, "--no-fonts").returncode, 0)
            self.assertEqual(run("tools/vendor.py", to, "--check").returncode, 0)
            css = to / "dist/hn-foundation.css"
            css.write_text(css.read_text() + "/* edit */")
            self.assertEqual(run("tools/vendor.py", to, "--check").returncode, 1)
            self.assertIn("edited by hand", run("tools/vendor.py", to, "--no-fonts").stdout)
            self.assertTrue(css.read_text().endswith("/* edit */"))
            self.assertEqual((to / "product.css").read_text(), "own")
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "LICENSE").write_text("the product's own")
            self.assertEqual(run("tools/vendor.py", d, "--no-fonts").returncode, 1)
            self.assertEqual([p.name for p in Path(d).iterdir()], ["LICENSE"])


if __name__ == "__main__":
    unittest.main()
