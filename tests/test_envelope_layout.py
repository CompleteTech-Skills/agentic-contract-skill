"""Unit tests for the optional #10 addressed envelope PDF layout."""

from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from reportlab.lib.units import inch

import generate_contract


class RecordingCanvas:
    """Minimal ReportLab canvas double that records page setup and drawn text."""

    def __init__(self, filename: str, pagesize: tuple[float, float] | None = None, **_: Any) -> None:
        self.filename = filename
        self.pagesize = pagesize
        self.title: str | None = None
        self.drawn_texts: list[str] = []
        self.events: list[str] = []

    def setTitle(self, title: str) -> None:
        self.title = title

    def saveState(self) -> None:
        pass

    def restoreState(self) -> None:
        pass

    def setFillColor(self, *args: Any, **kwargs: Any) -> None:
        pass

    def setStrokeColor(self, *args: Any, **kwargs: Any) -> None:
        pass

    def setLineWidth(self, *args: Any, **kwargs: Any) -> None:
        pass

    def setFont(self, *args: Any, **kwargs: Any) -> None:
        pass

    def translate(self, *args: Any, **kwargs: Any) -> None:
        pass

    def rotate(self, *args: Any, **kwargs: Any) -> None:
        pass

    def rect(self, *args: Any, **kwargs: Any) -> None:
        pass

    def roundRect(self, *args: Any, **kwargs: Any) -> None:
        pass

    def drawImage(self, *args: Any, **kwargs: Any) -> None:
        pass

    def drawString(self, x: float, y: float, text: str) -> None:
        del x, y
        self.drawn_texts.append(text)

    def drawCentredString(self, x: float, y: float, text: str) -> None:
        del x, y
        self.drawn_texts.append(text)

    def drawRightString(self, x: float, y: float, text: str) -> None:
        del x, y
        self.drawn_texts.append(text)

    def showPage(self) -> None:
        self.events.append("showPage")

    def save(self) -> None:
        self.events.append("save")


def make_synthetic_context() -> dict[str, dict[str, str]]:
    """Return a context with distinct synthetic sender and recipient details."""
    return {
        "provider": {
            "legal_name": "Sender Holdings LLC",
            "trade_name": "SenderCo",
            "address_line1": "101 Origin Lane",
            "address_line2": "Suite 10",
            "city": "Senderville",
            "state": "XX",
            "postal_code": "00001",
            "country": "Testland",
        },
        "client": {
            "legal_name": "Recipient Corp.",
            "trade_name": "RecipientWorks",
            "address_line1": "202 Destination Ave",
            "address_line2": "Floor 20",
            "city": "Recipient City",
            "state": "YY",
            "postal_code": "00002",
            "country": "Exampleland",
        },
        "branding": {
            "logo_path": "",
            "logo_monogram": "SC",
            "brand_name": "SenderCo",
            "brand_tagline": "Synthetic test sender",
            "watermark_text": "SYNTHETIC WATERMARK",
        },
        "envelope": {
            "recipient_attention": "Attn: Review Desk",
            "postage_box_text": "TEST POSTAGE",
            "include_return_address": "yes",
        },
    }


SENDER_ADDRESS_LINES = [
    "101 Origin Lane",
    "Suite 10",
    "Senderville, XX 00001",
    "Testland",
]

RECIPIENT_ADDRESS_LINES = [
    "RecipientWorks",
    "202 Destination Ave",
    "Floor 20",
    "Recipient City, YY 00002",
    "Exampleland",
]


class EnvelopeLayoutTests(unittest.TestCase):
    def render(self, context: dict[str, dict[str, str]]) -> RecordingCanvas:
        captured: list[RecordingCanvas] = []

        def factory(filename: str, pagesize: tuple[float, float] | None = None, **kwargs: Any) -> RecordingCanvas:
            canvas = RecordingCanvas(filename, pagesize=pagesize, **kwargs)
            captured.append(canvas)
            return canvas

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "envelope.pdf"
            with mock.patch.object(generate_contract.pdf_canvas, "Canvas", side_effect=factory):
                generate_contract.build_envelope_pdf(context, out_path)

        self.assertEqual(len(captured), 1)
        return captured[0]

    def assert_subsequence(self, expected: list[str], actual: list[str]) -> None:
        positions: list[int] = []
        cursor = 0
        for item in expected:
            index = actual.index(item, cursor)
            positions.append(index)
            cursor = index + 1
        self.assertEqual(positions, sorted(positions))

    def test_page_size_and_single_completed_page(self) -> None:
        canvas = self.render(make_synthetic_context())
        self.assertEqual(canvas.pagesize, (9.5 * inch, 4.125 * inch))
        self.assertEqual(canvas.events, ["showPage", "save"])

    def test_recipient_and_attention_line_drawn_in_order(self) -> None:
        context = make_synthetic_context()
        canvas = self.render(context)
        expected = [context["envelope"]["recipient_attention"], *RECIPIENT_ADDRESS_LINES]
        self.assert_subsequence(expected, canvas.drawn_texts)

    def test_omitted_attention_line_preserves_recipient_order(self) -> None:
        context = copy.deepcopy(make_synthetic_context())
        attention = context["envelope"]["recipient_attention"]
        context["envelope"]["recipient_attention"] = ""
        canvas = self.render(context)
        self.assertNotIn(attention, canvas.drawn_texts)
        self.assert_subsequence(RECIPIENT_ADDRESS_LINES, canvas.drawn_texts)

    def test_return_address_included_by_default_and_removable(self) -> None:
        default_context = make_synthetic_context()
        default_context["envelope"].pop("include_return_address")
        default_canvas = self.render(default_context)
        self.assert_subsequence(SENDER_ADDRESS_LINES, default_canvas.drawn_texts)
        self.assert_subsequence(RECIPIENT_ADDRESS_LINES, default_canvas.drawn_texts)

        disabled_context = make_synthetic_context()
        disabled_context["envelope"]["include_return_address"] = "no"
        disabled_canvas = self.render(disabled_context)
        for line in SENDER_ADDRESS_LINES:
            self.assertNotIn(line, disabled_canvas.drawn_texts)
        self.assert_subsequence(RECIPIENT_ADDRESS_LINES, disabled_canvas.drawn_texts)

    def test_configured_postage_label_is_drawn(self) -> None:
        context = make_synthetic_context()
        context["envelope"]["postage_box_text"] = "METERED TEST"
        canvas = self.render(context)
        self.assertIn("METERED TEST", canvas.drawn_texts)

    def test_watermark_drawn_by_default_and_suppressed_when_disabled(self) -> None:
        default_context = make_synthetic_context()
        default_canvas = self.render(default_context)
        self.assertIn("SYNTHETIC WATERMARK", default_canvas.drawn_texts)

        disabled_context = make_synthetic_context()
        disabled_context["branding"]["watermark_enabled"] = "no"
        disabled_canvas = self.render(disabled_context)
        self.assertNotIn("SYNTHETIC WATERMARK", disabled_canvas.drawn_texts)


if __name__ == "__main__":
    unittest.main()
