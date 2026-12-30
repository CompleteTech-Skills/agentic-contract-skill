<!-- showcase:banner:start -->
<p align="center">
  <img src="docs/images/banner.png" alt="agentic-contract-skill by CompleteTech LLC" width="100%">
</p>
<!-- showcase:banner:end -->

<!-- showcase:nav:start -->
**CompleteTech LLC Skills** · [Start here](ONBOARDING.md) · [Agent instructions](SKILL.md) · [Skill library](https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill/blob/main/references/skill-family.md) · [Contributing](CONTRIBUTING.md)
<!-- showcase:nav:end -->

<div align="center">

# Agentic Contract Skill

<!-- showcase:badges:start -->
![Language Python](https://img.shields.io/badge/language-Python-1E3A8A)
![Agent skill](https://img.shields.io/badge/agent%20skill-Claude%20%7C%20Codex-005ADD)
![License MIT](https://img.shields.io/badge/license-MIT-64748B)
<!-- showcase:badges:end -->

<!-- showcase:tagline:start -->
<!-- showcase:tagline:generated sha256=e39548cceed3bc54968f827d4228f8a125782d5b3d0bb17b1694c55c09056b28 -->
**Generate branded CompleteTech LLC services agreement PDFs with cover, letterhead, watermark and addressed envelope from approved terms.**
<!-- showcase:tagline:end -->

</div>

---

A configurable, branded PDF skill for CompleteTech LLC Agentic Development Services Agreements.

## About

Part of the CompleteTech LLC agentic services skill library. This skill generates branded agreement artifacts for bounded agentic development services using verified provider, client, project, and governance facts.

## OpenClaw / ClawHub Metadata

- Skill key: `agentic-contract-skill`
- Version: `1.0.9` (from `SKILL.md`)
- Homepage: https://github.com/CompleteTech-Skills/agentic-contract-skill
- README: https://github.com/CompleteTech-Skills/agentic-contract-skill#readme
- Runtime binaries: `python3`
- Python packages: `reportlab==4.5.1`, `jinja2==3.1.6`, `pyyaml==6.0.3`
- Intended registry/discovery tags: `latest`, `completetech`, `codex-skill`, `agentic-development`, `agentic-workflows`, `agreement`, `agent-skills`, `contract`, `pdf-generator`, `python`, `reportlab`
- License: repository code, templates, and documentation use MIT; the repository is prepared for ClawHub publishing, not yet published (see `CLAW_HUB_PUBLISHING.md`).
- Brand assets: CompleteTech LLC names, logos, seals, and brand assets are reserved; see `BRAND_ASSETS.md`.

## Workflow Diagram

Source: [assets/diagrams/workflow.mmd](assets/diagrams/workflow.mmd).


```mermaid
flowchart LR
  A[Provider and client facts] --> B[Config and overrides]
  C[Agentic development terms] --> B
  B --> D[Agreement template render]
  D --> E[Contract PDF]
  D --> F[Filled Markdown]
  D --> G[Addressed envelope]
  classDef source fill:#eef6ff,stroke:#3778c2,color:#102a43;
  classDef process fill:#fff7e6,stroke:#c97a12,color:#3d2600;
  classDef output fill:#eefaf0,stroke:#2f8f46,color:#12351d;
  class A,C source;
  class B,D process;
  class E,F,G output;
```

## What It Does

- Generates branded agreement package artifacts from verified provider, client, project, commercial, and governance facts.
- Supports base config plus override files so demos and client-specific packages can reuse the same generator.
- Produces contract PDF, filled Markdown, and optional addressed envelope output.
- Keeps legal terms, commercial authority, billing, delivery, and packaging boundaries explicit.

## Contents

- `SKILL.md` - operating instructions, contract boundaries, input rules, and generator guidance.
- `generate_contract.py` - root CLI entry point for agreement package generation.
- `config.ini` - default provider, agreement, branding, and envelope configuration.
- `client_config.example.ini` - example client override configuration.
- `examples/` - runnable override inputs: `minimum_client_override.ini` and `northwind_support_triage.ini`.
- `references/` - the packaged agreement template, `agentic_development_agreement.md`, and a README for the folder.
- `templates/` - a copy of the agreement template with a `.j2` suffix.
- `assets/diagrams/workflow.mmd` - Mermaid source for the workflow diagram.
- `assets/examples/` - rendered Northwind example files linked from the Example section.
- `assets/` - logos, icon, and social preview, with artwork provenance in `PROMPTS.md`.
- `preview/` - rendered page images, including the cover preview in this README.
- `output/` - generated demo files from the Quick Start command.
- `scripts/` - `validate_package.py` checks the full checkout; `validate_quality.py` runs lint, parser, diagram, and smoke checks.
- `tests/` - synthetic regression tests for `scripts/validate_package.py`.
- `build_branded_artifacts_in_6_steps.ipynb` - Jupyter notebook that builds a branded contract package step by step.
- `.github/workflows/` - GitHub Actions for the package check and the quality check.
- `skill-package.json` - package manifest with the entry point, example inputs, and network mode.
- `requirements.txt` - Python dependencies for contract rendering.

## Quick Start

```bash
pip install -r requirements.txt

python3 generate_contract.py --config config.ini \
  --out output/agentic_development_contract_demo.pdf
```

`config.ini` holds demo values. Replace them with your own before real use.

The contract generator creates:

- A PDF contract at the `--out` path.
- A filled Markdown source file at the `--markdown-out` path, or beside the PDF by default.
- A separate printable #10 envelope PDF unless `--no-envelope` is given or `envelope_enabled = no`.

### Checks

Run the repository checks from the repository root. `scripts/validate_quality.py` needs `ruff` and `pyright` on the `PATH`. It skips Mermaid rendering unless `mmdc` is installed; use `--skip-mermaid` to skip it on purpose. The quality workflow in `.github/workflows/quality.yml` installs the tools with:

```bash
python3 -m pip install -r requirements.txt ruff pyyaml
npm install -g @mermaid-js/mermaid-cli pyright
```

Then run:

```bash
python3 scripts/validate_quality.py
python3 scripts/validate_package.py
python3 -m unittest discover -s tests -p 'test_package_*.py' -v
```

`validate_package.py` is read-only and uses only the standard library.

## Example

![Cover page from the default config.ini demo run](preview/contract_page-1.png)

The image above is the cover page from the default `config.ini` demo. The full seven-page render of the Northwind package is [assets/examples/example.png](assets/examples/example.png). The command below regenerates `example.md`, `example.pdf` and `example-envelope.pdf`. The DOCX file and the PNG render are not made by the generator.

Example files: [Markdown](assets/examples/example.md) · [PDF](assets/examples/example.pdf) · [DOCX](assets/examples/example.docx) · [Envelope PDF](assets/examples/example-envelope.pdf).

**Agreement package: Northwind Trading Co. — Customer Support Email Triage Agent (Pilot)**

```bash
python3 generate_contract.py \
  --config config.ini examples/northwind_support_triage.ini \
  --out assets/examples/example.pdf \
  --markdown-out assets/examples/example.md \
  --envelope-out assets/examples/example-envelope.pdf
```

Example package (realistic demonstration data):

- Contract: `ADSA-2026-0142`, an 8-week, USD 28,000 fixed-fee Agentic Development Services Agreement between CompleteTech LLC and Northwind Trading Co.
- System: bounded customer support email-triage agent — classify, draft, and route inbound support email.
- Governance: human approval required before any customer-facing send; sandbox-only until acceptance.
- Delivery inputs: approved service summary, evaluation plan, monitoring plan, excluded uses, fee, and payment terms.
- Packaging handoff: use `agentic-envelope-skill` for final recipient metadata, attachment manifest, and delivery-readiness review. `SKILL.md` keeps delivery packaging decisions outside this skill.

## Inputs

### Options

| Option | Default | What it sets |
|---|---|---|
| `--config` | `config.ini` | One or more INI files. Later files override earlier ones. |
| `--template` | `references/agentic_development_agreement.md` | Agreement Markdown template. |
| `--out` | `output/agentic_development_contract.pdf` | Contract PDF path. |
| `--markdown-out` | `--out` path with a `.md` suffix | Filled Markdown path. |
| `--envelope-out` | `addressed_envelope.pdf` in the `--out` folder | Envelope PDF path. |
| `--no-envelope` | off | Skip the envelope PDF for this run. |
| `--no-cover` | off | Skip the cover page for this run, even if enabled in config. |

### Overrides

Pass multiple INI files; later files override earlier files:

```bash
python3 generate_contract.py \
  --config config.ini examples/minimum_client_override.ini \
  --out output/acme_contract.pdf \
  --envelope-out output/acme_envelope.pdf
```

Skip the envelope for one run:

```bash
python3 generate_contract.py --config config.ini --out output/no_envelope_contract.pdf --no-envelope
```

### Toggles

In `[branding]`:

```ini
watermark_enabled = yes
watermark_text = DEMO DRAFT
cover_page_enabled = yes
letterhead_enabled = yes
header_enabled = yes
footer_enabled = yes
envelope_enabled = yes
```

Each toggle accepts `yes` or `no`. A missing toggle counts as `yes`.

- `watermark_enabled` draws `watermark_text` on each page and on the envelope.
- `cover_page_enabled` adds a cover page. `--no-cover` skips it for one run. When the cover is on, page 1 is the cover, so no letterhead band or compact header is drawn on it.
- `letterhead_enabled` draws the letterhead band on the first page when the cover page is off.
- `header_enabled` draws the compact header on every page after the first. On the first page it is used only when the cover page is off and `letterhead_enabled` is off.
- `footer_enabled` draws the footer, with the text from `footer_text`.
- `envelope_enabled` controls the separate envelope PDF. `--no-envelope` skips it for one run.

## Assets

- `assets/logo.png` - CompleteTech LLC primary logo, used on the contract cover, letterhead, header, and envelope. The path is set by `logo_path` in `[branding]`. If the file is missing, a text monogram is drawn instead.

## Brand Notes

Use a direct, bounded, implementation-focused tone. Do not treat the demo contract as legal advice, and do not invent commercial authority, client acceptance, billing approval, signatures, security signoff, or mailing readiness.

## Runtime Permissions

- Reads the INI files and agreement template named by the command. The configured logo is read when present.
- Writes the filled Markdown, contract PDF, and, when enabled, addressed envelope PDF to the selected output paths. It creates missing output folders. Existing files at those paths are replaced without a prompt.
- Generation runs locally and does not need network access. Installing the listed Python packages may contact package indexes.

## Network Boundary

This skill is local-only. It does not include outbound network helpers, callbacks, or any helper that posts contract run metadata to an external service.

## Notes

### Legal Note

The contract template is a demonstration template, not legal advice. Replace it with counsel-reviewed terms before any real engagement.

## License

Code, templates, and documentation are licensed under the MIT License. CompleteTech LLC names, logos, seals, and brand assets are reserved and are not licensed for reuse except to identify this project. See `LICENSE` and `BRAND_ASSETS.md`.

<!-- showcase:credit:start -->
<!-- generated-by: github-showcase-skill v=1.0.0 std=ct-std-v1 -->
<p align="center"><sub>README styled with <a href="https://github.com/CompleteTech-Skills/github-showcase-skill">github-showcase-skill</a> by CompleteTech LLC · <a href="https://github.com/CompleteTech-Skills/github-showcase-skill#quick-start">Get the skill</a></sub></p>
<!-- showcase:credit:end -->

<!-- showcase:footer:start -->
<p align="center">
  <a href="https://www.complete.tech">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo-dark.png">
      <img src="https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo.png" alt="CompleteTech LLC" width="200">
    </picture>
  </a>
  <br>
  Built by <a href="https://www.complete.tech">CompleteTech LLC</a> · Innovation at Every Integration
</p>
<!-- showcase:footer:end -->
