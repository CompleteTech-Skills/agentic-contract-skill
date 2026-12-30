"""Exercise the generator's documented output path contract."""

from __future__ import annotations

import configparser
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
GENERATOR = REPO_ROOT / "generate_contract.py"
CONFIG = REPO_ROOT / "config.ini"
PROJECT_ID = "SYNTHETIC-OUTPUT-CONTRACT-4729"


class ContractOutputTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = self.root / "config.ini"
        shutil.copyfile(CONFIG, self.config)
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(self.config, encoding="utf-8")
        parser["agreement"]["project_name"] = PROJECT_ID
        with self.config.open("w", encoding="utf-8") as stream:
            parser.write(stream)

    def run_generator(self, *args: str) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [sys.executable, str(GENERATOR), "--config", str(self.config), *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            result.returncode,
            0,
            msg=f"Generator failed ({result.returncode}).\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )
        return result

    def assert_pdf(self, path: Path) -> None:
        self.assertTrue(path.is_file(), f"Missing PDF: {path}")
        data = path.read_bytes()
        self.assertTrue(data, f"Empty PDF: {path}")
        self.assertTrue(data.startswith(b"%PDF-"), f"Missing PDF header: {path}")

    def assert_markdown(self, path: Path) -> None:
        self.assertTrue(path.is_file(), f"Missing Markdown: {path}")
        content = path.read_text(encoding="utf-8")
        self.assertGreater(len(content.strip()), 100, f"Markdown is not meaningfully filled: {path}")
        self.assertIn(PROJECT_ID, content)

    def test_default_markdown_and_envelope_are_next_to_custom_contract_pdf(self) -> None:
        contract = self.root / "defaults" / "custom-contract.pdf"
        self.run_generator("--out", str(contract))

        self.assert_pdf(contract)
        self.assert_markdown(contract.with_suffix(".md"))
        self.assert_pdf(contract.with_name("addressed_envelope.pdf"))
        self.assertEqual(sorted(p.name for p in contract.parent.iterdir()), [
            "addressed_envelope.pdf", "custom-contract.md", "custom-contract.pdf"
        ])

    def test_explicit_markdown_and_envelope_destinations_replace_defaults(self) -> None:
        contract = self.root / "overrides" / "custom-contract.pdf"
        markdown = self.root / "markdown" / "filled-source.md"
        envelope = self.root / "envelopes" / "custom-envelope.pdf"
        self.run_generator(
            "--out", str(contract), "--markdown-out", str(markdown), "--envelope-out", str(envelope)
        )

        self.assert_pdf(contract)
        self.assert_markdown(markdown)
        self.assert_pdf(envelope)
        self.assertFalse(contract.with_suffix(".md").exists())
        self.assertFalse(contract.with_name("addressed_envelope.pdf").exists())

    def test_config_can_disable_envelope_even_with_explicit_destination(self) -> None:
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(self.config, encoding="utf-8")
        parser["branding"]["envelope_enabled"] = "no"
        with self.config.open("w", encoding="utf-8") as stream:
            parser.write(stream)

        contract = self.root / "config-disabled" / "contract.pdf"
        envelope = self.root / "config-disabled" / "requested-envelope.pdf"
        self.run_generator("--out", str(contract), "--envelope-out", str(envelope))

        self.assert_pdf(contract)
        self.assert_markdown(contract.with_suffix(".md"))
        self.assertFalse(envelope.exists())
        self.assertFalse(contract.with_name("addressed_envelope.pdf").exists())

    def test_no_envelope_flag_skips_explicit_destination_with_config_enabled(self) -> None:
        contract = self.root / "flag-disabled" / "contract.pdf"
        envelope = self.root / "flag-disabled" / "requested-envelope.pdf"
        self.run_generator("--out", str(contract), "--envelope-out", str(envelope), "--no-envelope")

        self.assert_pdf(contract)
        self.assert_markdown(contract.with_suffix(".md"))
        self.assertFalse(envelope.exists())
        self.assertFalse(contract.with_name("addressed_envelope.pdf").exists())


if __name__ == "__main__":
    unittest.main()
