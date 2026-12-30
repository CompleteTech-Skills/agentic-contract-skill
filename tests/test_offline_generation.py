"""Offline generation boundary tests for generate_contract.py.

Verifies the local-only contract generation boundary documented in README.md
and SKILL.md using synthetic inputs, explicit temporary output paths, and
scoped standard-library guards that record and block DNS lookups, outbound
socket connections, and external process launches.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from typing import Any
from unittest import mock

import generate_contract

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_SOURCE = REPO_ROOT / "references" / "agentic_development_agreement.md"

SYNTHETIC_REFERENCE_URL = "https://reference.example.test/terms?draft=1#scope"
SYNTHETIC_EVAL_URL = "https://eval.example.test/checks/run-01"
SYNTHETIC_PROVIDER_URL = "https://provider.example.test"
SYNTHETIC_CLIENT_URL = "https://client.example.test"


def _png_bytes(width: int = 8, height: int = 8, rgb: tuple[int, int, int] = (30, 58, 138)) -> bytes:
    """Create a small valid RGB PNG image using only the standard library."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(kind + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)

    row = b"\x00" + bytes(rgb) * width
    raw = row * height
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def _write_synthetic_config(config_path: Path, logo_path: Path) -> None:
    """Write a complete synthetic INI configuration with URL-shaped facts."""
    content = f"""[provider]
legal_name = Example Provider LLC
trade_name = Example Provider
entity_type = Limited Liability Company
state_of_formation = Delaware
address_line1 = 100 Synthetic Way
address_line2 = Suite 10
city = Exampleton
state = DE
postal_code = 19901
country = USA
email = provider@example.test
phone = +1-555-0100
website = {SYNTHETIC_PROVIDER_URL}
signatory_name = Jordan Example
signatory_title = Principal

[client]
legal_name = Sample Client Corp.
trade_name = Sample Client
entity_type = Corporation
state_of_formation = New York
address_line1 = 200 Fixture Avenue
address_line2 = Floor 2
city = Sample City
state = NY
postal_code = 10001
country = USA
email = legal@client.example.test
phone = +1-555-0101
website = {SYNTHETIC_CLIENT_URL}
signatory_name = Taylor Sample
signatory_title = Operations Lead

[agreement]
title = Agentic Development Services Agreement
contract_id = ADSA-TEST-0001
agreement_date = 2026-06-01
effective_date = 2026-06-15
term = Eight (8) weeks from the effective date.
governing_law = New York
venue = New York County, New York
services_summary = Offline workflow prototype referencing {SYNTHETIC_REFERENCE_URL} as plain text.
project_name = Synthetic Offline Verification Project
fee_type = Fixed fee
fee_amount = USD 10,000
deposit = USD 2,500 due at signing
payment_terms = Net fifteen (15) days from invoice date.
revision_rounds = Two (2) included review rounds.
delivery_schedule = Discovery: 1 week; Build: 5 weeks; Evaluation: 2 weeks.
acceptance_period_days = 10
support_period_days = 30
warranty_days = 30

[agentic_development]
system_description = Bounded synthetic document-preparation workflow.
autonomy_level = Human approval required before external actions.
human_in_loop = Required for all release and communication steps.
model_or_stack = Synthetic local configuration.
deployment_environment = Isolated non-production environment.
evaluation_plan = Offline regression suite documented at {SYNTHETIC_EVAL_URL} for reference only.
monitoring_plan = Local structured run logs and review checklist.
excluded_uses = No regulated or autonomous production decisioning.

[confidentiality_data]
client_data = Synthetic fixture materials provided for testing.
provider_data = Reusable templates and local generation logic.
privacy_terms = Keep all materials strictly local during evaluation.
retention_period_days = 30
backup_policy = Delete temporary synthetic artifacts after review.

[ip]
pre_existing_ip = Each party retains its pre-existing materials.
work_product_owner = Client owns project-specific deliverables upon payment.
license_back = Non-exclusive license to embedded pre-existing components.
open_source_policy = Third-party components remain under their own licenses.

[risk]
liability_cap = Fees paid under the applicable statement of work.
indemnity_summary = Mutual responsibility for gross negligence or unlawful acts.
ai_specific_notice = Generated outputs require human review prior to use.

[branding]
logo_path = {logo_path}
logo_monogram = EP
brand_name = Example Provider
brand_tagline = Synthetic offline test fixture
accent_color = #1E3A8A
accent_color_dark = #0F172A
accent_color_soft = #EEF2FF
muted_color = #64748B
border_color = #E2E8F0
zebra_color = #F8FAFC
watermark_enabled = yes
watermark_text = TEST DRAFT
cover_page_enabled = yes
letterhead_enabled = yes
header_enabled = yes
footer_enabled = yes
envelope_enabled = yes
footer_text = Synthetic test document only - not legal advice.

[envelope]
recipient_attention = Attn: Synthetic Review
postage_box_text = POSTAGE
include_return_address = yes
"""
    config_path.write_text(content, encoding="utf-8")


def _snapshot_hashes(directory: Path) -> dict[str, str]:
    """Return a map of relative paths to SHA-256 digests for files in directory."""
    digests: dict[str, str] = {}
    for path in sorted(directory.rglob("*")):
        if path.is_file():
            rel = path.relative_to(directory).as_posix()
            digests[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return digests


class _OfflineGuard:
    """Block and record DNS, outbound socket, and subprocess calls in scope."""

    def __init__(self) -> None:
        self.blocked_calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []
        self._stack = contextlib.ExitStack()

    def _make_blocker(self, name: str):
        def _blocked(*args: Any, **kwargs: Any) -> Any:
            self.blocked_calls.append((name, args, kwargs))
            raise RuntimeError(f"Blocked call across offline boundary: {name}")

        return _blocked

    def __enter__(self) -> _OfflineGuard:
        targets: list[tuple[Any, str, str]] = [
            # DNS lookups
            (socket, "getaddrinfo", "socket.getaddrinfo"),
            (socket, "gethostbyname", "socket.gethostbyname"),
            (socket, "gethostbyname_ex", "socket.gethostbyname_ex"),
            (socket, "gethostbyaddr", "socket.gethostbyaddr"),
            (socket, "getnameinfo", "socket.getnameinfo"),
            # Outbound socket connections
            (socket, "create_connection", "socket.create_connection"),
            (socket.socket, "connect", "socket.socket.connect"),
            (socket.socket, "connect_ex", "socket.socket.connect_ex"),
            (socket.socket, "sendto", "socket.socket.sendto"),
            # External process launches
            (subprocess, "Popen", "subprocess.Popen"),
            (subprocess, "run", "subprocess.run"),
            (subprocess, "call", "subprocess.call"),
            (subprocess, "check_call", "subprocess.check_call"),
            (subprocess, "check_output", "subprocess.check_output"),
            (os, "system", "os.system"),
            (os, "popen", "os.popen"),
            (os, "execv", "os.execv"),
            (os, "execve", "os.execve"),
        ]
        if hasattr(os, "posix_spawn"):
            targets.append((os, "posix_spawn", "os.posix_spawn"))

        for obj, attr, label in targets:
            self._stack.enter_context(mock.patch.object(obj, attr, new=self._make_blocker(label)))
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self._stack.close()


class OfflineGenerationTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.inputs_dir = self.root / "inputs"
        self.outputs_dir = self.root / "outputs"
        self.inputs_dir.mkdir()
        self.outputs_dir.mkdir()

        self.template_path = self.inputs_dir / "agentic_development_agreement.md"
        shutil.copyfile(TEMPLATE_SOURCE, self.template_path)

    def _assert_nonempty_pdf(self, path: Path) -> None:
        self.assertTrue(path.is_file(), f"Expected PDF file to exist: {path}")
        data = path.read_bytes()
        self.assertGreater(len(data), 0, f"PDF file is empty: {path}")
        self.assertTrue(data.startswith(b"%PDF-"), f"File does not start with %PDF-: {path}")
        self.assertIn(b"%%EOF", data.rstrip()[-64:], f"File does not end with %%EOF: {path}")

    def _run_generator(
        self,
        config_path: Path,
        out_pdf: Path,
        markdown_out: Path,
        envelope_out: Path,
    ) -> tuple[int, str, list[tuple[str, tuple[Any, ...], dict[str, Any]]]]:
        argv = [
            "generate_contract.py",
            "--config",
            str(config_path),
            "--template",
            str(self.template_path),
            "--out",
            str(out_pdf),
            "--markdown-out",
            str(markdown_out),
            "--envelope-out",
            str(envelope_out),
        ]
        stdout = io.StringIO()
        with _OfflineGuard() as guard:
            try:
                with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(stdout):
                    exit_code = generate_contract.main()
            finally:
                blocked = list(guard.blocked_calls)
        return exit_code, stdout.getvalue(), blocked

    def _assert_url_facts_plain_text(self, markdown_path: Path) -> None:
        self.assertTrue(markdown_path.is_file(), f"Expected Markdown file to exist: {markdown_path}")
        text = markdown_path.read_text(encoding="utf-8")
        self.assertGreater(len(text.strip()), 0, "Filled Markdown is empty")
        for url in (SYNTHETIC_REFERENCE_URL, SYNTHETIC_EVAL_URL):
            self.assertIn(url, text, f"Expected URL-shaped fact verbatim in Markdown: {url}")
            self.assertNotIn(f"]({url})", text, f"URL was unexpectedly converted into a Markdown link: {url}")
            self.assertNotIn(f'href="{url}"', text, f"URL was unexpectedly converted into an HTML link: {url}")

    def test_full_package_with_local_test_image(self) -> None:
        logo_path = self.inputs_dir / "test_logo.png"
        logo_path.write_bytes(_png_bytes())
        config_path = self.inputs_dir / "synthetic_full.ini"
        _write_synthetic_config(config_path, logo_path)

        before = _snapshot_hashes(self.inputs_dir)
        out_pdf = self.outputs_dir / "contract_full.pdf"
        markdown_out = self.outputs_dir / "contract_full.md"
        envelope_out = self.outputs_dir / "envelope_full.pdf"

        exit_code, _, blocked = self._run_generator(config_path, out_pdf, markdown_out, envelope_out)

        self.assertEqual(blocked, [], f"Unexpected blocked offline-boundary calls: {blocked}")
        self.assertEqual(exit_code, 0)
        self._assert_nonempty_pdf(out_pdf)
        self._assert_nonempty_pdf(envelope_out)
        self._assert_url_facts_plain_text(markdown_out)
        self.assertEqual(_snapshot_hashes(self.inputs_dir), before, "Source inputs were modified during generation")

    def test_text_only_with_missing_logo(self) -> None:
        missing_logo_path = self.inputs_dir / "does_not_exist_logo.png"
        self.assertFalse(missing_logo_path.exists())
        config_path = self.inputs_dir / "synthetic_text_only.ini"
        _write_synthetic_config(config_path, missing_logo_path)

        before = _snapshot_hashes(self.inputs_dir)
        out_pdf = self.outputs_dir / "contract_text_only.pdf"
        markdown_out = self.outputs_dir / "contract_text_only.md"
        envelope_out = self.outputs_dir / "envelope_text_only.pdf"

        exit_code, _, blocked = self._run_generator(config_path, out_pdf, markdown_out, envelope_out)

        self.assertEqual(blocked, [], f"Unexpected blocked offline-boundary calls: {blocked}")
        self.assertEqual(exit_code, 0)
        self._assert_nonempty_pdf(out_pdf)
        self._assert_nonempty_pdf(envelope_out)
        self._assert_url_facts_plain_text(markdown_out)
        self.assertEqual(_snapshot_hashes(self.inputs_dir), before, "Source inputs were modified during generation")

    def test_guard_records_blocked_calls_even_when_exception_is_caught(self) -> None:
        with _OfflineGuard() as guard:
            for call in (
                lambda: socket.getaddrinfo("blocked.example.test", 443),
                lambda: socket.create_connection(("blocked.example.test", 443), timeout=1),
                lambda: subprocess.run(["echo", "blocked"], check=False),
            ):
                try:
                    call()
                except RuntimeError:
                    pass
            recorded_names = [entry[0] for entry in guard.blocked_calls]

        self.assertEqual(
            recorded_names,
            ["socket.getaddrinfo", "socket.create_connection", "subprocess.run"],
        )

    def test_process_state_restored_after_generation(self) -> None:
        orig_argv = list(sys.argv)
        orig_cwd = os.getcwd()
        orig_getaddrinfo = socket.getaddrinfo
        orig_create_connection = socket.create_connection
        orig_socket_connect = socket.socket.connect
        orig_popen = subprocess.Popen
        orig_system = os.system

        logo_path = self.inputs_dir / "restore_logo.png"
        logo_path.write_bytes(_png_bytes())
        config_path = self.inputs_dir / "synthetic_restore.ini"
        _write_synthetic_config(config_path, logo_path)

        exit_code, _, blocked = self._run_generator(
            config_path,
            self.outputs_dir / "contract_restore.pdf",
            self.outputs_dir / "contract_restore.md",
            self.outputs_dir / "envelope_restore.pdf",
        )

        self.assertEqual(exit_code, 0)
        self.assertEqual(blocked, [])
        self.assertEqual(sys.argv, orig_argv)
        self.assertEqual(os.getcwd(), orig_cwd)
        self.assertIs(socket.getaddrinfo, orig_getaddrinfo)
        self.assertIs(socket.create_connection, orig_create_connection)
        self.assertIs(socket.socket.connect, orig_socket_connect)
        self.assertIs(subprocess.Popen, orig_popen)
        self.assertIs(os.system, orig_system)


if __name__ == "__main__":
    unittest.main()
