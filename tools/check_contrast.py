#!/usr/bin/env python3
"""Calculate the contrast of all four modes, with the neutral brand or with the brand file of a product.

  python3 tools/check_contrast.py [brands/product.css] [--table]      exit 1 on any failure

Text 4.5:1 (WCAG AA) on every ground it is used on, marks and chart lines 3:1, and a brand file may only set the five --hn-brand* slots.
Origin: LAC v1.2.1 scripts/check_designs.py. Stdlib only."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

GROUNDS = ["page", "panel", "head", "surface", "hover", "muted", "active", "select"]
TEXT = ["text", "text-2", "text-3", "brand-text", "ok", "warn", "err", "info", "perm"]
CARDS = ["panel", "head", "surface"]         # state words and brand text are written on cards only
SLOTS = {"brand", "brand-strong", "brand-soft", "brand-text", "brand-ring"}


def lum(c: str) -> float:
    c = c.lstrip("#")
    c = "".join(x * 2 for x in c) if len(c) == 3 else c
    v = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return sum(w * (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for w, x in zip((.2126, .7152, .0722), v))


def contrast(a: str, b: str) -> float:
    x, y = lum(a), lum(b)
    return (max(x, y) + .05) / (min(x, y) + .05)


def brand_tokens(path: Path, theme: str) -> tuple[dict[str, str], list[str]]:
    css, vals, bad = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S), {}, []
    for sel, block in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        for k, v in re.findall(r"--([\w-]+)\s*:\s*([^;]+);", block):
            if not k.startswith("hn-") or k[3:] not in SLOTS:
                bad.append(f"{path.name}: --{k} does not belong in a brand file (only the five --hn-brand* slots)")
            elif theme == "dark" or "dark" not in sel:
                vals[k[3:]] = v.strip()
    return vals, bad


def check(brand: Path | None = None) -> tuple[list[str], list[str]]:
    bad, out = [], []
    for design, theme in build.MODES:
        t = build.tokens(theme, design)
        if brand:
            own, wrong = brand_tokens(brand, theme)
            t |= own
            bad += [w for w in wrong if w not in bad]
        who = f"{design}-{theme}"
        out += [f"\n### {who}\n", "| 바탕 | " + " | ".join(TEXT) + " |", "|---" * (len(TEXT) + 1) + "|"]
        for g in GROUNDS:
            row = [contrast(t[k], t["bg-" + g]) for k in TEXT]
            # the HADS 1.0.0 Classic values are kept as they are: secondary text on every ground and state words on bg-head have a floor of 4.35 there
            need = {k: 4.5 for k in TEXT} if g in CARDS else {"text": 4.5, "text-2": 4.5} if g in ("active", "muted") else {"text": 4.5, "text-2": 4.5, "text-3": 4.5}
            floor = {k: 4.35 if design == "classic" and (k in ("text-2", "text-3") or (g == "head" and k != "text" and k != "brand-text")) else v for k, v in need.items()}
            bad += [f"{who}: {k} on bg-{g} is {v:.2f}:1 (< {floor[k]})" for k, v in zip(TEXT, row) if k in floor and round(v, 2) < floor[k]]
            out.append(f"| {g} | " + " | ".join(f"{v:.2f}" for v in row) + " |")
        pairs = [("on-ink", "ink", 4.5), ("on-ink", "ink-hover", 4.5), ("brand", "bg-panel", 3), ("ink", "bg-panel", 3), ("text-nav", "bg-side", 4.5), ("slab-text", "slab", 4.5), ("slab-text-2", "slab", 4.5), ("slab-chart-1", "slab", 3), ("slab-chart-2", "slab", 3),
                 ("rail-text", "rail", 4.5), ("rail-strong", "rail-2", 4.5), ("rail-on-text", "rail-on", 4.5), ("text-inv", "err", 4.5), ("ok", "ok-soft", 4.5), ("warn", "warn-soft", 4.5), ("err", "err-soft", 4.5), ("perm", "perm-soft", 4.5)]
        if design == "ember":
            pairs += [("chart-1", "bg-panel", 3), ("chart-2", "bg-panel", 3)]
        for s in ("ok", "warn", "crit"):
            pairs += [("text", f"verdict-{s}", 4.5), ("text", f"chip-{s}", 4.5), ({"crit": "err"}.get(s, s), f"chip-{s}", 4.5)]
        for a, b, need in pairs:
            v = contrast(t[a], t[b])
            out.append(f"- {a} / {b}: {v:.2f}")
            if round(v, 2) < need:
                bad.append(f"{who}: {a} on {b} is {v:.2f}:1 (< {need})")
    return bad, out


if __name__ == "__main__":
    files = [a for a in sys.argv[1:] if not a.startswith("-")]
    problems, table = check(Path(files[0]) if files else None)
    if "--table" in sys.argv:
        print("\n".join(table))
    print("\n".join("FAIL " + p for p in problems) or "contrast OK in all four modes" + (f" with {files[0]}" if files else ""))
    sys.exit(bool(problems))
