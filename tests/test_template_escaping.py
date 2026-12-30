"""Regression tests for the template and ReportLab escaping boundaries."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

from jinja2 import UndefinedError
from reportlab.platypus import Paragraph


GENERATOR_PATH = Path(__file__).resolve().parents[1] / "generate_contract.py"
SPEC = importlib.util.spec_from_file_location("contract_generator", GENERATOR_PATH)
assert SPEC and SPEC.loader
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)


class TemplateEscapingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.templates = Path(temp.name)
        self.company = 'Research & <Development> "Group"'
        self.context = {"client": {"company": self.company}}

    def render(self, filename, source="{{ client.company }}"):
        path = self.templates / filename
        path.write_text(source, encoding="utf-8")
        return generator.render_markdown(path, self.context)

    def test_html_and_xml_suffixes_escape_company_value(self):
        expected = "Research &amp; &lt;Development&gt; &#34;Group&#34;"
        for suffix in (".html", ".xml", ".html.j2", ".xml.j2"):
            with self.subTest(suffix=suffix):
                self.assertEqual(self.render("contract" + suffix), expected)

    def test_markdown_suffixes_preserve_company_value(self):
        for suffix in (".md", ".md.j2"):
            with self.subTest(suffix=suffix):
                self.assertEqual(self.render("contract" + suffix), self.company)

    def test_inline_markup_and_reportlab_preserve_literals_and_bold(self):
        source = 'Research & <Development> "Group" **bold**'
        markup = generator.inline_markup(source)
        self.assertEqual(
            markup,
            'Research &amp; &lt;Development&gt; "Group" <b>bold</b>',
        )

        paragraph = Paragraph(markup, generator.getSampleStyleSheet()["BodyText"])
        self.assertEqual(paragraph.getPlainText(), 'Research & <Development> "Group" bold')
        self.assertTrue(
            any(fragment.fontName.endswith("Bold") and fragment.text == "bold"
                for fragment in paragraph.frags)
        )

    def test_misspelled_variable_raises_strict_undefined(self):
        with self.assertRaisesRegex(UndefinedError, "'dict object' has no attribute 'compnay'"):
            self.render("contract.md.j2", "{{ client.compnay }}")


if __name__ == "__main__":
    unittest.main()
