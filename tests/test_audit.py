"""The audit tool passes a good page and finds each mistake of a bad one."""
import sys

from conftest import ROOT

sys.path.insert(0, str(ROOT / "tools"))
from audit_page import audit  # noqa: E402


def test_good_page(chromium):
    r = audit(chromium, (ROOT / "examples/product-a.html").as_uri(), "sample-a", ["#/dashboard", "#/states", "#/nodes"], seconds=3)
    assert r["failed"] == [] and r["requests"]["hidden"] == 0 and {"data", "interactive", "fcp"} <= set(r["start_ms_median_of_5"])


def test_bad_page(chromium, url):
    said = "\n".join(audit(chromium, url + "/tests/bad-page.html", "bad", ["#/a", "#/b"], seconds=2)["failed"])
    for word in ("px wide", "control without a name", "a hidden tab made", "listeners behind"):
        assert word in said, word
