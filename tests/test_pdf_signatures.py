"""Offline unittest coverage for the rendered PDF signature review block."""

from __future__ import annotations

import configparser
import sys
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, cast
from unittest import mock

from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import SimpleDocTemplate

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import generate_contract  # noqa: E402


@dataclass(frozen=True)
class DrawnText:
    page: int
    x: float
    y: float
    text: str


class RecordingCanvas(rl_canvas.Canvas):
    """Canvas subclass that records drawn text runs with page coordinates."""

    def __init__(self, *args, records: list[DrawnText], **kwargs):
        self._records = records
        super().__init__(*args, **kwargs)

    def _record(self, text: object, x: float, y: float) -> None:
        if text is None:
            return
        value = str(text)
        if not value:
            return
        # ReportLab exposes its current transform as a runtime attribute, but
        # its published stubs do not include it.
        current_matrix = cast(Any, self)._currentMatrix
        a, b, c, d, e, f = current_matrix
        page_x = a * x + c * y + e
        page_y = b * x + d * y + f
        self._records.append(DrawnText(page=self.getPageNumber(), x=page_x, y=page_y, text=value))

    def beginText(self, x=0, y=0, direction=None):
        text_obj = super().beginText(x, y, direction=direction)
        # PDFTextObject's cursor and _textOut hook are runtime details missing
        # from ReportLab's stubs. Keep that access local to the recording hook.
        text_obj_runtime = cast(Any, text_obj)
        record = self._record
        in_hook = False

        def wrap_method(orig):
            def wrapped(*args, **kwargs):
                nonlocal in_hook
                if in_hook:
                    return orig(*args, **kwargs)
                in_hook = True
                try:
                    if args:
                        record(args[0], text_obj_runtime._x, text_obj_runtime._y)
                    return orig(*args, **kwargs)
                finally:
                    in_hook = False

            return wrapped

        text_obj_runtime._textOut = wrap_method(text_obj_runtime._textOut)
        text_obj.textOut = wrap_method(text_obj.textOut)
        text_obj.textLine = wrap_method(text_obj.textLine)
        return text_obj


def make_synthetic_context(
    *,
    include_client_signatory: bool = True,
) -> dict[str, dict[str, str]]:
    """Build a synthetic contract context without relying on committed personal data."""
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read_dict(
        {
            "provider": {
                "legal_name": "Northstar Systems LLC",
                "trade_name": "Northstar",
                "entity_type": "LLC",
                "state_of_formation": "Delaware",
                "address_line1": "100 Main Street",
                "city": "Exampleton",
                "state": "CA",
                "postal_code": "90001",
                "country": "USA",
                "email": "provider@example.com",
                "phone": "555-0100",
                "website": "https://provider.example.com",
                "signatory_name": "Jordan Example",
                "signatory_title": "Managing Director",
            },
            "client": {
                "legal_name": "Harborview Logistics Inc.",
                "trade_name": "Harborview",
                "entity_type": "Corporation",
                "state_of_formation": "New York",
                "address_line1": "200 Oak Avenue",
                "city": "Sampleville",
                "state": "NY",
                "postal_code": "10001",
                "country": "USA",
                "email": "client@example.com",
                "phone": "555-0101",
                "website": "https://client.example.com",
                **(
                    {
                        "signatory_name": "Casey Sample",
                        "signatory_title": "VP of Operations",
                    }
                    if include_client_signatory
                    else {}
                ),
            },
            "agreement": {
                "title": "Synthetic Services Agreement",
                "contract_id": "SYN-2026-0001",
                "agreement_date": "2026-05-01",
                "effective_date": "2026-05-15",
                "project_name": "Signature Review Fixture",
            },
            "branding": {
                "brand_name": "Northstar",
                "brand_tagline": "Synthetic fixture",
                "cover_page_enabled": "false",
                "watermark_enabled": "false",
                "header_enabled": "true",
                "footer_enabled": "true",
                "footer_text": "Synthetic test footer",
            },
        }
    )
    return generate_contract.build_context(cfg)


def render_pdf_with_trace(
    markdown: str,
    context: dict[str, dict[str, str]],
    *,
    include_cover: bool = False,
) -> list[DrawnText]:
    """Run real ReportLab build_pdf to a temp file and return recorded text positions."""
    records: list[DrawnText] = []
    orig_build = SimpleDocTemplate.build

    def recording_canvas_maker(*args, **kwargs):
        return RecordingCanvas(*args, records=records, **kwargs)

    def recording_build(self, flowables, **kwargs):
        kwargs["canvasmaker"] = recording_canvas_maker
        return orig_build(self, flowables, **kwargs)

    with tempfile.TemporaryDirectory() as tmp_dir:
        out_path = Path(tmp_dir) / "signature_review.pdf"
        with mock.patch.object(SimpleDocTemplate, "build", recording_build):
            generate_contract.build_pdf(
                markdown,
                context,
                out_path,
                include_cover=include_cover,
            )
        if not out_path.exists() or out_path.stat().st_size == 0:
            raise AssertionError("build_pdf did not produce a non-empty PDF")
    return records


def column_entries(records: Iterable[DrawnText], header: DrawnText, tolerance: float = 4.0) -> list[DrawnText]:
    """Return text items in the same page and vertical column at or below a role header."""
    items = [
        item
        for item in records
        if item.page == header.page and abs(item.x - header.x) <= tolerance and item.y <= header.y + 0.5
    ]
    return sorted(items, key=lambda item: -item.y)


def find_single(records: Iterable[DrawnText], text: str) -> DrawnText:
    matches = [item for item in records if item.text.strip() == text]
    if len(matches) != 1:
        raise AssertionError(f"Expected exactly 1 occurrence of {text!r}, found {len(matches)}: {matches}")
    return matches[0]


class TestPdfSignatures(unittest.TestCase):
    def assert_signature_review_layout(
        self,
        records: list[DrawnText],
        *,
        provider_name: str,
        provider_signatory: str,
        provider_title: str,
        client_name: str,
        client_signatory: str,
        client_title: str,
    ) -> tuple[int, DrawnText, DrawnText]:
        self.assertFalse(
            any("[SIGNATURE_BLOCK]" in item.text for item in records),
            "Raw [SIGNATURE_BLOCK] marker must not appear in rendered PDF text.",
        )

        provider_header = find_single(records, "PROVIDER")
        client_header = find_single(records, "CLIENT")

        self.assertEqual(
            provider_header.page,
            client_header.page,
            "PROVIDER and CLIENT columns must appear on the same page.",
        )
        self.assertLess(
            provider_header.x,
            client_header.x,
            "PROVIDER column should appear to the left of the CLIENT column.",
        )
        self.assertAlmostEqual(
            provider_header.y,
            client_header.y,
            delta=1.0,
            msg="PROVIDER and CLIENT role headers should align on the same top row.",
        )

        for label, header, expected_party, expected_signatory, expected_title in (
            ("PROVIDER", provider_header, provider_name, provider_signatory, provider_title),
            ("CLIENT", client_header, client_name, client_signatory, client_title),
        ):
            col = column_entries(records, header)
            texts = [entry.text.strip() for entry in col]
            expected_sequence = [
                label,
                expected_party,
                "_" * 28,
                "SIGNATURE",
                expected_signatory,
                "NAME",
                expected_title,
                "TITLE",
                "",
                "DATE",
            ]
            self.assertEqual(
                texts,
                expected_sequence,
                f"{label} column should contain party details, signatory fields, and unsigned spaces in order.",
            )

            # Verify strict top-to-bottom vertical ordering within the column.
            ys = [entry.y for entry in col]
            self.assertEqual(ys, sorted(ys, reverse=True), f"{label} column entries must be ordered top to bottom.")

        return provider_header.page, provider_header, client_header

    def test_short_agreement_signature_block_layout(self) -> None:
        context = make_synthetic_context()
        markdown = "# Short Agreement\n\nThis short synthetic agreement ends with a signature block.\n\n[SIGNATURE_BLOCK]\n"

        records = render_pdf_with_trace(markdown, context)

        self.assert_signature_review_layout(
            records,
            provider_name="Northstar Systems LLC",
            provider_signatory="Jordan Example",
            provider_title="Managing Director",
            client_name="Harborview Logistics Inc.",
            client_signatory="Casey Sample",
            client_title="VP of Operations",
        )

    def test_tight_space_keeps_signature_block_together_on_next_page(self) -> None:
        context = make_synthetic_context()
        filler_paragraphs = [
            f"FILLER-LINE-{idx:02d} " + ("Synthetic clause text for pagination verification. " * 6)
            for idx in range(1, 21)
        ]
        # Find a deterministic filler count where the last paragraph sits near the
        # bottom of its page and leaves too little space for the signature table.
        chosen_records: list[DrawnText] | None = None
        chosen_last_marker = ""
        for count in range(8, len(filler_paragraphs) + 1):
            last_marker = f"FILLER-LINE-{count:02d}"
            markdown = "# Pagination Test\n\n" + "\n\n".join(filler_paragraphs[:count]) + "\n\n[SIGNATURE_BLOCK]\n"
            records = render_pdf_with_trace(markdown, context)
            last_body = next((item for item in records if last_marker in item.text), None)
            provider_header = find_single(records, "PROVIDER")
            if last_body is not None and provider_header.page > last_body.page:
                chosen_records = records
                chosen_last_marker = last_marker
                break

        self.assertIsNotNone(
            chosen_records,
            "Could not construct a case where preceding content pushes the signature block to the next page.",
        )
        assert chosen_records is not None
        last_body = next(item for item in chosen_records if chosen_last_marker in item.text)

        sig_page, _, _ = self.assert_signature_review_layout(
            chosen_records,
            provider_name="Northstar Systems LLC",
            provider_signatory="Jordan Example",
            provider_title="Managing Director",
            client_name="Harborview Logistics Inc.",
            client_signatory="Casey Sample",
            client_title="VP of Operations",
        )
        self.assertGreater(
            sig_page,
            last_body.page,
            "Signature block should move intact to a following page when preceding content leaves too little space.",
        )

    def test_missing_signatory_retains_tbd(self) -> None:
        context = make_synthetic_context(include_client_signatory=False)
        markdown = "# Missing Signatory\n\n[SIGNATURE_BLOCK]\n"

        records = render_pdf_with_trace(markdown, context)

        self.assert_signature_review_layout(
            records,
            provider_name="Northstar Systems LLC",
            provider_signatory="Jordan Example",
            provider_title="Managing Director",
            client_name="Harborview Logistics Inc.",
            client_signatory="TBD",
            client_title="TBD",
        )

    def test_bundled_agreement_renders_signature_review_page(self) -> None:
        context = make_synthetic_context()
        markdown = generate_contract.render_markdown(generate_contract.DEFAULT_TEMPLATE, context)
        self.assertIn("[SIGNATURE_BLOCK]", markdown)

        records = render_pdf_with_trace(markdown, context)

        self.assert_signature_review_layout(
            records,
            provider_name="Northstar Systems LLC",
            provider_signatory="Jordan Example",
            provider_title="Managing Director",
            client_name="Harborview Logistics Inc.",
            client_signatory="Casey Sample",
            client_title="VP of Operations",
        )


if __name__ == "__main__":
    unittest.main()
