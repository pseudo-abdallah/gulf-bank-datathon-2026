"""Keep private handover files out of the Git tree and check documentation links."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_tracked_file_types():
    listing = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    paths = listing.decode().strip("\0").split("\0")
    allowed = {
        ".gitignore",
        ".gitattributes",
        "byteme/artifacts.json",
        ".github/workflows/checks.yml",
        "dashboard/demo.js",
        "dashboard/dashboard.js",
        "dashboard/index.html",
        "tests/dashboard.cjs",
    }
    assert "README.md" in paths
    for name in paths:
        path = ROOT / name
        if name in allowed:
            continue
        assert not set(Path(name).parts) & {"work", "data", ".models", "models", "outputs", ".env"}
        assert (
            path.suffix in {".md", ".py", ".css"}
            or re.fullmatch(r"requirements(-dev|-fraud)?\.txt", name)
            or re.fullmatch(r"docs/images/(award\.svg|(credit|fraud|overview)\.png)", name)
        ), name


def test_local_document_links():
    for path in [ROOT / "README.md", *ROOT.glob("docs/*.md")]:
        for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf8")):
            if link.startswith(("https://", "#")):
                continue
            target = (path.parent / link.split("#")[0]).resolve()
            assert target.is_relative_to(ROOT) and target.exists(), link
