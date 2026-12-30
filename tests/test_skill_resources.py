"""Validate SKILL.md frontmatter, local resource links, and key documentation sections."""

from __future__ import annotations

import re
import unittest
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import yaml

from scripts import validate_quality

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = REPO_ROOT / "SKILL.md"
FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.DOTALL)
FENCED_CODE_RE = re.compile(r"```.*?```|~~~.*?~~~", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
MARKDOWN_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
WIN_DRIVE_RE = re.compile(r"^[A-Za-z]:[/\\]")


def parse_frontmatter(text: str) -> dict[str, Any]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise AssertionError("SKILL.md must begin with YAML frontmatter delimited by ---")
    data = yaml.safe_load(match.group(1))
    if not isinstance(data, dict):
        raise AssertionError("SKILL.md frontmatter must parse to a YAML mapping")
    return data


def strip_code(markdown: str) -> str:
    without_fences = FENCED_CODE_RE.sub("", markdown)
    return INLINE_CODE_RE.sub("", without_fences)


def extract_link_target(raw_destination: str) -> str:
    dest = raw_destination.strip()
    if dest.startswith("<") and ">" in dest:
        return dest[1 : dest.index(">")].strip()
    # Drop optional Markdown link title after whitespace.
    return dest.split()[0] if dest else ""


def extract_local_links(markdown: str) -> list[str]:
    targets: list[str] = []
    for raw in MARKDOWN_LINK_RE.findall(strip_code(markdown)):
        target = extract_link_target(raw)
        if not target or target.startswith("#"):
            continue
        if target.lower().startswith(("http://", "https://", "mailto:")):
            continue
        targets.append(target)
    return targets


def is_generated_output_path(target: str) -> bool:
    clean = unquote(target.split("#", 1)[0].split("?", 1)[0]).replace("\\", "/")
    return clean.startswith("output/")


def validate_local_links(markdown: str, root: Path) -> list[str]:
    errors: list[str] = []
    root_resolved = root.resolve()
    for target in extract_local_links(markdown):
        if is_generated_output_path(target):
            continue
        raw_path = unquote(target.split("#", 1)[0].split("?", 1)[0])
        if raw_path.startswith(("/", "//")) or WIN_DRIVE_RE.match(raw_path) or SCHEME_RE.match(raw_path):
            errors.append(f"non-relative local link: {target}")
            continue
        resolved = (root_resolved / raw_path).resolve()
        try:
            resolved.relative_to(root_resolved)
        except ValueError:
            errors.append(f"link escapes repository root: {target}")
            continue
        if not resolved.exists():
            errors.append(f"missing local link target: {target}")
    return errors


def package_name(spec: str) -> str:
    return re.split(r"[<>=!~]", spec, 1)[0].strip().lower()


class SkillResourcesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = SKILL_PATH.read_text(encoding="utf-8")
        cls.frontmatter = parse_frontmatter(cls.text)
        cls.body = FRONTMATTER_RE.sub("", cls.text, count=1)

    def test_frontmatter_core_and_openclaw_metadata(self) -> None:
        data = self.frontmatter
        self.assertEqual(data.get("name"), "agentic-contract-skill")
        version = str(data.get("version", ""))
        self.assertEqual(version, "1.0.9")
        self.assertRegex(version, SEMVER_RE)

        metadata = data.get("metadata")
        if not isinstance(metadata, dict):
            self.fail("SKILL.md metadata must be a mapping")
        self.assertEqual(metadata.get("author"), "CompleteTech LLC")

        tags = metadata.get("tags")
        if not isinstance(tags, list):
            self.fail("SKILL.md metadata tags must be a list")
        self.assertTrue(1 <= len(tags) <= 5, f"expected 1-5 tags, got {len(tags)}")
        self.assertTrue(all(isinstance(t, str) and t.strip() for t in tags))
        self.assertEqual(len(set(tags)), len(tags), "tags should be unique")

        openclaw = metadata.get("openclaw")
        if not isinstance(openclaw, dict):
            self.fail("SKILL.md OpenClaw metadata must be a mapping")
        self.assertEqual(openclaw.get("skillKey"), data.get("name"))
        self.assertTrue(validate_quality.valid_skill_homepage(openclaw.get("homepage"), data.get("name")))

        bins = (openclaw.get("requires") or {}).get("bins") or []
        self.assertIn("python3", bins)

        installs = openclaw.get("install") or []
        installed_packages = {package_name(str(item.get("package", ""))) for item in installs if isinstance(item, dict)}
        for required in ("pyyaml", "reportlab", "jinja2"):
            self.assertIn(required, installed_packages)

    def test_frontmatter_description_is_concise_and_bounded(self) -> None:
        description = str(self.frontmatter.get("description", "")).strip()
        self.assertTrue(50 <= len(description) < 150, f"description length {len(description)} must be 50-149 chars")
        lowered = description.lower()
        self.assertTrue(
            "not for" in lowered or "do not use" in lowered,
            "description should include a brief negative trigger",
        )

    def test_local_resource_links_exist_in_checkout(self) -> None:
        links = extract_local_links(self.body)
        expected_links = {
            "generate_contract.py",
            "scripts/validate_package.py",
            "references/agentic_development_agreement.md",
            "config.ini",
            "client_config.example.ini",
            "examples/minimum_client_override.ini",
            "examples/northwind_support_triage.ini",
            "requirements.txt",
        }
        missing_expected = expected_links - set(links)
        self.assertEqual(missing_expected, set(), f"SKILL.md missing expected resource links: {sorted(missing_expected)}")
        self.assertEqual(validate_local_links(self.body, REPO_ROOT), [])

    def test_required_sections_and_guidance_present(self) -> None:
        lowered = self.body.lower()
        for heading in ("## purpose", "## prerequisites", "## limitations", "## troubleshooting"):
            self.assertIn(heading, lowered, f"missing required heading: {heading}")

        self.assertIn("do not use for", lowered)
        self.assertIn("run_script", self.body)
        self.assertIn("pseudocode", lowered)
        self.assertIn("checkout validation", lowered)
        self.assertIn("assets/logo.png", self.body)
        self.assertIn("monogram", lowered)
        self.assertIn("CT", self.body)
        self.assertIn("text-only", lowered)
        self.assertIn("tbd", lowered)
        self.assertIn("not legal advice", lowered)
        self.assertIn("strictundefined", lowered)
        self.assertIn("missing config file", lowered)
        self.assertIn("modulenotfounderror", lowered)
        self.assertIn("undefinederror", lowered)

    def test_example_outputs_are_fresh_and_not_committed_demos(self) -> None:
        self.assertNotIn("agentic_development_contract_demo.pdf", self.body)
        self.assertNotIn("agentic_development_contract_demo.md", self.body)
        self.assertNotIn("output/addressed_envelope.pdf", self.body)

    def test_link_validator_ignores_code_and_generated_outputs_and_catches_bad_links(self) -> None:
        sample = (
            "[Example](output/new-draft.pdf)\n"
            "`[Ignored](missing-inline.md)`\n"
            "```markdown\n[Ignored](missing-fenced.md)\n```\n"
            "[Web](https://example.com) [Anchor](#section)\n"
            "[Missing](does-not-exist.md) [Escape](../outside.md) [Abs](/etc/passwd)\n"
        )
        errors = validate_local_links(sample, REPO_ROOT)
        self.assertEqual(len(errors), 3)
        self.assertTrue(any("does-not-exist.md" in e for e in errors))
        self.assertTrue(any("../outside.md" in e for e in errors))
        self.assertTrue(any("/etc/passwd" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
