#!/usr/bin/env python3
"""Copy the foundation into a product, or check the copy. Copies only; a product's own files are never touched.

  python3 tools/vendor.py /path/product/static/hn             dist/ fonts/ LICENSE NOTICE + hn-foundation.lock.json
  python3 tools/vendor.py /path/product/static/hn --no-fonts  when the product already serves the two fonts
  python3 tools/vendor.py /path/product/static/hn --check     exit 1 if a file was edited, removed or belongs to another version

Updating refuses to overwrite a vendored file that was edited by hand: the change belongs in the product's CSS or in this repository. Stdlib only."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = "hn-foundation.lock.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def commit() -> str | None:
    r = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True) if (ROOT / ".git").exists() else None
    return r.stdout.strip() if r and r.returncode == 0 else None


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if len(args) != 1:
        print(__doc__)
        return 2
    to, version = Path(args[0]).resolve(), (ROOT / "VERSION").read_text().strip()
    if to == ROOT or ROOT in to.parents:
        print("the target must be in the product, not in this repository")
        return 2
    lock = json.loads((to / LOCK).read_text()) if (to / LOCK).exists() else None
    edited = [f for f, h in (lock or {"files": {}})["files"].items() if (to / f).exists() and sha(to / f) != h]
    gone = [f for f in (lock or {"files": {}})["files"] if not (to / f).exists()]
    if "--check" in sys.argv:
        bad = ["no " + LOCK] if not lock else [f"edited: {f}" for f in edited] + [f"missing: {f}" for f in gone] + ([f"version {lock['version']}, this repository is {version}"] if lock["version"] != version else [])
        print("\n".join(bad) or f"v{version}: {len(lock['files'])} files unchanged")
        return bool(bad)
    if edited:
        print("edited by hand, not overwritten:", *edited, sep="\n  ")
        return 1
    files = [p for d in ("dist", "fonts") if not (d == "fonts" and "--no-fonts" in sys.argv) for p in sorted((ROOT / d).rglob("*")) if p.is_file()] + [ROOT / "LICENSE", ROOT / "NOTICE"]
    clash = [str(p.relative_to(ROOT)) for p in files if (to / p.relative_to(ROOT)).exists() and str(p.relative_to(ROOT)) not in (lock or {"files": {}})["files"]]
    if clash:
        print("already there and not from this package, nothing copied:", *clash, sep="\n  ")
        return 1
    new = {str(p.relative_to(ROOT)): sha(p) for p in files}
    for rel in set((lock or {"files": {}})["files"]) - set(new):
        (to / rel).unlink(missing_ok=True)
    for p in files:
        dst = to / p.relative_to(ROOT)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst)
    (to / LOCK).write_text(json.dumps({"package": "hacknyang-shared-foundation", "version": version, "commit": commit(), "files": new}, indent=1) + "\n")
    print(f"v{version}: {len(new)} files in {to}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
