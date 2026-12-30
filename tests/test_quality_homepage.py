"""Offline regression tests for the ClawHub homepage repository check."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from scripts import validate_quality

ROOT = Path(__file__).resolve().parents[1]
SKILL_NAME = "agentic-contract-skill"


class QualityHomepageTests(unittest.TestCase):
    def test_supported_origins_for_actual_repository(self) -> None:
        for owner in ("CompleteTech-Skills", "CompleteTech-LLC"):
            with self.subTest(owner=owner):
                homepage = f"https://github.com/{owner}/{SKILL_NAME}"
                self.assertTrue(validate_quality.valid_skill_homepage(homepage, SKILL_NAME))

    def test_rejects_missing_or_other_homepages(self) -> None:
        invalid_homepages = (
            None,
            "",
            "https://github.com/CompleteTech-Skills/another-skill",
            "https://github.com.evil.example/CompleteTech-Skills/agentic-contract-skill",
            "https://github.com/Unrelated-Owner/agentic-contract-skill",
            "http://github.com/CompleteTech-Skills/agentic-contract-skill",
            123,
        )
        for homepage in invalid_homepages:
            with self.subTest(homepage=homepage):
                self.assertFalse(validate_quality.valid_skill_homepage(homepage, SKILL_NAME))

    def test_checkout_metadata_matches_readme_repository(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        match = re.search(r"(?m)^- Homepage: (https://github\.com/[^\s]+)$", readme)
        self.assertIsNotNone(match, "README.md must declare its GitHub homepage")
        assert match is not None
        homepage = match.group(1)
        repository = homepage.removeprefix("https://github.com/")

        manifest = json.loads((ROOT / "skill-package.json").read_text(encoding="utf-8"))
        openclaw = validate_quality.frontmatter()["metadata"]["openclaw"]
        self.assertEqual(manifest["repository"], repository)
        self.assertEqual(openclaw["homepage"], homepage)


if __name__ == "__main__":
    unittest.main()
