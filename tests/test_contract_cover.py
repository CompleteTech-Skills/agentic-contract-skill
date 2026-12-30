"""Offline unittest coverage for the agreement cover flowables."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Any, cast

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, Table

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import generate_contract  # noqa: E402


def make_synthetic_context() -> dict[str, dict[str, str]]:
    return {
        "provider": {
            "legal_name": "Northstar Systems LLC",
            "trade_name": "Northstar Trade Alias",
        },
        "client": {
            "legal_name": "Harborview Logistics Inc.",
            "trade_name": "Harborview Trade Alias",
        },
        "agreement": {
            "title": "Synthetic Agentic Services Agreement",
            "contract_id": "SYN-2026-041",
            "agreement_date": "2026-02-01",
            "effective_date": "2026-03-15",
            "project_name": "Invoice Routing Pilot",
        },
        "branding": {
            "brand_name": "Beacon Studio",
            "accent_color": "#1E3A8A",
        },
    }


def render_cover(context: dict[str, dict[str, str]]) -> list[Any]:
    pal = generate_contract.palette(context["branding"])
    styles = generate_contract.make_styles(pal)
    available_width = LETTER[0] - 1.44 * inch
    return generate_contract.cover_page_flowables(context, styles, available_width, pal)


def summary_pairs(flowables: list[Any]) -> list[tuple[str, str]]:
    tables = [item for item in flowables if isinstance(item, Table)]
    assert len(tables) == 1, f"Expected 1 summary table on cover, found {len(tables)}"
    table = tables[0]
    cells = table_cells(table)
    assert len(cells) == 1
    pairs: list[tuple[str, str]] = []
    for cell in cells[0]:
        paragraphs = [item for item in cell if isinstance(item, Paragraph)]
        assert len(paragraphs) == 2, f"Expected label/value pair, found {len(paragraphs)} paragraphs"
        pairs.append((paragraphs[0].getPlainText(), paragraphs[1].getPlainText()))
    return pairs


def table_cells(table: Table) -> list[list[Any]]:
    """Read ReportLab's table data without relying on an undeclared attribute."""
    return cast(list[list[Any]], getattr(table, "_cellvalues"))


def paragraphs_by_style(flowables: list[Any], style_name: str) -> list[Paragraph]:
    return [
        item
        for item in flowables
        if isinstance(item, Paragraph) and item.style.name == style_name
    ]


class ContractCoverTests(unittest.TestCase):
    def test_distinct_brand_title_and_ordered_parties(self) -> None:
        context = make_synthetic_context()
        flowables = render_cover(context)

        eyebrows = paragraphs_by_style(flowables, "CoverEyebrow")
        self.assertEqual([p.getPlainText() for p in eyebrows], ["BEACON STUDIO"])

        titles = paragraphs_by_style(flowables, "CoverTitle")
        self.assertEqual(
            [p.getPlainText() for p in titles],
            ["Synthetic Agentic Services Agreement"],
        )

        parties = paragraphs_by_style(flowables, "CoverParties")
        self.assertEqual(
            [p.getPlainText() for p in parties],
            [
                "between Northstar Systems LLC",
                "and Harborview Logistics Inc.",
            ],
        )

    def test_summary_labels_paired_with_own_values_and_no_agreement_date_swap(self) -> None:
        context = make_synthetic_context()
        flowables = render_cover(context)

        self.assertEqual(
            summary_pairs(flowables),
            [
                ("CONTRACT ID", "SYN-2026-041"),
                ("EFFECTIVE DATE", "2026-03-15"),
                ("PROJECT", "Invoice Routing Pilot"),
            ],
        )

        all_texts = [p.getPlainText() for p in flowables if isinstance(p, Paragraph)]
        all_texts.extend(value for _, value in summary_pairs(flowables))
        joined = "\n".join(all_texts)
        self.assertNotIn("2026-02-01", joined)

    def test_ampersands_and_angle_brackets_preserved_in_names_and_project(self) -> None:
        context = make_synthetic_context()
        context["provider"]["legal_name"] = "Alpha & Beta <Core> LLC"
        context["client"]["legal_name"] = "Gamma <North> & Delta Inc."
        context["agreement"]["project_name"] = "R&D <Phase 1> Rollout"

        flowables = render_cover(context)

        parties = paragraphs_by_style(flowables, "CoverParties")
        self.assertEqual(
            [p.getPlainText() for p in parties],
            [
                "between Alpha & Beta <Core> LLC",
                "and Gamma <North> & Delta Inc.",
            ],
        )
        self.assertIn("&amp;", parties[0].text)
        self.assertIn("&lt;Core&gt;", parties[0].text)
        self.assertIn("&lt;North&gt;", parties[1].text)
        self.assertIn("&amp;", parties[1].text)

        self.assertEqual(
            summary_pairs(flowables),
            [
                ("CONTRACT ID", "SYN-2026-041"),
                ("EFFECTIVE DATE", "2026-03-15"),
                ("PROJECT", "R&D <Phase 1> Rollout"),
            ],
        )

        summary_table = next(item for item in flowables if isinstance(item, Table))
        project_value_para = table_cells(summary_table)[0][2][1]
        self.assertIn("R&amp;D", project_value_para.text)
        self.assertIn("&lt;Phase 1&gt;", project_value_para.text)

    def test_blank_summary_values_display_tbd(self) -> None:
        context = make_synthetic_context()
        context["agreement"]["contract_id"] = ""
        context["agreement"]["effective_date"] = ""
        context["agreement"]["project_name"] = ""

        flowables = render_cover(context)

        self.assertEqual(
            summary_pairs(flowables),
            [
                ("CONTRACT ID", "TBD"),
                ("EFFECTIVE DATE", "TBD"),
                ("PROJECT", "TBD"),
            ],
        )

    def test_missing_summary_keys_display_tbd(self) -> None:
        context = make_synthetic_context()
        context["agreement"] = {"title": "Minimal Agreement"}

        flowables = render_cover(context)

        self.assertEqual(
            summary_pairs(flowables),
            [
                ("CONTRACT ID", "TBD"),
                ("EFFECTIVE DATE", "TBD"),
                ("PROJECT", "TBD"),
            ],
        )

    def test_disclaimer_remains_on_cover_before_page_break(self) -> None:
        context = make_synthetic_context()
        flowables = render_cover(context)

        disclaimer_indices = [
            idx
            for idx, item in enumerate(flowables)
            if isinstance(item, Paragraph) and item.style.name == "CoverDisclaimer"
        ]
        page_break_indices = [
            idx for idx, item in enumerate(flowables) if isinstance(item, PageBreak)
        ]

        self.assertEqual(len(disclaimer_indices), 1)
        self.assertEqual(len(page_break_indices), 1)
        disclaimer_idx = disclaimer_indices[0]
        break_idx = page_break_indices[0]
        self.assertLess(disclaimer_idx, break_idx)
        self.assertEqual(break_idx, len(flowables) - 1)

        disclaimer_text = flowables[disclaimer_idx].getPlainText().lower()
        self.assertIn("demonstration", disclaimer_text)
        self.assertIn("not legal advice", disclaimer_text)

    def test_eyebrow_fallback_and_omission(self) -> None:
        context = make_synthetic_context()
        context["branding"]["brand_name"] = ""
        flowables = render_cover(context)
        self.assertEqual(
            [p.getPlainText() for p in paragraphs_by_style(flowables, "CoverEyebrow")],
            ["NORTHSTAR TRADE ALIAS"],
        )

        context["provider"]["trade_name"] = "TBD"
        flowables = render_cover(context)
        self.assertEqual(paragraphs_by_style(flowables, "CoverEyebrow"), [])


if __name__ == "__main__":
    unittest.main()
