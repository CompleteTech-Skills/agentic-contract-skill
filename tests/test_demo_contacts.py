"""Verify demo configurations and committed examples share a reserved provider email."""

from __future__ import annotations

import configparser
import pathlib
import re
import unittest
import xml.etree.ElementTree as ET
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
RESERVED_DOMAINS = {"example.com", "example.org", "example.net"}


def _is_reserved_email(address: str) -> bool:
    if "@" not in address:
        return False
    domain = address.rsplit("@", 1)[1].lower()
    return domain in RESERVED_DOMAINS or domain.endswith((".example", ".test"))


def _read_ini(rel_paths: list[str]) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(interpolation=None)
    for rel in rel_paths:
        path = ROOT / rel
        with path.open("r", encoding="utf-8") as handle:
            parser.read_file(handle)
    return parser


def _provider_emails_from_markdown(rel_path: str) -> list[str]:
    text = (ROOT / rel_path).read_text(encoding="utf-8")
    provider_lines = [line for line in text.splitlines() if line.lstrip().startswith("| Provider |")]
    if not provider_lines:
        return []
    return EMAIL_RE.findall("\n".join(provider_lines))


def _provider_row_text_from_docx(rel_path: str) -> str:
    path = ROOT / rel_path
    with zipfile.ZipFile(path, "r") as archive:
        xml_bytes = archive.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    full_text = "".join(root.itertext())
    match = re.search(r"Provider\s*\|\s*(.*?)(?:Client\s*\||$)", full_text, re.DOTALL)
    return match.group(1) if match else ""


class DemoContactTests(unittest.TestCase):
    def test_base_demo_config_uses_reserved_provider_email(self) -> None:
        config = _read_ini(["config.ini"])
        provider_email = config.get("provider", "email").strip()
        self.assertTrue(
            _is_reserved_email(provider_email),
            "config.ini [provider] email must use a reserved example/test domain",
        )
        self.assertEqual(config.get("provider", "phone").strip(), "1-844-TECH-WIN")
        self.assertEqual(config.get("provider", "website").strip(), "https://complete.tech")

    def test_default_demo_markdown_matches_config(self) -> None:
        config = _read_ini(["config.ini"])
        expected = config.get("provider", "email").strip().lower()
        found = [e.lower() for e in _provider_emails_from_markdown("output/agentic_development_contract_demo.md")]
        self.assertEqual(len(found), 1, "Expected one Provider notice email in demo Markdown")
        self.assertTrue(
            _is_reserved_email(found[0]),
            "output/agentic_development_contract_demo.md provider email must be reserved",
        )
        self.assertEqual(found[0], expected)

    def test_northwind_config_and_markdown_agree_on_reserved_email(self) -> None:
        config = _read_ini(["config.ini", "examples/northwind_support_triage.ini"])
        expected = config.get("provider", "email").strip().lower()
        self.assertTrue(
            _is_reserved_email(expected),
            "Merged Northwind config [provider] email must use a reserved domain",
        )
        found = [e.lower() for e in _provider_emails_from_markdown("assets/examples/example.md")]
        self.assertEqual(len(found), 1, "Expected one Provider notice email in example Markdown")
        self.assertEqual(found[0], expected)

    def test_minimum_override_preserves_reserved_provider_email(self) -> None:
        config = _read_ini(["config.ini", "examples/minimum_client_override.ini"])
        provider_email = config.get("provider", "email").strip()
        self.assertTrue(
            _is_reserved_email(provider_email),
            "Merged minimum override [provider] email must use a reserved domain",
        )

    def test_example_docx_provider_email_and_xml_integrity(self) -> None:
        config = _read_ini(["config.ini", "examples/northwind_support_triage.ini"])
        expected = config.get("provider", "email").strip().lower()

        docx_path = ROOT / "assets/examples/example.docx"
        with zipfile.ZipFile(docx_path, "r") as archive:
            self.assertIsNone(archive.testzip(), "example.docx zip integrity check failed")
            xml_names = [name for name in archive.namelist() if name.endswith(".xml")]
            self.assertIn("word/document.xml", xml_names)
            for name in xml_names:
                text = "".join(ET.fromstring(archive.read(name)).itertext())
                for address in EMAIL_RE.findall(text):
                    self.assertTrue(
                        _is_reserved_email(address),
                        f"Non-reserved email domain found in {name}",
                    )

        provider_row = _provider_row_text_from_docx("assets/examples/example.docx")
        self.assertTrue(provider_row, "Provider notice row not found in example.docx")
        found = [e.lower() for e in EMAIL_RE.findall(provider_row)]
        self.assertEqual(len(found), 1, "Expected one Provider email in example.docx")
        self.assertEqual(found[0], expected)
        self.assertIn("1-844-TECH-WIN", provider_row)


if __name__ == "__main__":
    unittest.main()
