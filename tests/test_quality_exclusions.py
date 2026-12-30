"""Tests for ClawHub's protective filename exclusions."""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import validate_quality


SENSITIVE_NAMES = (
    ".env",
    ".env.production",
    "secrets.json",
    "service_secret.ini",
    "service_local.ini",
)


class QualityExclusionTests(unittest.TestCase):
    def make_tree(self, root: Path) -> None:
        for name in SENSITIVE_NAMES:
            (root / name).touch()
            nested = root / "nested"
            nested.mkdir(exist_ok=True)
            (nested / name).touch()
        (root / "examples").mkdir()
        (root / "examples" / "ordinary.ini").touch()
        (root / "nested" / "ordinary.ini").touch()

    def candidates(self, root: Path, patterns: list[str]) -> set[str]:
        with patch.object(validate_quality, "ROOT", root):
            return {
                path.relative_to(root).as_posix()
                for path in validate_quality.publish_candidate_files(patterns)
            }

    def assert_sensitive_excluded(self, candidates: set[str]) -> None:
        for name in SENSITIVE_NAMES:
            self.assertNotIn(name, candidates)
            self.assertNotIn(f"nested/{name}", candidates)
        self.assertIn("examples/ordinary.ini", candidates)
        self.assertIn("nested/ordinary.ini", candidates)

    def test_checked_in_ignore_rules_exclude_sensitive_names(self) -> None:
        checked_in_ignore = validate_quality.ROOT / ".clawhubignore"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_tree(root)
            ignore_text = checked_in_ignore.read_text(encoding="utf-8")
            (root / ".clawhubignore").write_text(ignore_text, encoding="utf-8")
            with patch.object(validate_quality, "ROOT", root):
                patterns = validate_quality.ignore_patterns()
            self.assert_sensitive_excluded(self.candidates(root, patterns))

    def test_fallback_rules_exclude_sensitive_names(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_tree(root)
            with patch.object(validate_quality, "ROOT", root):
                patterns = validate_quality.ignore_patterns()
            self.assert_sensitive_excluded(self.candidates(root, patterns))

    def test_each_sensitive_pattern_is_required(self) -> None:
        required_patterns = (
            "*.png",
            "*.pdf",
            "*.docx",
            "*.ttf",
            "preview/",
            "output/",
            ".env",
            ".env.*",
            "secrets.json",
            "*_secret.ini",
            "*_local.ini",
            "*.tmp",
        )
        for missing in required_patterns:
            with self.subTest(missing=missing), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / "SKILL.md").write_text("---\n---\n", encoding="utf-8")
                (root / "CLAW_HUB_PUBLISHING.md").touch()
                patterns = [
                    "*.png", "*.pdf", "*.docx", "*.ttf", "preview/", "output/", ".env", "*.tmp",
                    ".env.*", "secrets.json", "*_secret.ini", "*_local.ini",
                ]
                patterns.remove(missing)
                (root / ".clawhubignore").write_text("\n".join(patterns), encoding="utf-8")
                with patch.object(validate_quality, "ROOT", root), patch.object(
                    validate_quality, "frontmatter", return_value={
                        "name": "test-skill",
                        "description": "test",
                        "version": "1.0.0",
                        "metadata": {"openclaw": {
                            "skillKey": "test-skill",
                            "homepage": "https://github.com/CompleteTech-LLC/test-skill",
                        }},
                    }
                ), patch.object(validate_quality, "iter_files", return_value=[]):
                    message = re.escape(f"missing required exclusion: {missing}")
                    with self.assertRaisesRegex(RuntimeError, message):
                        validate_quality.validate_clawhub_bundle()

    def test_missing_ignore_file_is_rejected_in_checkout(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".git").mkdir()
            with patch.object(validate_quality, "ROOT", root):
                with self.assertRaisesRegex(RuntimeError, r"\.clawhubignore is required"):
                    validate_quality.ignore_patterns()


if __name__ == "__main__":
    unittest.main()
