"""Synthetic tests for README page branding rules, --no-cover CLI override, and logo fallback."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import generate_contract as gc  # noqa: E402


def make_context(branding: dict[str, str] | None = None) -> dict[str, dict[str, str]]:
    """Build a minimal synthetic context without personal or client data."""
    return {
        "provider": {
            "legal_name": "Example Provider LLC",
            "trade_name": "Example Provider",
            "email": "provider@example.invalid",
            "website": "https://provider.example.invalid",
        },
        "client": {
            "legal_name": "Example Client Inc.",
            "trade_name": "Example Client",
        },
        "agreement": {
            "title": "Synthetic Services Agreement",
            "contract_id": "SYN-2026-0001",
            "effective_date": "2026-01-15",
            "project_name": "Demo Project",
        },
        "agentic_development": {},
        "confidentiality_data": {},
        "ip": {},
        "risk": {},
        "branding": dict(branding or {}),
        "envelope": {},
        "generated": {"date": "2026-01-15"},
    }


def make_config_text(cover_page_enabled: str) -> str:
    return "\n".join(
        [
            "[provider]",
            "legal_name = Example Provider LLC",
            "trade_name = Example Provider",
            "email = provider@example.invalid",
            "website = https://provider.example.invalid",
            "",
            "[client]",
            "legal_name = Example Client Inc.",
            "trade_name = Example Client",
            "",
            "[agreement]",
            "title = Synthetic Services Agreement",
            "contract_id = SYN-2026-0001",
            "effective_date = 2026-01-15",
            "project_name = Demo Project",
            "",
            "[agentic_development]",
            "",
            "[confidentiality_data]",
            "",
            "[ip]",
            "",
            "[risk]",
            "",
            "[branding]",
            f"cover_page_enabled = {cover_page_enabled}",
            "watermark_enabled = yes",
            "watermark_text = SYNTHETIC DRAFT",
            "footer_enabled = yes",
            "footer_text = Synthetic Footer Notice",
            "logo_monogram = SX",
            "logo_path = nonexistent_logo.png",
            "",
            "[envelope]",
            "",
        ]
    )


class FakeDoc:
    def __init__(self, page: int = 1, pagesize: tuple[float, float] = (612.0, 792.0)) -> None:
        self.page = page
        self.pagesize = pagesize


class RecordingCanvas:
    """Minimal canvas stub that records vector and text drawing calls."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[object, ...], dict[str, object]]] = []

    def _record(self, name: str, *args: object, **kwargs: object) -> None:
        self.calls.append((name, args, kwargs))

    def saveState(self) -> None:
        self._record("saveState")

    def restoreState(self) -> None:
        self._record("restoreState")

    def translate(self, x: float, y: float) -> None:
        self._record("translate", x, y)

    def rotate(self, angle: float) -> None:
        self._record("rotate", angle)

    def setFillColor(self, color: object) -> None:
        self._record("setFillColor", color)

    def setStrokeColor(self, color: object) -> None:
        self._record("setStrokeColor", color)

    def setLineWidth(self, width: float) -> None:
        self._record("setLineWidth", width)

    def setFont(self, name: str, size: float) -> None:
        self._record("setFont", name, size)

    def rect(self, *args: object, **kwargs: object) -> None:
        self._record("rect", *args, **kwargs)

    def roundRect(self, *args: object, **kwargs: object) -> None:
        self._record("roundRect", *args, **kwargs)

    def line(self, *args: object, **kwargs: object) -> None:
        self._record("line", *args, **kwargs)

    def drawString(self, x: float, y: float, text: str) -> None:
        self._record("drawString", x, y, text)

    def drawRightString(self, x: float, y: float, text: str) -> None:
        self._record("drawRightString", x, y, text)

    def drawCentredString(self, x: float, y: float, text: str) -> None:
        self._record("drawCentredString", x, y, text)

    def drawImage(self, *args: object, **kwargs: object) -> None:
        self._record("drawImage", *args, **kwargs)

    def call_names(self) -> list[str]:
        return [name for name, _, _ in self.calls]

    def centred_strings(self) -> list[str]:
        return [str(args[2]) for name, args, _ in self.calls if name == "drawCentredString"]


class PageBrandingTests(unittest.TestCase):
    def _run_drawer(
        self,
        branding: dict[str, str],
        *,
        first_page: bool,
        cover_first: bool,
        page: int = 1,
    ) -> tuple[list[str], dict[str, list[tuple[object, ...]]]]:
        context = make_context(branding)
        pal = gc.palette(context["branding"])
        events: list[str] = []
        args_by_helper: dict[str, list[tuple[object, ...]]] = {}

        def record(name: str):
            def _helper(*args: object) -> None:
                events.append(name)
                args_by_helper.setdefault(name, []).append(args)

            return _helper

        with (
            mock.patch.object(gc, "draw_watermark", side_effect=record("watermark")),
            mock.patch.object(gc, "draw_letterhead_band", side_effect=record("letterhead")),
            mock.patch.object(gc, "draw_compact_header", side_effect=record("header")),
            mock.patch.object(gc, "draw_footer", side_effect=record("footer")),
        ):
            drawer = gc.page_drawer(context, pal, first_page=first_page, cover_first=cover_first)
            drawer(RecordingCanvas(), FakeDoc(page=page))  # type: ignore[arg-type]

        return events, args_by_helper

    def test_page_drawer_rules(self) -> None:
        cases = [
            (
                "missing switches default on: cover",
                {"watermark_text": "SYNTHETIC DRAFT", "footer_text": "Synthetic Footer"},
                True,
                True,
                1,
                ["watermark", "footer"],
            ),
            (
                "missing switches default on: first body without cover",
                {"watermark_text": "SYNTHETIC DRAFT", "footer_text": "Synthetic Footer"},
                True,
                False,
                1,
                ["watermark", "letterhead", "footer"],
            ),
            (
                "missing switches default on: later page",
                {"watermark_text": "SYNTHETIC DRAFT", "footer_text": "Synthetic Footer"},
                False,
                False,
                2,
                ["watermark", "header", "footer"],
            ),
            (
                "cover suppresses letterhead and header when enabled",
                {
                    "watermark_enabled": "yes",
                    "letterhead_enabled": "yes",
                    "header_enabled": "yes",
                    "footer_enabled": "yes",
                    "watermark_text": "COVER MARK",
                    "footer_text": "Cover Footer",
                },
                True,
                True,
                1,
                ["watermark", "footer"],
            ),
            (
                "first body page: letterhead takes precedence over compact header",
                {
                    "watermark_enabled": "yes",
                    "letterhead_enabled": "yes",
                    "header_enabled": "yes",
                    "footer_enabled": "yes",
                },
                True,
                False,
                1,
                ["watermark", "letterhead", "footer"],
            ),
            (
                "first body page: compact header used when letterhead disabled",
                {
                    "watermark_enabled": "yes",
                    "letterhead_enabled": "no",
                    "header_enabled": "yes",
                    "footer_enabled": "yes",
                },
                True,
                False,
                1,
                ["watermark", "header", "footer"],
            ),
            (
                "first body page: neither letterhead nor header when both disabled",
                {
                    "watermark_enabled": "yes",
                    "letterhead_enabled": "no",
                    "header_enabled": "no",
                    "footer_enabled": "yes",
                },
                True,
                False,
                1,
                ["watermark", "footer"],
            ),
            (
                "later page honors header_enabled=yes even when letterhead is off",
                {
                    "watermark_enabled": "yes",
                    "letterhead_enabled": "no",
                    "header_enabled": "yes",
                    "footer_enabled": "yes",
                },
                False,
                True,
                2,
                ["watermark", "header", "footer"],
            ),
            (
                "later page honors header_enabled=no even when letterhead is on",
                {
                    "watermark_enabled": "yes",
                    "letterhead_enabled": "yes",
                    "header_enabled": "no",
                    "footer_enabled": "yes",
                },
                False,
                False,
                3,
                ["watermark", "footer"],
            ),
            (
                "watermark off, footer on: cover",
                {
                    "watermark_enabled": "no",
                    "letterhead_enabled": "yes",
                    "header_enabled": "yes",
                    "footer_enabled": "yes",
                },
                True,
                True,
                1,
                ["footer"],
            ),
            (
                "watermark on, footer off: first body page",
                {
                    "watermark_enabled": "yes",
                    "letterhead_enabled": "yes",
                    "header_enabled": "yes",
                    "footer_enabled": "no",
                    "watermark_text": "ONLY WATERMARK",
                },
                True,
                False,
                1,
                ["watermark", "letterhead"],
            ),
            (
                "watermark off, footer off: cover",
                {
                    "watermark_enabled": "no",
                    "letterhead_enabled": "yes",
                    "header_enabled": "yes",
                    "footer_enabled": "no",
                },
                True,
                True,
                1,
                [],
            ),
            (
                "watermark off, footer off: later page with header on",
                {
                    "watermark_enabled": "no",
                    "header_enabled": "yes",
                    "footer_enabled": "no",
                },
                False,
                True,
                2,
                ["header"],
            ),
        ]

        for label, branding, first_page, cover_first, page, expected in cases:
            with self.subTest(case=label):
                events, args_by_helper = self._run_drawer(
                    branding,
                    first_page=first_page,
                    cover_first=cover_first,
                    page=page,
                )
                self.assertEqual(events, expected)
                if "watermark" in expected and "watermark_text" in branding:
                    self.assertEqual(args_by_helper["watermark"][0][3], branding["watermark_text"])
                if "footer" in expected and "footer_text" in branding:
                    footer_context = args_by_helper["footer"][0][2]
                    if not isinstance(footer_context, dict):
                        self.fail("footer context is not a dict")
                    self.assertEqual(footer_context["branding"]["footer_text"], branding["footer_text"])

    def test_watermark_and_footer_render_configured_text(self) -> None:
        context = make_context(
            {
                "watermark_enabled": "yes",
                "watermark_text": "SYNTHETIC WATERMARK",
                "footer_enabled": "yes",
                "footer_text": "Synthetic Footer Notice",
            }
        )
        pal = gc.palette(context["branding"])
        doc = FakeDoc(page=2)

        with self.subTest(helper="draw_watermark"):
            canvas = RecordingCanvas()
            gc.draw_watermark(canvas, 612.0, 792.0, context["branding"]["watermark_text"])  # type: ignore[arg-type]
            self.assertEqual(canvas.centred_strings(), ["SYNTHETIC WATERMARK"])

        with self.subTest(helper="draw_footer"):
            canvas = RecordingCanvas()
            gc.draw_footer(canvas, doc, context, 612.0, pal)  # type: ignore[arg-type]
            self.assertEqual(canvas.centred_strings(), ["Synthetic Footer Notice"])

    def test_no_cover_override_through_main(self) -> None:
        cases = [
            ("positive control: config enabled, no flag", "yes", [], True, 1),
            ("override: config enabled with --no-cover", "yes", ["--no-cover"], False, 0),
            ("config disabled, no flag", "no", [], True, 0),
        ]

        for label, cover_cfg, extra_args, expected_include_cover, expected_cover_calls in cases:
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_path = Path(tmp)
                    config_path = tmp_path / "synthetic.ini"
                    template_path = tmp_path / "agreement.md"
                    out_pdf = tmp_path / "contract.pdf"
                    out_md = tmp_path / "contract.md"

                    config_path.write_text(make_config_text(cover_cfg), encoding="utf-8")
                    template_path.write_text("# Synthetic Agreement\n\nBody paragraph.\n", encoding="utf-8")

                    argv = [
                        "generate_contract.py",
                        "--config",
                        str(config_path),
                        "--template",
                        str(template_path),
                        "--out",
                        str(out_pdf),
                        "--markdown-out",
                        str(out_md),
                        "--no-envelope",
                        *extra_args,
                    ]

                    with (
                        mock.patch.object(sys, "argv", argv),
                        mock.patch.object(gc, "build_pdf", wraps=gc.build_pdf) as build_pdf_spy,
                        mock.patch.object(
                            gc, "cover_page_flowables", wraps=gc.cover_page_flowables
                        ) as cover_spy,
                        contextlib.redirect_stdout(io.StringIO()),
                    ):
                        rc = gc.main()

                    self.assertEqual(rc, 0)
                    self.assertTrue(out_pdf.exists())
                    self.assertTrue(out_md.exists())
                    self.assertEqual(build_pdf_spy.call_count, 1)
                    self.assertEqual(build_pdf_spy.call_args.kwargs["include_cover"], expected_include_cover)
                    self.assertEqual(cover_spy.call_count, expected_cover_calls)

    def test_missing_local_logo_falls_back_to_monogram(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing_logo = Path(tmp) / "does_not_exist_logo.png"
            branding = {
                "logo_path": str(missing_logo),
                "logo_monogram": "SX",
            }
            self.assertIsNone(gc.resolve_logo_path(branding))

            pal = gc.palette(branding)
            canvas = RecordingCanvas()
            gc.draw_logo_badge(canvas, 10.0, 20.0, 40.0, branding, pal, on_dark=False)  # type: ignore[arg-type]

            self.assertNotIn("drawImage", canvas.call_names())
            self.assertIn("roundRect", canvas.call_names())
            self.assertEqual(canvas.centred_strings(), ["SX"])


if __name__ == "__main__":
    unittest.main()
