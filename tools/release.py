#!/usr/bin/env python3
"""Make the release archive from a tag, so the archive and the code are the same commit by construction.

  python3 tools/release.py v1.0.0      → release/hacknyang-shared-foundation-1.0.0.tar.gz + .sha256

Refuses when VERSION at the tag differs or dist/ at the tag is not what src/ at the tag produces. The commit id is inside the archive:
  gunzip -c FILE | git get-tar-commit-id      Stdlib + git only."""
import hashlib
import io
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*a: str) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True).stdout


def main() -> int:
    if len(sys.argv) != 2 or not sys.argv[1].startswith("v"):
        print(__doc__)
        return 2
    tag, version = sys.argv[1], sys.argv[1][1:]
    commit = git("rev-parse", f"{tag}^{{commit}}").decode().strip()
    name = f"hacknyang-shared-foundation-{version}"
    tar = git("archive", "--format=tar", f"--prefix={name}/", commit)
    with tempfile.TemporaryDirectory() as d:
        with tarfile.open(fileobj=io.BytesIO(tar)) as t:
            t.extractall(d)                                  # our own commit
        top = Path(d) / name
        if (top / "VERSION").read_text().strip() != version:
            print(f"VERSION at {tag} is not {version}")
            return 1
        for cmd in (["tools/build.py", "--check"], ["-m", "unittest", "-q", "tests.test_static"]):
            r = subprocess.run([sys.executable, "-B", *cmd], cwd=top, capture_output=True, text=True)
            if r.returncode:
                print(r.stdout + r.stderr)
                return 1
    gz = subprocess.run(["gzip", "-n", "-9"], input=tar, capture_output=True, check=True).stdout
    out = ROOT / "release"
    out.mkdir(exist_ok=True)
    (out / f"{name}.tar.gz").write_bytes(gz)
    (out / f"{name}.tar.gz.sha256").write_text(f"{hashlib.sha256(gz).hexdigest()}  {name}.tar.gz\n")
    print(f"{tag} = {commit}\nrelease/{name}.tar.gz  {len(gz) // 1024} KB\nsha256 {hashlib.sha256(gz).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
