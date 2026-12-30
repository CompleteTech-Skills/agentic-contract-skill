"""Verify Codex invocation policy metadata stays aligned with the package manifest."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "skill-package.json"
OPENAI_YAML_PATH = ROOT / "agents" / "openai.yaml"


class AgentPolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        self.agent_metadata = yaml.safe_load(OPENAI_YAML_PATH.read_text(encoding="utf-8"))

    def test_allow_implicit_invocation_is_boolean_false(self) -> None:
        self.assertIsInstance(self.agent_metadata, dict)
        policy = self.agent_metadata.get("policy")
        self.assertIsInstance(policy, dict)
        allow_implicit = policy.get("allow_implicit_invocation")
        self.assertIs(allow_implicit, False)

    def test_default_prompt_names_activation_key(self) -> None:
        self.assertIsInstance(self.manifest, dict)
        skill_name = self.manifest.get("skill_name")
        self.assertIsInstance(skill_name, str)
        self.assertTrue(skill_name)

        self.assertIsInstance(self.agent_metadata, dict)
        interface = self.agent_metadata.get("interface")
        self.assertIsInstance(interface, dict)
        default_prompt = interface.get("default_prompt")
        self.assertIsInstance(default_prompt, str)
        self.assertIn(f"${skill_name}", default_prompt)


if __name__ == "__main__":
    unittest.main()
