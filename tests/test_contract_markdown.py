"""Synthetic regressions for the Markdown forms supported by SKILL.md."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.platypus import ListFlowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table

GENERATOR = Path(__file__).resolve().parents[1] / "generate_contract.py"
SPEC = importlib.util.spec_from_file_location("contract_generator", GENERATOR)
assert SPEC and SPEC.loader
contract = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(contract)


class ContractMarkdownTests(unittest.TestCase):
    def test_supported_markdown_blocks_and_pdf_render(self):
        markdown = """# Agreement Title
Opening paragraph ends here.
## 1. Scope
Second paragraph ends at the next marker.
### Details
Bold **important** text.
- First item
- Second item
> First quoted line
> Second quoted line
| Item | Term |
| --- | --- |
| Review | Required |
[PAGE_BREAK]
After the page break.
"""
        pal = contract.palette({})
        styles = contract.make_styles(pal)
        story = contract.markdown_to_story(markdown, {}, styles, 6.5 * inch, pal)

        self.assertEqual(
            [type(block) for block in story],
            [Paragraph, Spacer, Paragraph, Paragraph, Paragraph, Paragraph,
             Paragraph, ListFlowable, Spacer, Table, Table, Spacer, PageBreak,
             Paragraph],
        )
        self.assertEqual(story[0].style.name, styles["Title"].name)
        self.assertEqual(story[3].style.name, styles["Heading2"].name)
        self.assertIn("01", story[3].getPlainText())
        self.assertEqual(story[5].style.name, styles["Heading3"].name)
        self.assertEqual(story[4].getPlainText(), "Second paragraph ends at the next marker.")
        self.assertIn("<b>important</b>", story[6].text)
        self.assertEqual(len(story[7]._flowables), 2)

        callout = story[9]
        self.assertIsInstance(callout, Table)
        callout_text = callout._cellvalues[0][0].getPlainText()
        self.assertEqual(callout_text, "First quoted line Second quoted line")
        table = story[10]
        self.assertEqual(len(table._cellvalues), 2)
        self.assertEqual(
            [[cell.getPlainText() for cell in row] for row in table._cellvalues],
            [["Item", "Term"], ["Review", "Required"]],
        )
        self.assertIsInstance(story[12], PageBreak)
        self.assertEqual(story[13].getPlainText(), "After the page break.")

        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "markdown.pdf"
            doc = SimpleDocTemplate(str(output), pagesize=LETTER)
            doc.build(story)
            self.assertGreater(output.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
