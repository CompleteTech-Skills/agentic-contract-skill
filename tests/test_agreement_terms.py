"""Regression tests verifying rendered agreement clauses preserve and assign terms."""

from __future__ import annotations

import configparser
import re
import unittest

from generate_contract import BASE_DIR, build_context, render_markdown

TEMPLATES = (
    BASE_DIR / "references" / "agentic_development_agreement.md",
    BASE_DIR / "templates" / "agentic_development_agreement.md.j2",
)

JINJA_TOKEN_RE = re.compile(r"\{\{|\}\}|\{%|%\}|\{#|#\}")


def make_synthetic_context(overrides: dict[str, dict[str, str]] | None = None) -> dict[str, dict[str, str]]:
    """Build a synthetic contract context with distinct values for every key."""
    data: dict[str, dict[str, str]] = {
        "provider": {
            "legal_name": "Beacon Systems LLC",
            "trade_name": "Beacon Systems",
            "entity_type": "limited liability company",
            "state_of_formation": "Delaware",
            "address_line1": "101 Provider Plaza",
            "address_line2": "Suite 400",
            "city": "Wilmington",
            "state": "DE",
            "postal_code": "19801",
            "country": "USA",
            "email": "provider-notices@example.invalid",
            "phone": "555-0101",
            "website": "https://provider.example.invalid",
            "signatory_name": "Alex Rivera",
            "signatory_title": "Managing Partner",
        },
        "client": {
            "legal_name": "Harbor Logistics Corp.",
            "trade_name": "Harbor Logistics",
            "entity_type": "corporation",
            "state_of_formation": "Oregon",
            "address_line1": "202 Client Harbor Way",
            "address_line2": "Floor 9",
            "city": "Portland",
            "state": "OR",
            "postal_code": "97204",
            "country": "USA",
            "email": "client-legal@example.invalid",
            "phone": "555-0202",
            "website": "https://client.example.invalid",
            "signatory_name": "Jordan Patel",
            "signatory_title": "VP of Operations",
        },
        "agreement": {
            "title": "Synthetic Agentic Services Agreement",
            "contract_id": "SYNTH-2026-042",
            "agreement_date": "2026-03-01",
            "effective_date": "2026-03-15",
            "term": "6 months from Effective Date",
            "governing_law": "State of Oregon",
            "venue": "Multnomah County, Oregon",
            "services_summary": "Prototype triage assistant for synthetic support queues.",
            "project_name": "Queue Pilot Alpha",
            "fee_type": "Fixed pilot fee",
            "fee_amount": "USD 14,500",
            "deposit": "USD 3,250",
            "payment_terms": "Net 21 days from invoice",
            "revision_rounds": "2 included revision cycles",
            "delivery_schedule": "Milestones at weeks 2, 4, and 6",
            "acceptance_period_days": "11",
            "support_period_days": "17",
            "warranty_days": "29",
        },
        "agentic_development": {
            "system_description": "Internal ticket-routing workflow with tool restrictions.",
            "autonomy_level": "Draft-only suggestions; no autonomous sends",
            "human_in_loop": "Named supervisor approval required before external action",
            "model_or_stack": "Synthetic offline orchestrator v1",
            "deployment_environment": "Isolated staging sandbox",
            "evaluation_plan": "Offline replay across 50 labeled synthetic tickets",
            "monitoring_plan": "Daily drift summary sent to staging operator queue",
            "excluded_uses": "Medical triage, hiring decisions, and credit underwriting",
        },
        "confidentiality_data": {
            "client_data": "synthetic client ticket records",
            "provider_data": "proprietary prompt-routing templates",
            "privacy_terms": "Parties process only synthetic non-personal fixtures.",
            "retention_period_days": "43",
            "backup_policy": "encrypted offline snapshots expire within 14 days",
        },
        "ip": {
            "pre_existing_ip": "Each party retains its own pre-existing IP.",
            "work_product_owner": "Client owns final project-specific deliverables.",
            "license_back": "Provider retains a narrow license for maintenance.",
            "open_source_policy": "Permissive licenses only unless pre-approved.",
        },
        "risk": {
            "liability_cap": "total fees actually paid under the pilot",
            "indemnity_summary": "Mutual defense for third-party IP claims as stated below.",
            "ai_specific_notice": "Outputs require human verification before operational use.",
        },
        "branding": {
            "logo_monogram": "BS",
            "brand_name": "Beacon Systems",
            "brand_tagline": "Synthetic test fixtures",
            "accent_color": "#1E3A8A",
            "watermark_text": "SYNTHETIC",
            "footer_text": "Synthetic test footer",
        },
        "envelope": {
            "recipient_attention": "Legal Department",
            "postage_box_text": "PLACE STAMP HERE",
            "include_return_address": "true",
        },
    }

    if overrides:
        for section, values in overrides.items():
            data.setdefault(section, {}).update(values)

    config = configparser.ConfigParser(interpolation=None)
    config.optionxform = lambda optionstr: optionstr.lower()
    for section, values in data.items():
        config.add_section(section)
        for key, value in values.items():
            config.set(section, key, value)
    return build_context(config)


def extract_section(markdown: str, heading: str) -> str:
    """Return the text of a level-2 Markdown section up to the next level-2 heading."""
    pattern = re.compile(
        rf"^## {re.escape(heading)}\s*$\n(.*?)(?=^## |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(markdown)
    if not match:
        raise AssertionError(f"Missing section heading: ## {heading}")
    return match.group(1)


def parse_two_column_table(text: str) -> dict[str, str]:
    """Parse Markdown two-column table rows into a label -> value mapping."""
    rows: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not (stripped.startswith("|") and stripped.endswith("|")):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) != 2:
            continue
        label, value = cells
        if set(label) <= {"-", ":"} or set(value) <= {"-", ":"}:
            continue
        rows[label] = value
    return rows


def extract_labeled_bullet(section: str, label: str) -> str:
    """Return the value following '- **<label>:** ' inside a section."""
    pattern = re.compile(rf"^- \*\*{re.escape(label)}:\*\*\s*(.+)$", re.MULTILINE)
    match = pattern.search(section)
    if not match:
        raise AssertionError(f"Missing bullet label: {label}")
    return match.group(1).strip()


class AgreementTermsTests(unittest.TestCase):
    def test_distinct_facts_assigned_to_expected_labels_and_clauses(self) -> None:
        context = make_synthetic_context()
        provider = context["provider"]
        client = context["client"]
        agreement = context["agreement"]
        agentic = context["agentic_development"]
        risk = context["risk"]
        confidentiality = context["confidentiality_data"]

        for template_path in TEMPLATES:
            with self.subTest(template=str(template_path.relative_to(BASE_DIR))):
                rendered = render_markdown(template_path, context)

                # Header metadata stays tied to its own label.
                self.assertIn(f"**Contract ID:** {agreement['contract_id']}", rendered)
                self.assertIn(f"**Agreement Date:** {agreement['agreement_date']}", rendered)
                self.assertIn(f"**Effective Date:** {agreement['effective_date']}", rendered)
                self.assertIn(f"**Project:** {agreement['project_name']}", rendered)

                # Section 1: parties are not swapped in prose or notice table.
                parties = extract_section(rendered, "1. Parties")
                self.assertIn(
                    f"**{provider['legal_name']}**, a {provider['entity_type']} formed in "
                    f"{provider['state_of_formation']} with offices at {provider['full_address']} (**\"Provider\"**)",
                    parties,
                )
                self.assertIn(
                    f"**{client['legal_name']}**, a {client['entity_type']} formed in "
                    f"{client['state_of_formation']} with offices at {client['full_address']} (**\"Client\"**)",
                    parties,
                )
                party_table = parse_two_column_table(parties)
                provider_row = party_table["Provider"]
                client_row = party_table["Client"]
                for value in (provider["legal_name"], provider["full_address"], provider["email"], provider["phone"]):
                    self.assertIn(value, provider_row)
                    self.assertNotIn(value, client_row)
                for value in (client["legal_name"], client["full_address"], client["email"], client["phone"]):
                    self.assertIn(value, client_row)
                    self.assertNotIn(value, provider_row)

                # Section 2: engagement summary table includes autonomy and first human review entry.
                engagement = extract_section(rendered, "2. Engagement Summary")
                engagement_table = parse_two_column_table(engagement)
                self.assertEqual(engagement_table["Project name"], agreement["project_name"])
                self.assertEqual(engagement_table["System description"], agentic["system_description"])
                self.assertEqual(engagement_table["Autonomy level"], agentic["autonomy_level"])
                self.assertEqual(engagement_table["Human review"], agentic["human_in_loop"])
                self.assertEqual(engagement_table["Model or stack"], agentic["model_or_stack"])
                self.assertEqual(engagement_table["Deployment environment"], agentic["deployment_environment"])

                # Distinct review/support/warranty/retention periods appear in their own clauses.
                scope = extract_section(rendered, "3. Scope of Services and Deliverables")
                self.assertIn(
                    f"Basic post-handoff support for {agreement['support_period_days']} days after acceptance.",
                    scope,
                )
                timeline = extract_section(rendered, "4. Timeline, Review, and Acceptance")
                self.assertIn(
                    f"within {agreement['acceptance_period_days']} calendar days after delivery.",
                    timeline,
                )
                warranties = extract_section(rendered, "12. Warranties and Disclaimers")
                self.assertIn(
                    f"Provider warrants for {agreement['warranty_days']} days after acceptance",
                    warranties,
                )
                confidentiality_section = extract_section(rendered, "9. Confidentiality, Data Handling, and Security")
                self.assertIn(
                    f"retention baseline: {confidentiality['retention_period_days']} days after final delivery",
                    confidentiality_section,
                )

                # Section 5: fees and deposit stay on their respective rows.
                fees = extract_section(rendered, "5. Fees, Invoicing, and Taxes")
                fee_table = parse_two_column_table(fees)
                self.assertEqual(fee_table["Fee type"], agreement["fee_type"])
                self.assertEqual(fee_table["Fee amount"], agreement["fee_amount"])
                self.assertEqual(fee_table["Deposit"], agreement["deposit"])
                self.assertEqual(fee_table["Payment terms"], agreement["payment_terms"])
                self.assertEqual(fee_table["Included revisions"], agreement["revision_rounds"])

                # Section 8: governance bullets including the second human review appearance.
                governance = extract_section(rendered, "8. Agentic System Governance")
                self.assertEqual(
                    extract_labeled_bullet(governance, "Human-in-the-loop controls"),
                    agentic["human_in_loop"],
                )
                self.assertEqual(
                    extract_labeled_bullet(governance, "Evaluation plan"),
                    agentic["evaluation_plan"],
                )
                self.assertEqual(
                    extract_labeled_bullet(governance, "Monitoring plan"),
                    agentic["monitoring_plan"],
                )
                self.assertEqual(
                    extract_labeled_bullet(governance, "Excluded uses"),
                    agentic["excluded_uses"],
                )
                self.assertEqual(
                    extract_labeled_bullet(governance, "AI-specific notice"),
                    risk["ai_specific_notice"],
                )

                # Human review requirement must appear in both Section 2 and Section 8.
                self.assertEqual(rendered.count(agentic["human_in_loop"]), 2)

    def test_explicit_tbd_values_warning_and_no_unexpanded_jinja(self) -> None:
        context = make_synthetic_context(
            {
                "provider": {"phone": "TBD"},
                "agreement": {"deposit": "TBD", "acceptance_period_days": "TBD"},
                "agentic_development": {
                    "evaluation_plan": "TBD",
                    "excluded_uses": "TBD",
                },
            }
        )

        for template_path in TEMPLATES:
            with self.subTest(template=str(template_path.relative_to(BASE_DIR))):
                rendered = render_markdown(template_path, context)

                parties = extract_section(rendered, "1. Parties")
                self.assertTrue(parse_two_column_table(parties)["Provider"].endswith("; TBD"))

                timeline = extract_section(rendered, "4. Timeline, Review, and Acceptance")
                self.assertIn("within TBD calendar days after delivery.", timeline)

                fees = extract_section(rendered, "5. Fees, Invoicing, and Taxes")
                self.assertEqual(parse_two_column_table(fees)["Deposit"], "TBD")

                governance = extract_section(rendered, "8. Agentic System Governance")
                self.assertEqual(extract_labeled_bullet(governance, "Evaluation plan"), "TBD")
                self.assertEqual(extract_labeled_bullet(governance, "Excluded uses"), "TBD")

                # Demonstration and legal advice warning stays visible.
                self.assertIn("Demonstration notice:", rendered)
                self.assertIn("It is not legal advice", rendered)

                # No unexpanded Jinja expressions remain; signature marker is allowed.
                self.assertIsNone(JINJA_TOKEN_RE.search(rendered))
                self.assertIn("[SIGNATURE_BLOCK]", extract_section(rendered, "19. Signatures"))


if __name__ == "__main__":
    unittest.main()
