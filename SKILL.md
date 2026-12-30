---
name: agentic-contract-skill
description: >-
  Generate draft CompleteTech agentic contract PDFs, Markdown, and #10 envelopes from approved INIs. Not for legal advice or sending.
version: 1.0.9
metadata:
  author: CompleteTech LLC
  tags:
    - contracts
    - agreements
    - pdf-generation
    - agentic-development
    - templates
  openclaw:
    skillKey: agentic-contract-skill
    homepage: https://github.com/CompleteTech-LLC/agentic-contract-skill
    requires:
      bins:
        - python3
    install:
      - kind: uv
        package: pyyaml==6.0.3
      - kind: uv
        package: reportlab==4.5.1
      - kind: uv
        package: jinja2==3.1.6
---

# Agentic Contract Skill

## At a Glance

| What it creates | Best for | Output |
|---|---|---|
| Agentic development agreement package | Approved service terms, pilot agreements, governance clauses, and signature-review packets | Branded PDF, filled Markdown, optional #10 envelope |

Turns verified provider, client, scope, fee, timeline, human-review, evaluation, monitoring, and excluded-use facts into a draft CompleteTech-style agreement package.

## Purpose

Use this skill when approved business terms need to become a structured, local draft agreement package for bounded agentic workflow engagements, scoped pilots, review packets, and reusable contract templates.

**Do NOT use for:**
- Replacing qualified legal review, drafting custom legal advice, or certifying compliance.
- Inventing client facts, pricing, legal authority, acceptance, or signature approvals.
- Sending contracts, submitting documents to external services, issuing invoices, or approving delivery.
- Converting unapproved proposal terms into binding commitments.

## Included Contract Artifacts

| Artifact | Purpose |
|---|---|
| Agreement PDF | Branded Agentic Development Services Agreement draft for review and signature workflows. |
| Filled Markdown | Source text for review, redlines, and archival records. |
| Branded presentation | Optional cover, letterhead, header, footer, and watermark. |
| Addressed envelope | Optional #10 envelope PDF for physical delivery packages. |

## Boundaries

| This skill does | This skill does not |
|---|---|
| Generate draft agreement artifacts from verified terms. | Replace legal review or create legal advice. |
| Render branded PDFs and filled Markdown locally. | Invent client facts, pricing, authority, or approvals. |
| Optionally render an addressed #10 envelope PDF. | Issue invoices, approve delivery, or send documents. |
| Keep unknown facts as `TBD`. | Convert unapproved proposal terms into commitments. |

## Prerequisites

- **Runtime:** Python 3.12 (shared CI baseline) in a local virtual environment.
- **Python packages:** Install from [requirements.txt](requirements.txt) — `reportlab==4.5.1` (PDF rendering), `jinja2==3.1.6` (template rendering), and `pyyaml==6.0.3` (frontmatter and quality checks).
- **External accounts or keys:** None required. Generation runs offline and does not use API keys, cloud services, or outbound network access.
- **Full checkout (optional):** Clone the full repository if you want `assets/logo.png` embedded and want to run the checkout validation scripts.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

## Resource Guide

The table below distinguishes the **generator** (used to produce contract drafts) from **checkout validation scripts** (used in a full repository checkout to verify structure and quality, not to generate client contracts).

| Resource | Category | Role |
|---|---|---|
| [generate_contract.py](generate_contract.py) | Generator script | Primary CLI that builds the agreement PDF, filled Markdown, and optional #10 envelope. |
| [scripts/validate_package.py](scripts/validate_package.py) | Checkout validation | Read-only package contract check for required files, manifest, links, and PNG structure. |
| [scripts/validate_quality.py](scripts/validate_quality.py) | Checkout validation | Full checkout quality gate (compile, Ruff, YAML/JSON/INI parse, smoke test, bundle check). |
| [references/agentic_development_agreement.md](references/agentic_development_agreement.md) | Template | Packaged agreement template with Jinja2 placeholders. |
| [config.ini](config.ini) | Configuration | Default provider, client, agreement, agentic-development, branding, and envelope settings. |
| [client_config.example.ini](client_config.example.ini) | Configuration example | Client-specific override example. |
| [examples/minimum_client_override.ini](examples/minimum_client_override.ini) | Example override | Minimal runnable override for smoke tests. |
| [examples/northwind_support_triage.ini](examples/northwind_support_triage.ini) | Example override | Complete synthetic override for a draft demonstration run. |
| [requirements.txt](requirements.txt) | Dependency pin | Runtime Python dependency pins (`reportlab`, `jinja2`, `pyyaml`). |
| [skill-package.json](skill-package.json) | Metadata | Package manifest consumed by checkout validation. |
| [BRAND_ASSETS.md](BRAND_ASSETS.md) | Policy | Trademark and brand-asset usage rules. |
| [ONBOARDING.md](ONBOARDING.md) | Guide | First-run setup and safe demonstration walkthrough. |

### Logo Asset and Monogram Fallback

The primary logo file `assets/logo.png` is a **binary asset present in a full Git checkout** and intentionally **omitted from text-only ClawHub bundles** (excluded via `*.png` in `.clawhubignore`). If `[branding].logo_path` is unset, missing, or unreadable, `draw_logo_badge()` in [generate_contract.py](generate_contract.py) falls back to a rounded-rectangle vector monogram badge using `[branding].logo_monogram` (defaulting to `CT`, truncated to three characters) styled with `[branding].accent_color` and white.

## Required Inputs

| Input Area | Required Facts |
|---|---|
| Provider | Legal name, trade name, entity type, formation state, mailing address, email, phone, website, signatory name, signatory title. |
| Client | Legal name, entity type, address, signatory name, signatory title. |
| Project | Contract ID, effective date, project name, services summary, timeline, fee amount, payment terms. |
| Agentic development | System description, autonomy level, human-review requirements, model or stack, deployment environment, evaluation plan, monitoring plan, excluded uses. |
| Branding | Watermark text, monogram, accent color, letterhead, header, footer, and envelope settings. |

| Rule | Requirement |
|---|---|
| Unknown values | Use `TBD` unless the user explicitly asks for demo placeholders. |
| Real commitments | Do not invent legal terms, company facts, pricing, authority, or signature approval. |

## Quality Rules

| Rule | Requirement |
|---|---|
| Verified facts only | Do not invent legal terms, company facts, client facts, authority, acceptance, pricing, or signature approval. |
| Legal text | Preserve demonstration disclaimers unless the user supplies replacement counsel-reviewed terms. |
| Unknown values | Keep unknown provider, client, agreement, delivery, and agentic-development values as `TBD`. |
| Artifact status | Treat generated PDFs and Markdown as draft artifacts until the user confirms the terms and facts. |
| Approval and consent | Require explicit human review and approval before sharing, signing, or treating any draft as agreed. |
| Skill boundary | Keep contract generation separate from proposals, invoices, delivery records, security signoff, email copy, and delivery packaging decisions. |
| Existing files | Do not overwrite user-specific config or existing generated outputs; write to new paths unless asked to replace them. |

## Configuration Toggles

In `[branding]`:

```ini
watermark_enabled = yes
watermark_text = DEMO DRAFT
letterhead_enabled = yes
header_enabled = yes
footer_enabled = yes
envelope_enabled = yes
```

Set any toggle to `no` to disable that feature. The envelope is generated as a separate #10 envelope PDF when `envelope_enabled = yes`.

## Generator

All `output/...` destinations below are **new generated outputs** created by running the generator, not files required to exist in the checkout. Choose fresh filenames whenever retaining earlier runs.

### Working CLI Equivalent

```bash
python generate_contract.py \
  --config config.ini examples/northwind_support_triage.ini \
  --out output/northwind-contract-draft.pdf \
  --markdown-out output/northwind-contract-draft.md \
  --envelope-out output/northwind-envelope-draft.pdf

python generate_contract.py \
  --config config.ini examples/minimum_client_override.ini \
  --out output/minimal-contract-draft.pdf \
  --no-envelope
```

### Illustrative Host Pseudocode

> The `run_script(...)` call below is **illustrative host pseudocode** for agent environments that expose a script-runner tool. It is **not** a function bundled in this repository; use the CLI commands above directly in a shell.

```text
run_script("generate_contract.py", [
  "--config", "config.ini", "examples/northwind_support_triage.ini",
  "--out", "output/northwind-contract-draft.pdf",
  "--markdown-out", "output/northwind-contract-draft.md",
  "--envelope-out", "output/northwind-envelope-draft.pdf",
])
```

## Agent Operating Guidance

| Step | Action |
|---|---|
| 1 | Read the user's verified business profile or provided inputs. |
| 2 | Create or update an override INI; keep unknown details as `TBD`. |
| 3 | Preserve demonstration disclaimers unless the user supplies replacement counsel-reviewed text. |
| 4 | Run [generate_contract.py](generate_contract.py) to a new output path under `output/`. |
| 5 | Return links to the generated draft PDF, filled Markdown, and optional envelope PDF. |
| 6 | State that the document is a demonstration template, not legal advice, unless counsel-reviewed terms were supplied. |
| 7 | Preserve existing client-specific configs and outputs unless the user asks to regenerate or replace them. |

## Customizing the Contract

Edit [references/agentic_development_agreement.md](references/agentic_development_agreement.md) to change clauses, add jurisdiction-specific language, or include statement-of-work text.

| Markdown Feature | Supported Form |
|---|---|
| Headings | `#`, `##`, and `###` |
| Paragraphs | Plain text separated by blank lines |
| Lists | `-` bullet lists |
| Tables | Simple Markdown tables |
| Emphasis | `**bold**` inline emphasis |
| Callouts | Block quotes beginning with `>` |
| Page breaks | `[PAGE_BREAK]` |

## Troubleshooting

| Error | Cause | Solution |
|---|---|---|
| `FileNotFoundError: Missing config file(s): ...` | An INI path passed to `--config` does not exist or the command was run outside the skill root. | Verify the file path, run from the skill root, or pass an existing override such as `examples/northwind_support_triage.ini`. |
| `ModuleNotFoundError` (`reportlab`, `jinja2`, or `yaml`) | The active Python interpreter is missing packages from [requirements.txt](requirements.txt). | Activate the project virtual environment and run `python -m pip install -r requirements.txt` with the same interpreter. |
| `jinja2.exceptions.UndefinedError` | The template references a placeholder key missing from the INI/context; rendering uses `StrictUndefined`. | Add the missing section/key to your override INI or correct the placeholder name in the template. |
| Monogram badge rendered instead of logo | `assets/logo.png` is absent (for example in a text-only bundle) or `[branding].logo_path` cannot be loaded. | Expected fallback behavior; use a full checkout for the PNG logo or customize `[branding].logo_monogram` (up to 3 characters). |

## Limitations

- **Not legal advice:** The packaged agreement is a demonstration template and must be reviewed by qualified counsel before real use.
- **Local draft only:** No outbound network calls, e-signature routing, message sending, approval recording, or invoicing workflows are included.
- **Strict template keys:** Jinja2 renders with `StrictUndefined`, so custom templates fail immediately on missing keys rather than inserting blank text.
- **Text-only bundle assets:** Registry bundles omit binary files such as `assets/logo.png`; those runs use the vector monogram fallback (`CT` by default).
- **Markdown subset:** Custom templates only support the Markdown constructs listed in [Customizing the Contract](#customizing-the-contract).
- **Package checks are structural:** [scripts/validate_package.py](scripts/validate_package.py) does not verify legal accuracy, factual completeness, or visual PDF layout.

## Network Boundary

| Boundary | Status |
|---|---|
| Runtime model | Local-only document generation. |
| Outbound network helpers | Not included. |
| Callbacks or telemetry | Not included. |
| External metadata posting | Not included. |
| Contract data handling | Remains in local inputs and user-selected output files. |
