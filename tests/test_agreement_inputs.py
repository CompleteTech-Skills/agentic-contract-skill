"""Agreement input and rendering regressions using temporary synthetic INIs."""

import importlib.util
import tempfile
import unittest
from pathlib import Path


GENERATOR_PATH = Path(__file__).resolve().parents[1] / "generate_contract.py"
SPEC = importlib.util.spec_from_file_location("generate_contract", GENERATOR_PATH)
assert SPEC and SPEC.loader
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)


class AgreementInputTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)

    def write_ini(self, name, text):
        path = self.directory / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_later_overrides_replace_selected_values_and_preserve_base_terms(self):
        base = self.write_ini(
            "base.ini",
            """[client]
legal_name = Base Client GmbH
entity_type = Corporation
state_of_formation = Oregon

[agreement]
title = Synthetic Services Agreement
project_name = Base Project
fee_type = Fixed fee
fee_amount = USD 10,000
payment_terms = Net 30
governing_law = Oregon
term = Base term remains in force for the project.

[agentic_development]
human_in_loop = Base review policy
excluded_uses = Base exclusions
evaluation_plan = Base evaluation plan
""",
        )
        override = self.write_ini(
            "override.ini",
            """[client]
legal_name = Client Révisé Ltd.

[agreement]
fee_amount = 25% at acceptance
payment_terms = Net 15 from invoice
governing_law = Washington

[agentic_development]
human_in_loop = Human approval required before external actions
excluded_uses = No medical use or autonomous hiring
""",
        )

        config = generator.read_config([base, override])
        context = generator.build_context(config)
        rendered = generator.render_markdown(generator.DEFAULT_TEMPLATE, context)

        self.assertEqual(context["client"]["legal_name"], "Client Révisé Ltd.")
        self.assertEqual(context["agreement"]["fee_amount"], "25% at acceptance")
        self.assertEqual(context["agreement"]["payment_terms"], "Net 15 from invoice")
        self.assertEqual(context["agreement"]["governing_law"], "Washington")
        self.assertEqual(context["agreement"]["term"], "Base term remains in force for the project.")
        self.assertEqual(context["agreement"]["fee_type"], "Fixed fee")
        self.assertIn("Client Révisé Ltd.", rendered)
        self.assertIn("25% at acceptance", rendered)
        self.assertIn("Net 15 from invoice", rendered)
        self.assertIn("Human approval required before external actions", rendered)
        self.assertIn("No medical use or autonomous hiring", rendered)
        self.assertIn("Base term remains in force for the project.", rendered)
        self.assertIn("Base evaluation plan", rendered)

    def test_omitted_section_and_missing_fields_render_as_tbd(self):
        inputs = self.write_ini(
            "partial.ini",
            """[client]
legal_name = Partial Client

[agreement]
title = Partial Agreement
""",
        )

        context = generator.build_context(generator.read_config([inputs]))
        rendered = generator.render_markdown(generator.DEFAULT_TEMPLATE, context)

        self.assertEqual(context["client"]["legal_name"], "Partial Client")
        self.assertEqual(context["client"]["entity_type"], "TBD")
        self.assertEqual(context["provider"]["legal_name"], "TBD")
        self.assertEqual(context["agentic_development"]["human_in_loop"], "TBD")
        self.assertEqual(context["risk"]["liability_cap"], "TBD")
        self.assertIn("Partial Agreement", rendered)
        self.assertIn("TBD", rendered)

    def test_demonstration_notice_is_preserved(self):
        inputs = self.write_ini("notice.ini", "[agreement]\ntitle = Notice Check\n")
        rendered = generator.render_markdown(
            generator.DEFAULT_TEMPLATE,
            generator.build_context(generator.read_config([inputs])),
        )

        self.assertIn("Demonstration notice: this template is intentionally generic", rendered)
        self.assertIn("It is not legal advice and should be replaced or reviewed before real use.", rendered)

    def test_missing_override_is_reported(self):
        base = self.write_ini("base.ini", "[agreement]\nfee_amount = USD 10,000\n")
        missing = self.directory / "missing-override.ini"

        with self.assertRaisesRegex(FileNotFoundError, "missing-override.ini"):
            generator.read_config([base, missing])


if __name__ == "__main__":
    unittest.main()
