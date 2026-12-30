"""Logo image decoding and monogram fallback tests using synthetic fixtures."""

from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as pdf_canvas

import generate_contract as contract


def _relative_luminance(color: colors.Color) -> float:
    """Compute WCAG 2.1 relative luminance for a ReportLab RGB Color."""

    def channel(value: float) -> float:
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    return 0.2126 * channel(color.red) + 0.7152 * channel(color.green) + 0.0722 * channel(color.blue)


def _contrast_ratio(first: colors.Color, second: colors.Color) -> float:
    lum_a = _relative_luminance(first)
    lum_b = _relative_luminance(second)
    lighter, darker = (lum_a, lum_b) if lum_a >= lum_b else (lum_b, lum_a)
    return (lighter + 0.05) / (darker + 0.05)


class RecordingCanvas:
    """Minimal canvas double that records badge drawing calls and state depth."""

    def __init__(self, *, fail_draw_image: bool = False) -> None:
        self.calls: list[tuple[Any, ...]] = []
        self.state_depth = 0
        self.min_state_depth = 0
        self.fail_draw_image = fail_draw_image
        self.fill_color: colors.Color | None = None
        self.stroke_color: colors.Color | None = None
        self.line_width: float | None = None
        self.font: tuple[str, float] | None = None
        self.drawn_images: list[dict[str, Any]] = []
        self.round_rects: list[dict[str, Any]] = []
        self.texts: list[dict[str, Any]] = []

    def saveState(self) -> None:
        self.state_depth += 1
        self.calls.append(("saveState",))

    def restoreState(self) -> None:
        self.state_depth -= 1
        self.min_state_depth = min(self.min_state_depth, self.state_depth)
        self.calls.append(("restoreState",))

    def setFillColor(self, color: colors.Color) -> None:
        self.fill_color = color
        self.calls.append(("setFillColor", color))

    def setStrokeColor(self, color: colors.Color) -> None:
        self.stroke_color = color
        self.calls.append(("setStrokeColor", color))

    def setLineWidth(self, width: float) -> None:
        self.line_width = width
        self.calls.append(("setLineWidth", width))

    def setFont(self, name: str, size: float) -> None:
        self.font = (name, size)
        self.calls.append(("setFont", name, size))

    def drawImage(
        self,
        image: Any,
        x: float,
        y: float,
        width: float | None = None,
        height: float | None = None,
        mask: Any = None,
        preserveAspectRatio: bool = False,
    ) -> None:
        if self.fail_draw_image:
            raise OSError("simulated image draw failure")
        entry = {
            "image": image,
            "x": x,
            "y": y,
            "width": width,
            "height": height,
            "mask": mask,
            "preserveAspectRatio": preserveAspectRatio,
        }
        self.drawn_images.append(entry)
        self.calls.append(("drawImage", entry))

    def roundRect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        radius: float,
        stroke: int = 1,
        fill: int = 0,
    ) -> None:
        entry = {
            "x": x,
            "y": y,
            "width": width,
            "height": height,
            "radius": radius,
            "stroke": stroke,
            "fill": fill,
            "fill_color": self.fill_color,
            "stroke_color": self.stroke_color,
            "line_width": self.line_width,
        }
        self.round_rects.append(entry)
        self.calls.append(("roundRect", entry))

    def drawCentredString(self, x: float, y: float, text: str) -> None:
        entry = {
            "x": x,
            "y": y,
            "text": text,
            "fill_color": self.fill_color,
            "font": self.font,
        }
        self.texts.append(entry)
        self.calls.append(("drawCentredString", entry))


class LogoRenderingTests(unittest.TestCase):
    def setUp(self) -> None:
        config = contract.read_config([contract.DEFAULT_CONFIG])
        self.branding = contract.section_dict(config, "branding")
        self.pal = contract.palette(self.branding)

    def _assert_state_restored(self, rec: RecordingCanvas) -> None:
        self.assertEqual(rec.state_depth, 0)
        self.assertEqual(rec.min_state_depth, 0)
        self.assertEqual(rec.calls[0], ("saveState",))
        self.assertEqual(rec.calls[-1], ("restoreState",))
        saves = sum(1 for call in rec.calls if call == ("saveState",))
        restores = sum(1 for call in rec.calls if call == ("restoreState",))
        self.assertEqual(saves, 1)
        self.assertEqual(restores, 1)

    def test_bundled_logo_decodes_and_draws_without_fallback(self) -> None:
        logo = contract.resolve_logo_path(self.branding)
        expected = contract.BASE_DIR / "assets" / "logo.png"
        self.assertEqual(logo, expected)
        assert logo is not None

        reader = ImageReader(str(logo))
        width, height = reader.getSize()
        self.assertGreater(width, 0)
        self.assertGreater(height, 0)

        rec = RecordingCanvas()
        contract.draw_logo_badge(rec, 10, 20, 72, self.branding, self.pal, on_dark=False)  # type: ignore[arg-type]
        self.assertEqual(len(rec.drawn_images), 1)
        self.assertEqual(rec.round_rects, [])
        self.assertEqual(rec.texts, [])
        self.assertEqual(rec.calls, [("drawImage", rec.drawn_images[0])])

        drawn = rec.drawn_images[0]
        self.assertIsInstance(drawn["image"], ImageReader)
        self.assertEqual(drawn["image"].getSize(), (width, height))
        self.assertEqual((drawn["x"], drawn["y"], drawn["width"], drawn["height"]), (10, 20, 72, 72))
        self.assertTrue(drawn["preserveAspectRatio"])
        self.assertEqual(drawn["mask"], "auto")

    def test_bundled_logo_renders_into_in_memory_pdf(self) -> None:
        for on_dark in (False, True):
            with self.subTest(on_dark=on_dark):
                buffer = io.BytesIO()
                c = pdf_canvas.Canvas(buffer, pagesize=(200, 200), pageCompression=0)
                contract.draw_logo_badge(c, 24, 24, 96, self.branding, self.pal, on_dark=on_dark)
                c.save()
                pdf_bytes = buffer.getvalue()
                self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
                self.assertIn(b"/Subtype /Image", pdf_bytes)
                self.assertNotIn(b"(CT) Tj", pdf_bytes)

    def test_missing_blank_and_unreadable_logos_fall_back_and_restore_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            missing = tmp_dir / "missing_logo.png"
            unreadable = tmp_dir / "unreadable_logo.png"
            unreadable.write_bytes(b"not a valid image payload")

            cases = [
                ("missing", {"logo_path": str(missing), "logo_monogram": "CT"}),
                ("blank_empty", {"logo_path": "", "logo_monogram": "CT"}),
                ("blank_spaces", {"logo_path": "   ", "logo_monogram": "CT"}),
                ("unreadable", {"logo_path": str(unreadable), "logo_monogram": "CT"}),
            ]
            for label, branding in cases:
                with self.subTest(case=label):
                    if label != "unreadable":
                        self.assertIsNone(contract.resolve_logo_path(branding))
                    else:
                        self.assertEqual(contract.resolve_logo_path(branding), unreadable.resolve())

                    rec = RecordingCanvas()
                    contract.draw_logo_badge(rec, 12, 16, 60, branding, self.pal, on_dark=False)  # type: ignore[arg-type]
                    self.assertEqual(rec.drawn_images, [])
                    self.assertEqual(len(rec.round_rects), 1)
                    self.assertEqual(len(rec.texts), 1)
                    self.assertEqual(rec.texts[0]["text"], "CT")
                    self._assert_state_restored(rec)

    def test_draw_image_failure_falls_back_and_restores_state(self) -> None:
        rec = RecordingCanvas(fail_draw_image=True)
        contract.draw_logo_badge(rec, 0, 0, 48, self.branding, self.pal, on_dark=False)  # type: ignore[arg-type]
        self.assertEqual(rec.drawn_images, [])
        self.assertEqual(len(rec.round_rects), 1)
        self.assertEqual(len(rec.texts), 1)
        self.assertEqual(rec.texts[0]["text"], "CT")
        self._assert_state_restored(rec)

    def test_default_and_configured_monograms(self) -> None:
        size = 64.0
        cases = [
            ("absent", {}, "CT", size * 0.50),
            ("empty", {"logo_monogram": ""}, "CT", size * 0.50),
            ("whitespace", {"logo_monogram": "   "}, "CT", size * 0.50),
            ("two_chars", {"logo_monogram": "AB"}, "AB", size * 0.50),
            ("three_chars", {"logo_monogram": "XYZ"}, "XYZ", size * 0.38),
            ("truncated", {"logo_monogram": "  ABCDE  "}, "ABC", size * 0.38),
        ]
        for label, branding, expected_text, expected_font_size in cases:
            with self.subTest(case=label):
                rec = RecordingCanvas()
                contract.draw_logo_badge(rec, 8, 12, size, branding, self.pal, on_dark=False)  # type: ignore[arg-type]
                self.assertEqual(len(rec.texts), 1)
                self.assertEqual(rec.texts[0]["text"], expected_text)
                self.assertEqual(rec.texts[0]["font"][0], "Helvetica-Bold")
                self.assertAlmostEqual(rec.texts[0]["font"][1], expected_font_size)
                self._assert_state_restored(rec)

    def test_monogram_colors_and_contrast_on_light_and_dark_surfaces(self) -> None:
        cases = [
            ("light_surface", False, self.pal["accent"], self.pal["white"], self.pal["accent_dark"]),
            ("dark_surface", True, self.pal["white"], self.pal["accent"], self.pal["accent_soft"]),
        ]
        for label, on_dark, expected_bg, expected_fg, expected_stroke in cases:
            with self.subTest(case=label):
                rec = RecordingCanvas()
                contract.draw_logo_badge(
                    rec, 0, 0, 50, {"logo_monogram": "CT"}, self.pal, on_dark=on_dark  # type: ignore[arg-type]
                )
                badge = rec.round_rects[0]
                text = rec.texts[0]
                self.assertEqual(badge["fill_color"], expected_bg)
                self.assertEqual(badge["stroke_color"], expected_stroke)
                self.assertEqual(text["fill_color"], expected_fg)
                self.assertNotEqual(badge["fill_color"], text["fill_color"])
                self.assertGreaterEqual(_contrast_ratio(badge["fill_color"], text["fill_color"]), 4.5)
                self._assert_state_restored(rec)


if __name__ == "__main__":
    unittest.main()
