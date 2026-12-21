"""FI/CO pilot hardening: high-risk RFC functions stay unreachable, and table
reads accept only the allowlist. Blocked secret tables cannot be restored.
"""

import os
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "private_cloud/rfc"))


def column(name, offset, length, kind):
    return {"FIELDNAME": name, "OFFSET": f"{offset:06d}", "LENGTH": f"{length:06d}", "TYPE": kind, "FIELDTEXT": ""}


EXPECTED_TABLES = frozenset({
    "T001", "SKA1", "SKB1", "SKAT",
    "CSKS", "CSKT", "CEPC", "CEPCT",
    "AUFK",
    "BKPF", "BSEG", "ACDOCA",
    "ANLA", "ANLB", "ANLC",
    "BNKA",
    "T005", "T007A", "T007S", "T052", "T052U",
    "EKKO", "EKPO", "RBKP", "RSEG",
    "BUT000", "LFA1", "LFB1", "KNA1", "KNB1",
    "EDIDC", "EDIDS",
})


class RfcAllowlist(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from connectors.sap_rfc_connector import (
            READ_ONLY_FUNCTIONS,
            SAPRFCConnectionUnavailable,
            SAPRFCConnector,
            SAPRFCFunctionNotAllowed,
        )
        cls.functions = READ_ONLY_FUNCTIONS
        cls.unavailable = SAPRFCConnectionUnavailable
        cls.connector_cls = SAPRFCConnector
        cls.rejected = SAPRFCFunctionNotAllowed

    def test_report_execution_and_source_read_are_rejected_before_login(self):
        self.assertNotIn("INST_EXECUTE_REPORT", self.functions)
        self.assertNotIn("RPY_PROGRAM_READ", self.functions)
        self.assertIn("RFC_READ_TABLE", self.functions)
        connector = self.connector_cls(Path("missing-system-info"), Path("missing.env"))
        self.assertFalse(connector.is_connected)
        for name in ("INST_EXECUTE_REPORT", "RPY_PROGRAM_READ"):
            with self.subTest(function=name):
                with self.assertRaises(self.rejected) as caught:
                    connector.call(name)
                self.assertIn(name, str(caught.exception))
        with self.assertRaises(self.unavailable):
            connector.call("RFC_READ_TABLE")

    def test_high_risk_tools_are_not_registered(self):
        import tools  # noqa: F401  Importing the package registers the RFC tools.
        from core.app import mcp

        names = {tool.name for tool in mcp._tool_manager.list_tools()}
        self.assertNotIn("run_report", names)
        self.assertNotIn("read_program_source", names)
        self.assertIn("read_table", names)
        self.assertIn("summarize_table", names)
        self.assertIn("list_table_fields", names)


class TableAllowlist(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        from tools.basis import table_allowlist, table_display
        cls.allowlist = table_allowlist
        cls.table = table_display

    def test_default_set_is_the_fico_pilot_and_excludes_sensitive_tables(self):
        self.assertEqual(self.allowlist.DEFAULT_ALLOWED_TABLES, EXPECTED_TABLES)
        self.assertTrue(self.allowlist.EXCLUDED_FROM_DEFAULT.isdisjoint(EXPECTED_TABLES))
        self.assertTrue(self.table._BLOCKED_TABLES.isdisjoint(EXPECTED_TABLES))
        self.assertIn("USR02", self.table._BLOCKED_TABLES)
        for name in ("LFBK", "KNBK", "BUT0BK", "PA0001", "USR02"):
            self.assertNotIn(name, EXPECTED_TABLES)

    def test_blocked_names_never_survive_the_default_set_or_a_local_override(self):
        blocked = frozenset({"USR02", "T001"})
        with patch.object(self.allowlist, "DEFAULT_ALLOWED_TABLES", frozenset({"T001", "USR02", "BKPF"})):
            allowed = self.allowlist.effective_allowed_tables(
                blocked, extra=frozenset({"USR02", "LFBK", "ZFI_DEMO"})
            )
        self.assertEqual(allowed, frozenset({"BKPF", "LFBK", "ZFI_DEMO"}))

    def test_local_file_adds_names_and_rejects_a_bad_line(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "allowed_tables.local"
            path.write_text("# comment\n\nbkpf\nZFI_DEMO  # approved locally\n", encoding="utf-8")
            self.assertEqual(self.allowlist.load_local_extra(path), frozenset({"BKPF", "ZFI_DEMO"}))
            path.write_text("NOT A TABLE\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                self.allowlist.load_local_extra(path)

    @contextmanager
    def sap(self, **call):
        with patch.object(self.table, "sap_rfc", SimpleNamespace(is_connected=True)), \
                patch.object(self.table, "call_rfc", **call) as mock:
            yield mock

    @contextmanager
    def override(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "allowed_tables.local"
            path.write_text(text, encoding="utf-8")
            with patch.dict(os.environ, {"SAP_TABLE_ALLOWLIST_FILE": str(path)}):
                yield path

    async def test_read_and_summarize_reject_non_allowlisted_tables_before_sap(self):
        rejected = ("LFBK", "PA0001", "USR02", "KNBK", "BUT0BK")
        with self.sap(return_value={}) as call:
            for name in rejected:
                with self.subTest(table=name):
                    read = await self.table.read_table(name, "BUKRS")
                    summary = await self.table.summarize_table(name, "DMBTR")
                    self.assertEqual(read["error_type"], "ValidationError", read)
                    self.assertEqual(summary["error_type"], "ValidationError", summary)
                    if name == "USR02":
                        self.assertIn("password hashes", read["error_message"])
                    else:
                        self.assertIn("allowlist", read["error_message"])
            self.assertEqual(call.call_count, 0)

    async def test_read_and_summarize_accept_allowlisted_fico_tables(self):
        columns = [column("BUKRS", 0, 4, "C")]
        summary_columns = [column("COUNTER", 0, 11, "I")]

        def fake(function, **params):
            if params.get("NO_DATA") == "X":
                return {"FIELDS": summary_columns}
            if function == "DDIF_FIELDINFO_GET":
                return {"DFIES_TAB": [{"FIELDNAME": "COUNTER", "DATATYPE": "INT4"}]}
            if function == "RFC_READ_TABLE" and params.get("QUERY_TABLE") == "BKPF":
                return {"FIELDS": summary_columns, "DATA": [{"WA": f"{'2':>11}"}]}
            return {"FIELDS": columns, "DATA": [{"WA": "1000"}]}

        with self.sap(side_effect=fake) as call:
            company = await self.table.read_table("t001", "BUKRS")
            document = await self.table.summarize_table("BKPF", "COUNTER")
        self.assertEqual((company["status"], company["table"]), ("ok", "T001"))
        self.assertEqual(company["rows"], [{"BUKRS": "1000"}])
        self.assertEqual((document["status"], document["table"], document["total"]["COUNTER"]), ("ok", "BKPF", "2"))
        queried = [
            recorded.kwargs.get("QUERY_TABLE") or recorded.kwargs.get("TABNAME")
            for recorded in call.call_args_list
        ]
        self.assertEqual(queried, ["T001", "BKPF", "BKPF", "BKPF"])

    async def test_local_override_cannot_restore_a_blocked_table(self):
        with self.override("USR02\nLFBK\nZFI_DEMO\n"):
            with self.sap(return_value={"FIELDS": [column("X", 0, 1, "C")], "DATA": []}) as call:
                blocked = await self.table.read_table("USR02", "BNAME")
                added = await self.table.read_table("ZFI_DEMO", "X")
                bank = await self.table.read_table("LFBK", "BANKN")
        self.assertEqual(blocked["error_type"], "ValidationError")
        self.assertIn("password hashes", blocked["error_message"])
        self.assertEqual(added["status"], "not_found")
        self.assertEqual(added["table"], "ZFI_DEMO")
        self.assertEqual(bank["status"], "not_found")
        self.assertEqual(bank["table"], "LFBK")
        self.assertEqual([args.args[0] for args in call.call_args_list], ["RFC_READ_TABLE", "RFC_READ_TABLE"])
        self.assertNotIn("USR02", [args.kwargs["QUERY_TABLE"] for args in call.call_args_list])


if __name__ == "__main__":
    unittest.main()
