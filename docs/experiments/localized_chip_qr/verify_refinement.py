"""Verify review links, exact displayed pixels and frozen labels; prepare a synthetic UI fixture."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageChops

from refinement_review import render


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()
        self.sections = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article" and "data-source" in attrs:
            self.sections += 1
        location = attrs.get("src") if tag in ("script", "img") else attrs.get("href") if tag == "a" else None
        if location:
            url = urlsplit(location)
            assert not url.scheme and not url.netloc
            if url.path:
                self.links.add(url.path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--prior", type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    report = json.loads((root / "refinement-results.json").read_text(encoding="utf-8"))
    prior = json.loads((args.prior / "localized-results.json").read_text(encoding="utf-8"))
    original_rows = {r["sample"]: r for r in prior["sources"]}
    links = Assets()
    links.feed((root / "index.html").read_text(encoding="utf-8"))
    assert links.sections == len(original_rows) == report["uniqueSources"] == 15
    for link in links.links:
        target = (root / link).resolve()
        assert target.is_relative_to(root) and target.is_file(), link
    exact_crops = 0
    for row in report["sources"]:
        old = original_rows[row["sample"]]
        assert old["sourceSha256"] == row["sourceSha256"]
        assert set(row["candidates"]) == {c["id"] for c in old["candidates"]}
        if row["sourceSha256"] in report["confirmedLabelsBySourceSha256"]:
            assert row["proposal"]["decision"] == old["combined"]["decision"]
        for candidate in row["visualCandidates"]:
            directory = root / row["sample"] / candidate
            source = next(c for c in old["candidates"] if c["id"] == candidate)
            with Image.open(source["sourceCandidatePath"]) as existing, \
                    Image.open(directory / "normalized.png") as normalized, \
                    Image.open(directory / "original-crop.png") as crop:
                assert existing.size == normalized.size == (1600, 1000)
                assert not ImageChops.difference(existing.convert("RGB"), normalized).getbbox()
                assert crop.size == (410, 340)
                assert not ImageChops.difference(existing.convert("RGB").crop((90, 250, 500, 590)), crop).getbbox()
                exact_crops += 1
    assert report["candidateCount"] == 194 and report["summary"]["confirmedPreserved"] == 7
    fixture = root / "browser-test"
    fixture.mkdir()
    row = {"sample": "synthetic-1", "sourceSha256": "synthetic", "previous": "Unknown",
           "failureAnalysis": "Synthetic review fixture; no real source.",
           "proposal": {"decision": "QR-type", "ownerRegressionPinned": False, "reason": "Synthetic proposal",
                        "experimentalUngatedByOwnerBaseline": "QR-type"},
           "visualCandidates": [], "candidates": {}}
    render(fixture, {"sources": [row], "summary": report["summary"], "methodComparison": []})
    result = {"uniqueLocalAssets": len(links.links), "exactSearchCrops": exact_crops,
              "uniqueSources": links.sections, "candidates": 194, "confirmedPreserved": 7}
    with (root / "verification.json").open("x", encoding="utf-8") as file:
        json.dump(result, file, indent=2)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
