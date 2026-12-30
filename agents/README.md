# Agent Metadata and Explicit Invocation Policy

This folder holds [`openai.yaml`](openai.yaml), the Codex-specific skill metadata next to the portable skill instructions in [`SKILL.md`](../SKILL.md) and the package manifest in [`skill-package.json`](../skill-package.json).

## Why Explicit Invocation Is Required

In [`openai.yaml`](openai.yaml), the Codex policy block sets:

```yaml
policy:
  allow_implicit_invocation: false
```

That setting instructs Codex **not** to invoke `agentic-contract-skill` implicitly based on a casual prompt. The skill must be selected explicitly using its activation key (`agentic-contract-skill`) before it prepares contract artifacts.

Explicit invocation is intentional for a contract-preparation skill:

- Agreement drafts carry legal, commercial, and governance implications and must not be generated silently as a side effect of an unrelated request.
- The operator should consciously confirm which provider, client, project, and governance terms are supplied before rendering PDFs or Markdown.
- Keeping `allow_implicit_invocation` set to boolean `false` preserves the boundary between general conversation and intentional draft generation.

`openai.yaml` also defines a `default_prompt` that names the activation key from [`skill-package.json`](../skill-package.json) (`$agentic-contract-skill`). Automated coverage in [`tests/test_agent_policy.py`](../tests/test_agent_policy.py) checks both that `allow_implicit_invocation` remains boolean `false` and that `default_prompt` names `$agentic-contract-skill`.

### Requesting a Local Draft in Codex

To request a local draft in Codex, invoke the activation key explicitly and supply the input configuration and fresh output paths:

```text
Use $agentic-contract-skill to generate a local draft agreement package from config.ini and examples/northwind_support_triage.ini, writing to output/review-draft.pdf and output/review-draft.md with --no-envelope.
```

Use verified client overrides instead of [`examples/northwind_support_triage.ini`](../examples/northwind_support_triage.ini) for real work, and leave any unknown facts as `TBD`.

## Portable Instructions vs. Codex Metadata

[`SKILL.md`](../SKILL.md) contains the portable operating instructions, boundaries, required inputs, and local CLI documentation for this skill. [`openai.yaml`](openai.yaml) is Codex-specific metadata (`interface` and `policy`) and is kept intentionally separate from `SKILL.md`.

Do **not** assume that any harness other than Codex reads `agents/openai.yaml` or enforces `policy.allow_implicit_invocation`.

### Other Harnesses Named in Issue 11

The baseline SkillEval audit (issue 11) flagged `agents/openai.yaml` (`*-CODEX-POLICY`) across six other harnesses in addition to Codex:

| Harness | Portable instructions | Codex `allow_implicit_invocation` flag | How to treat invocation |
|---|---|---|---|
| `claude-code` | [`SKILL.md`](../SKILL.md) | Do not assume this flag is read | Select `agentic-contract-skill` explicitly and follow [`SKILL.md`](../SKILL.md) |
| `copilot-cli` | [`SKILL.md`](../SKILL.md) | Do not assume this flag is read | Select `agentic-contract-skill` explicitly and follow [`SKILL.md`](../SKILL.md) |
| `hermes` | [`SKILL.md`](../SKILL.md) | Do not assume this flag is read | Select `agentic-contract-skill` explicitly and follow [`SKILL.md`](../SKILL.md) |
| `openclaw` | [`SKILL.md`](../SKILL.md) | Do not assume this flag is read | Select `agentic-contract-skill` explicitly and follow [`SKILL.md`](../SKILL.md) |
| `opencode` | [`SKILL.md`](../SKILL.md) | Do not assume this flag is read | Select `agentic-contract-skill` explicitly and follow [`SKILL.md`](../SKILL.md) |
| `pi` | [`SKILL.md`](../SKILL.md) | Do not assume this flag is read | Select `agentic-contract-skill` explicitly and follow [`SKILL.md`](../SKILL.md) |

This note does **not** claim that any of these harnesses have been tested live, nor does it make runtime compatibility claims for them. Follow each product's own skill installation and explicit activation documentation (see [`ONBOARDING.md`](../ONBOARDING.md)).

## Fallback: Explicit Selection and Local CLI

When a harness does not support or honor `agents/openai.yaml`, or when you want to run the skill directly without an agent wrapper, select the skill explicitly and invoke the documented local CLI [`generate_contract.py`](../generate_contract.py) from the repository root with fresh output paths:

```bash
python3 generate_contract.py \
  --config config.ini examples/northwind_support_triage.ini \
  --out output/local-draft.pdf \
  --markdown-out output/local-draft.md \
  --no-envelope
```

For a minimal override smoke test, replace [`examples/northwind_support_triage.ini`](../examples/northwind_support_triage.ini) with [`examples/minimum_client_override.ini`](../examples/minimum_client_override.ini) and pick new output filenames (for example `output/minimal-draft.pdf` and `output/minimal-draft.md`). If you enable an addressed #10 envelope, pass a fresh `--envelope-out` path as well.

Do not overwrite committed preview files under `assets/examples/` or existing client-specific outputs unless explicitly requested.

## Human Approval, Consent, and Sending Boundaries

Regardless of which harness or CLI command is used, these boundaries from [`SKILL.md`](../SKILL.md), [`ONBOARDING.md`](../ONBOARDING.md), [`BRANDING.md`](../BRANDING.md), and [`CONTRIBUTING.md`](../CONTRIBUTING.md) apply:

- **Drafts only:** Generated PDFs, Markdown files, and optional envelopes are draft artifacts, not legal advice. Preserve demonstration disclaimers unless the user supplies counsel-reviewed replacement terms.
- **No invented facts or authority:** Keep unknown provider, client, agreement, delivery, and agentic-development details as `TBD`. Never invent legal terms, pricing, authority, acceptance, or signature approval.
- **Human approval required:** A successful render, local check, or reused brand does not constitute approval, acceptance, or authorization to sign.
- **Consent and sending:** This generator runs locally and has no outbound network, messaging, invoicing, or publishing capability. Generating artifacts does not grant consent to send documents, issue invoices, publish packages, or launch engagements.
- **Asset rights:** Use the local brand assets only as permitted by [`BRAND_ASSETS.md`](../BRAND_ASSETS.md).

## Related Documentation

- [`SKILL.md`](../SKILL.md) — portable specialist instructions and boundaries
- [`README.md`](../README.md) — overview, CLI options, and example package
- [`ONBOARDING.md`](../ONBOARDING.md) — setup and safe demonstration walkthrough
- [`CONTRIBUTING.md`](../CONTRIBUTING.md) — compatibility and verification rules
- [`BRANDING.md`](../BRANDING.md) — identity resolution and handoff guidance
- [`config.ini`](../config.ini) — default configuration values
