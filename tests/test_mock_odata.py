"""The local FI/CO mock speaks the same OData the private-cloud tools already call."""

import os
import shutil
import ssl
import tempfile
import unittest
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]


class QueryOptions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from mock_sap_odata.query import apply_query
        from mock_sap_odata.sample_data import build_rows
        cls.apply = staticmethod(apply_query)
        cls.accounts = build_rows()[("API_GLACCOUNTINCHARTOFACCOUNTS_SRV", "A_GLAccountInChartOfAccounts")]
        cls.partners = build_rows()[("API_BUSINESS_PARTNER", "A_BusinessPartner")]

    def test_filter_order_page_and_select(self):
        page, total = self.apply(self.accounts, {
            "$filter": "ChartOfAccounts eq 'CAES' and GLAccount ge '0040000000'",
            "$orderby": "GLAccount asc",
            "$skip": "1",
            "$top": "1",
            "$select": "GLAccount,GLAccountName",
        })
        self.assertGreater(total, 2)
        self.assertEqual(page, [{"GLAccount": "0041000000", "GLAccountName": "Acreedores por prestaciones de servicios"}])
        prefixed, _count = self.apply(self.partners, {"$filter": "startswith(BusinessPartnerFullName,'Aceros')"})
        self.assertEqual([row["BusinessPartner"] for row in prefixed], ["100001"])
        named, _count = self.apply(
            [{"SupplierName": "Logística Ebro Demo S.A."}],
            {"$filter": "substringof('ebro',tolower(SupplierName))"},
        )
        self.assertEqual(len(named), 1)


class MockODataEndToEnd(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls._saved_env = {key: os.environ.pop(key) for key in list(os.environ) if key.startswith("SAP_API_")}
        from mock_sap_odata.certs import ensure_local_ca
        from mock_sap_odata.server import start_server
        cls.temp = Path(tempfile.mkdtemp(prefix="mock-sap-odata-"))
        cls.running = start_server(port=0, certificate_dir=cls.temp / "certs-a")
        wrong_ca, _cert, _key = ensure_local_ca(cls.temp / "certs-b")
        cls.wrong_ca = wrong_ca
        cls.server_dir = cls.temp / "odata"
        cls._write_env(cls.server_dir, cls.running.ca_pem)
        from shared.mm_api import create_server
        cls.mcp = create_server(cls.server_dir, public=False)

    @classmethod
    def tearDownClass(cls):
        cls.running.stop()
        shutil.rmtree(cls.temp, ignore_errors=True)
        os.environ.update(cls._saved_env)

    @classmethod
    def _write_env(cls, directory: Path, ca_pem: Path, password: str | None = None):
        from mock_sap_odata import MOCK_CLIENT, MOCK_LANGUAGE, MOCK_PASSWORD, MOCK_USERNAME
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / "config" / "certs" / "mock-sap-ca.pem"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ca_pem, target)
        (directory / ".env").write_text(
            f"SAP_API_BASE_URL={cls.running.base_url}\n"
            "SAP_API_AUTH=basic\n"
            f"SAP_API_USERNAME={MOCK_USERNAME}\n"
            f"SAP_API_PASSWORD={password or MOCK_PASSWORD}\n"
            f"SAP_API_CLIENT={MOCK_CLIENT}\n"
            f"SAP_API_LANGUAGE={MOCK_LANGUAGE}\n"
            "SAP_API_CA_BUNDLE=config/certs/mock-sap-ca.pem\n",
            encoding="utf-8",
        )

    async def call(self, name: str, **arguments):
        tool = self.mcp._tool_manager.get_tool(name)
        self.assertIsNotNone(tool, name)
        return await tool.fn(**arguments)

    async def test_metadata_and_fico_story(self):
        from mock_sap_odata.sample_data import (
            EBRO_OPEN_AMOUNT,
            INTERNAL_ORDER,
            PAYABLES_ENDING,
            PAYABLES_GL,
            SUPPLIER_EBRO,
            VALENCIA_ASSET,
        )
        for service in ("company_code", "journal_entry", "trial_balance", "cost_center",
                        "bank", "fixed_asset_master", "business_partner", "gl_line_item"):
            metadata = await self.call("test_sap_api_connection", service=service)
            self.assertEqual(metadata["status"], "ok", metadata)
            self.assertEqual(metadata["missing_entities"], [])

        company = await self.call("get_company_code", company_code="ES10")
        self.assertEqual(company["header"]["CompanyCodeName"], "Iberia Demo Industrial S.L.")
        self.assertEqual(company["header"]["Currency"], "EUR")

        blocked = await self.call(
            "search_supplier_account_items",
            company_code="ES10", supplier=SUPPLIER_EBRO, fiscal_year="2026", clearing_status="open",
        )
        self.assertEqual(blocked["returned"], 1)
        item = blocked["items"][0]
        self.assertEqual(item["AmountInTransactionCurrency"], f"-{EBRO_OPEN_AMOUNT}")
        self.assertEqual(item["PaymentBlockingReason"], "A")
        self.assertIn("entrada de mercancías", item["DocumentItemText"])
        self.assertEqual(item["PurchasingDocument"], "4500002180")

        price = await self.call(
            "search_supplier_account_items",
            company_code="ES10", supplier="100003", fiscal_year="2026", clearing_status="open",
        )
        self.assertIn("500,00 EUR", price["items"][0]["DocumentItemText"])
        self.assertEqual(price["items"][0]["PaymentBlockingReason"], "P")

        open_aceros = await self.call(
            "search_supplier_account_items",
            company_code="ES10", supplier="100001", fiscal_year="2026", clearing_status="open",
        )
        cleared_aceros = await self.call(
            "search_supplier_account_items",
            company_code="ES10", supplier="100001", fiscal_year="2026", clearing_status="cleared",
        )
        self.assertEqual([row["AccountingDocument"] for row in open_aceros["items"]], ["5100000001"])
        self.assertIn("5100000099", [row["AccountingDocument"] for row in cleared_aceros["items"]])

        overdue = await self.call(
            "search_customer_account_items",
            company_code="ES10", customer="200001", fiscal_year="2026", clearing_status="open",
        )
        self.assertEqual(overdue["items"][0]["NetDueDate"], "2026-11-01T00:00:00")
        self.assertIn("Vencida", overdue["items"][0]["DocumentItemText"])

        balance = await self.call(
            "get_gl_account_balances",
            company_code="ES10", ledger="0L", gl_account=PAYABLES_GL,
            posting_date_from="2026-01-01", posting_date_to="2026-12-31",
        )
        self.assertEqual(balance["items"][0]["EndingBalanceAmtInCoCodeCrcy"], PAYABLES_ENDING)
        self.assertEqual(balance["items"][0]["CreditAmountInCoCodeCrcy"], "30900.00")
        empty = await self.call(
            "get_gl_account_balances",
            company_code="ES10", ledger="0L", gl_account=PAYABLES_GL,
            posting_date_from="2024-01-01", posting_date_to="2024-12-31",
        )
        self.assertEqual(empty["status"], "not_found")

        centers = await self.call("search_cost_centers", controlling_area="ES10")
        self.assertEqual(
            {row["CostCenter"] for row in centers["items"]},
            {"ES10-1000", "ES10-2000", "ES10-2100", "ES10-3000", "ES10-4000"},
        )
        plant = await self.call(
            "get_cost_center", controlling_area="ES10", cost_center="ES10-2000", validity_end_date="9999-12-31",
        )
        self.assertEqual(plant["header"]["CostCenterName"], "Planta Valencia")
        self.assertEqual(plant["texts"]["returned"], 2)

        asset = await self.call(
            "get_fixed_asset", company_code="ES10", master_fixed_asset=VALENCIA_ASSET, fixed_asset="0000",
        )
        self.assertEqual(asset["header"]["FixedAssetDescription"], "Línea de envasado Valencia")
        self.assertEqual(asset["header"]["InternalOrder"], INTERNAL_ORDER)
        self.assertEqual(asset["valuation_master_data"]["items"][0]["DepreciationKey"], "LINS")
        self.assertNotIn("BookValue", asset["header"])

        banks = await self.call("search_banks", bank_country="ES")
        self.assertEqual({row["BankName"] for row in banks["items"]}, {"Banco Demo Ibérico", "Caja Demo Mediterráneo"})
        partner = await self.call("get_business_partner", business_partner="100002")
        self.assertEqual(partner["header"]["BusinessPartnerFullName"], "Logística Ebro Demo S.A.")
        self.assertEqual(partner["banks"]["items"], [])
        self.assertNotIn("IBAN", str(partner))

        actuals = await self.call(
            "search_co_actual_balances",
            controlling_area="ES10", ledger="0L", fiscal_year="2026", cost_center="ES10-2000",
        )
        self.assertIn("500.00", [row["AmountInCompanyCodeCurrency"] for row in actuals["items"]])
        journal = await self.call(
            "get_journal_entry", company_code="ES10", fiscal_year="2026", accounting_document="0100000001",
        )
        self.assertEqual(journal["returned"], 2)
        self.assertTrue(any(row.get("OrderID") == INTERNAL_ORDER for row in journal["items"]))

    async def test_tls_stays_enforced_for_the_loopback_mock(self):
        source = (ROOT / "shared" / "odata.py").read_text(encoding="utf-8")
        self.assertIn("ssl.create_default_context()", source)
        self.assertNotIn("verify=False", source)
        guide = (ROOT / "docs" / "GUIA_PILOTO_FICO.md").read_text(encoding="utf-8")
        self.assertIn("SAP_API_BASE_URL=https://127.0.0.1:8443", guide)
        self.assertIn("SAP_API_USERNAME=DEMO", guide)
        self.assertIn("SAP_API_PASSWORD=iberia-demo", guide)
        self.assertIn("SAP_API_CA_BUNDLE=config/certs/mock-sap-ca.pem", guide)

        from shared.mm_api import create_server
        wrong_dir = self.temp / "odata-wrong-ca"
        self._write_env(wrong_dir, self.wrong_ca)
        wrong = create_server(wrong_dir, public=False)
        tool = wrong._tool_manager.get_tool("test_sap_api_connection")
        failed = await tool.fn(service="company_code")
        self.assertEqual(failed["status"], "error")
        self.assertTrue(
            any(token in failed["error_message"].lower() for token in ("certificate", "ssl", "tls")),
            failed,
        )

        bad_dir = self.temp / "odata-bad-password"
        self._write_env(bad_dir, self.running.ca_pem, password="not-the-demo")
        bad = create_server(bad_dir, public=False)
        rejected = await bad._tool_manager.get_tool("test_sap_api_connection").fn(service="company_code")
        self.assertEqual(rejected["http_status"], 401)

    async def test_direct_odata_count_and_order(self):
        response = httpx.get(
            f"{self.running.base_url}/sap/opu/odata/sap/API_GLACCOUNTINCHARTOFACCOUNTS_SRV/A_GLAccountInChartOfAccounts",
            params={"$orderby": "GLAccount asc", "$top": "1", "$count": "true", "$format": "json",
                    "sap-client": "100", "sap-language": "ES"},
            auth=("DEMO", "iberia-demo"),
            verify=ssl.create_default_context(cafile=str(self.running.ca_pem)),
            timeout=10,
        )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        from mock_sap_odata.sample_data import build_rows
        account_count = len(build_rows()[("API_GLACCOUNTINCHARTOFACCOUNTS_SRV", "A_GLAccountInChartOfAccounts")])
        self.assertEqual(body["d"]["results"][0]["GLAccount"], "0011300000")
        self.assertEqual(body["d"]["__count"], str(account_count))
        anonymous = httpx.get(
            f"{self.running.base_url}/sap/opu/odata/sap/API_COMPANYCODE_SRV/$metadata",
            verify=ssl.create_default_context(cafile=str(self.running.ca_pem)), timeout=10,
        )
        self.assertEqual(anonymous.status_code, 401)


if __name__ == "__main__":
    unittest.main()
