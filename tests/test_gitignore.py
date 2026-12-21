"""Local secrets, SAP system files and logs stay out of git. Example templates stay in."""

import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

IGNORED = (
    ".env",
    "private_cloud/odata/.env",
    "private_cloud/rfc/.env",
    "private_cloud/rfc/.env.local",
    "private_cloud/odata/.env.production",
    "nested/.env.backup",
    "private_cloud/rfc/config/SAP_SYSTEM_INFO",
    "private_cloud/odata/config/SAP_SYSTEM_INFO",
    "private_cloud/rfc/config/SAP_SYSTEM_INFO.S4D",
    "other/config/SAP_SYSTEM_INFO.local",
    "private_cloud/rfc/logs/tool_calls_2026-12-21.jsonl",
    "notes.jsonl",
    "private_cloud/rfc/dev_rfc.log",
    "dev_rfc.log",
    "private_cloud/rfc/config/allowed_tables.local",
    "mock_sap_odata/.local/mock-ca.pem",
    "mock_sap_odata/.local/mock-ca.key",
)

TRACKED = (
    ".env.example",
    "private_cloud/rfc/.env.example",
    "deploy.env.example",
    "private_cloud/rfc/config/SAP_SYSTEM_INFO.example",
    "private_cloud/rfc/config/allowed_tables.local.example",
    "private_cloud/rfc/logs/README.md",
)


class Gitignore(unittest.TestCase):
    def test_required_patterns_are_present(self):
        text = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for pattern in (
            ".env",
            "**/.env",
            "**/.env.*",
            "*.env.example",
            "**/config/SAP_SYSTEM_INFO*",
            "**/logs/",
            "*.jsonl",
            "dev_rfc.log",
            "allowed_tables.local",
            "mock_sap_odata/.local/",
        ):
            self.assertIn(pattern, text)

    def _is_ignored(self, path: str) -> bool:
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", "-q", "--", path],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertIn(result.returncode, (0, 1), result.stderr)
        return result.returncode == 0

    def test_secret_paths_are_ignored_and_examples_stay_tracked(self):
        for path in IGNORED:
            with self.subTest(path=path):
                self.assertTrue(self._is_ignored(path), path)
        for path in TRACKED:
            with self.subTest(path=path):
                self.assertFalse(self._is_ignored(path), path)


if __name__ == "__main__":
    unittest.main()
