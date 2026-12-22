"""SD and MM mock reads stay linked to the existing ES10 FI/CO demo story."""

import os
import shutil
import ssl
import tempfile
import unittest
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]


class SdMmSampleShape(unittest.TestCase):
    def test_catalog_exposes_requested_sd_mm_entities(self):
        from mock_sap_odata.catalog import build_catalog
        from shared.odata import V2_SERVICES

        catalog = build_catalog()
        self.assertEqual(V2_SERVICES["outbound_delivery"][0], "API_OUTBOUND_DELIVERY_SRV;v=0002")
        self.assertIn("A_SalesOrderHeaderPartner", V2_SERVICES["sales_order"])
        self.assertIn("A_PurOrdAccountAssignment", V2_SERVICES["purchase_order"])
        self.assertIn("A_MaterialStock", V2_SERVICES["stock"])
        self.assertEqual(
            catalog["API_OUTBOUND_DELIVERY_SRV;v=0002"]["entities"],
            {"A_OutbDeliveryHeader", "A_OutbDeliveryDocFlow", "A_OutbDeliveryItem", "A_OutbDeliveryPartner"},
        )
        self.assertTrue({"A_PurchaseOrder", "A_PurchaseOrderItem", "A_PurOrdAccountAssignment"}
                        <= catalog["API_PURCHASEORDER_PROCESS_SRV"]["entities"])
        self.assertTrue({"A_MaterialStock", "A_MatlStkInAcctMod"}
                        <= catalog["API_MATERIAL_STOCK_SRV"]["entities"])

    def test_existing_fico_figures_are_unchanged(self):
        from mock_sap_odata.sample_data import (
            EBRO_OPEN_AMOUNT,
            PAYABLES_ENDING,
            build_rows,
        )

        rows = build_rows()
        journal = rows[("API_OPLACCTGDOCITEMCUBE_SRV", "A_OperationalAcctgDocItemCube")]
        ebro = next(row for row in journal if row["AccountingDocument"] == "5100000002"
                    and row["AccountingDocumentItem"] == "001")
        self.assertEqual(ebro["AmountInTransactionCurrency"], f"-{EBRO_OPEN_AMOUNT}")
        self.assertEqual(ebro["PaymentBlockingReason"], "A")
        self.assertEqual(ebro["PurchasingDocument"], "4500002180")
        trial = rows[("C_TRIALBALANCE_CDS", "C_TRIALBALANCEResults")]
        payables = next(row for row in trial if row["GLAccount"] == "0040000000")
        self.assertEqual(payables["EndingBalanceAmtInCoCodeCrcy"], PAYABLES_ENDING)
        self.assertEqual(rows[("API_BUSINESS_PARTNER", "A_BusinessPartnerBank")], [])


class SdMmMockEndToEnd(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls._saved_env = {key: os.environ.pop(key) for key in list(os.environ) if key.startswith("SAP_API_")}
        from mock_sap_odata.server import start_server
        from mock_sap_odata import MOCK_CLIENT, MOCK_LANGUAGE, MOCK_PASSWORD, MOCK_USERNAME

        cls.temp = Path(tempfile.mkdtemp(prefix="mock-sap-sdmm-"))
        cls.running = start_server(port=0, certificate_dir=cls.temp / "certs")
        server_dir = cls.temp / "odata"
        target = server_dir / "config" / "certs" / "mock-sap-ca.pem"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cls.running.ca_pem, target)
        (server_dir / ".env").write_text(
            f"SAP_API_BASE_URL={cls.running.base_url}\n"
            "SAP_API_AUTH=basic\n"
            f"SAP_API_USERNAME={MOCK_USERNAME}\n"
            f"SAP_API_PASSWORD={MOCK_PASSWORD}\n"
            f"SAP_API_CLIENT={MOCK_CLIENT}\n"
            f"SAP_API_LANGUAGE={MOCK_LANGUAGE}\n"
            "SAP_API_CA_BUNDLE=config/certs/mock-sap-ca.pem\n",
            encoding="utf-8",
        )
        from shared.mm_api import create_server
        cls.mcp = create_server(server_dir, public=False)

    @classmethod
    def tearDownClass(cls):
        cls.running.stop()
        shutil.rmtree(cls.temp, ignore_errors=True)
        os.environ.update(cls._saved_env)

    async def call(self, name: str, **arguments):
        tool = self.mcp._tool_manager.get_tool(name)
        self.assertIsNotNone(tool, name)
        return await tool.fn(**arguments)

    async def test_metadata_for_sd_mm_and_product_services(self):
        for service in ("material", "sales_order", "outbound_delivery", "billing_document",
                        "purchase_order", "material_document", "supplier_invoice", "stock"):
            metadata = await self.call("test_sap_api_connection", service=service)
            self.assertEqual(metadata["status"], "ok", metadata)
            self.assertEqual(metadata["missing_entities"], [])

    async def test_order_to_cash_links_to_customer_open_items(self):
        from mock_sap_odata.sd_mm_data import (
            BILL_DUERO,
            BILL_NORDIC,
            CUSTOMER_DUERO,
            CUSTOMER_NORDIC,
            DLV_DUERO,
            DLV_DUERO_PARTIAL,
            FI_AR_DUERO,
            FI_AR_NORDIC,
            MAT_CASE,
            MAT_WINE,
            SO_DUERO,
            SO_DUERO_OPEN,
            SO_NORDIC,
        )

        material = await self.call("search_materials", description="vino", language="ES")
        self.assertEqual(material["items"][0]["Product"], MAT_WINE)
        english = await self.call("get_material", material=MAT_CASE, plant="ES12")
        self.assertEqual(english["items"][0]["BaseUnit"], "PC")
        self.assertEqual(english["plant_data"]["items"][0]["Plant"], "ES12")

        orders = await self.call("search_sales_orders", sales_org="ES10", sold_to_party=CUSTOMER_DUERO)
        self.assertEqual({row["SalesOrder"] for row in orders["items"]}, {SO_DUERO, SO_DUERO_OPEN})
        duero = await self.call("get_sales_order", sales_order=SO_DUERO)
        self.assertEqual(duero["header"]["SoldToParty"], CUSTOMER_DUERO)
        self.assertEqual(duero["header"]["PurchaseOrderByCustomer"], "DUERO-2026-091")
        self.assertEqual(duero["header"]["TotalNetAmount"], "15000.00")
        self.assertEqual(duero["items"][0]["Material"], MAT_WINE)
        self.assertEqual({row["PartnerFunction"] for row in duero["partners"]["items"]}, {"AG", "WE", "RE", "RG"})
        self.assertIn(DLV_DUERO, [row["SubsequentDocument"] for row in duero["subsequent_documents"]["items"]])

        open_order = await self.call("get_sales_order", sales_order=SO_DUERO_OPEN)
        self.assertEqual(open_order["header"]["OverallDeliveryStatus"], "B")
        self.assertEqual(open_order["header"]["OverallOrdReltdBillgStatus"], "A")
        self.assertEqual(open_order["items"][0]["RequestedQuantity"], "200.000")

        delivery = await self.call("get_outbound_delivery", outbound_delivery=DLV_DUERO)
        self.assertEqual(delivery["header"]["OverallGoodsMovementStatus"], "C")
        self.assertEqual(delivery["items"][0]["ActualDeliveryQuantity"], "1000.000")
        self.assertEqual(delivery["items"][0]["ReferenceSDDocument"], SO_DUERO)
        partial = await self.call("get_outbound_delivery", outbound_delivery=DLV_DUERO_PARTIAL)
        self.assertEqual(partial["items"][0]["ActualDeliveryQuantity"], "80.000")
        self.assertEqual(partial["header"]["SoldToParty"], CUSTOMER_DUERO)

        billing = await self.call("get_billing_document", billing_document=BILL_DUERO)
        self.assertEqual(billing["header"]["AccountingDocument"], FI_AR_DUERO)
        self.assertEqual(billing["header"]["AccountingPostingStatus"], "C")
        self.assertEqual(billing["header"]["TotalGrossAmount"], "18150.00")
        self.assertEqual(billing["items"][0]["SalesDocument"], SO_DUERO)
        nordic_bill = await self.call("search_billing_documents", sales_org="ES10", sold_to_party=CUSTOMER_NORDIC)
        self.assertEqual(nordic_bill["items"][0]["BillingDocument"], BILL_NORDIC)
        self.assertEqual(nordic_bill["items"][0]["AccountingDocument"], FI_AR_NORDIC)

        overdue = await self.call(
            "search_customer_account_items",
            company_code="ES10", customer=CUSTOMER_DUERO, fiscal_year="2026", clearing_status="open",
        )
        self.assertEqual(overdue["items"][0]["AccountingDocument"], FI_AR_DUERO)
        self.assertEqual(overdue["items"][0]["AmountInTransactionCurrency"], "18150.00")

        nordic_order = await self.call("get_sales_order", sales_order=SO_NORDIC)
        self.assertEqual(nordic_order["header"]["SoldToParty"], CUSTOMER_NORDIC)

    async def test_procure_to_pay_matches_blocked_supplier_items(self):
        from mock_sap_odata.sd_mm_data import (
            FI_AP_ACEROS,
            FI_AP_ATLANTICO,
            FI_AP_EBRO,
            GR_ACEROS,
            PO_ACEROS,
            PO_ATLANTICO,
            PO_EBRO,
            SUPPLIER_ACEROS,
            SUPPLIER_ATLANTICO,
            SUPPLIER_EBRO,
        )

        orders = await self.call("search_purchase_orders", company_code="ES10", supplier=SUPPLIER_EBRO)
        self.assertEqual(orders["items"][0]["PurchaseOrder"], PO_EBRO)
        ebro = await self.call("get_purchase_order", purchase_order=PO_EBRO)
        self.assertEqual(ebro["header"]["Supplier"], SUPPLIER_EBRO)
        self.assertIs(ebro["items"][0]["IsCompletelyDelivered"], False)
        self.assertEqual(ebro["account_assignments"]["items"][0]["CostCenter"], "ES10-4000")

        history_ebro = await self.call("get_purchase_order_history", purchase_order=PO_EBRO)
        self.assertEqual(history_ebro["goods_movements"]["status"], "not_found")
        self.assertEqual(history_ebro["invoice_items"]["items"][0]["SupplierInvoice"], FI_AP_EBRO)

        history_aceros = await self.call("get_purchase_order_history", purchase_order=PO_ACEROS)
        self.assertEqual(history_aceros["goods_movements"]["items"][0]["GoodsMovementType"], "101")
        self.assertEqual(history_aceros["goods_movements"]["items"][0]["MaterialDocument"], GR_ACEROS)

        receipts = await self.call(
            "search_material_documents",
            purchase_order=PO_ACEROS, movement_type="101",
            posting_date_from="2026-01-01", posting_date_to="2026-12-31",
        )
        self.assertEqual(receipts["returned"], 1)
        missing = await self.call(
            "search_material_documents",
            purchase_order=PO_EBRO, movement_type="101",
            posting_date_from="2026-01-01", posting_date_to="2026-12-31",
        )
        self.assertEqual(missing["status"], "not_found")

        invoices = await self.call(
            "search_supplier_invoices",
            supplier=SUPPLIER_EBRO, document_date_from="2026-01-01", document_date_to="2026-12-31",
        )
        self.assertEqual(invoices["items"][0]["PaymentBlockingReason"], "A")
        ebro_invoice = await self.call("get_supplier_invoice", supplier_invoice=FI_AP_EBRO, fiscal_year="2026")
        self.assertEqual(ebro_invoice["header"]["InvoiceGrossAmount"], "4800.00")
        self.assertEqual(ebro_invoice["items"][0]["PurchaseOrder"], PO_EBRO)

        atlantico = await self.call(
            "get_supplier_invoice", supplier_invoice=FI_AP_ATLANTICO, fiscal_year="2026",
        )
        self.assertEqual(atlantico["header"]["PaymentBlockingReason"], "P")
        self.assertEqual(atlantico["items"][0]["PurchaseOrder"], PO_ATLANTICO)
        self.assertEqual(atlantico["items"][0]["SupplierInvoiceItemAmount"], "7107.44")
        self.assertIn("500.00", [row["SupplierInvoiceItemAmount"] for row in atlantico["gl_account_items"]["items"]])

        aceros = await self.call("get_supplier_invoice", supplier_invoice=FI_AP_ACEROS, fiscal_year="2026")
        self.assertFalse(aceros["header"].get("PaymentBlockingReason"))
        self.assertEqual(aceros["header"]["InvoicingParty"], SUPPLIER_ACEROS)

        blocked = await self.call(
            "search_supplier_account_items",
            company_code="ES10", supplier=SUPPLIER_EBRO, fiscal_year="2026", clearing_status="open",
        )
        self.assertEqual(blocked["items"][0]["PaymentBlockingReason"], "A")
        price = await self.call(
            "search_supplier_account_items",
            company_code="ES10", supplier=SUPPLIER_ATLANTICO, fiscal_year="2026", clearing_status="open",
        )
        self.assertEqual(price["items"][0]["PaymentBlockingReason"], "P")

    async def test_stock_types_and_low_blocked_item(self):
        from mock_sap_odata.sd_mm_data import (
            BLOCKED_STOCK_QTY,
            LOW_STOCK_QTY,
            MAT_GASKET,
            MAT_VALVE,
            QI_STOCK_QTY,
        )

        valve = await self.call("get_material_stock", plant="ES12", material=MAT_VALVE)
        quantities = {row["InventoryStockType"]: row["MatlWrhsStkQtyInMatlBaseUnit"] for row in valve["items"]}
        self.assertEqual(quantities["01"], LOW_STOCK_QTY)
        self.assertEqual(quantities["07"], BLOCKED_STOCK_QTY)
        self.assertEqual(valve["material"]["MaterialBaseUnit"], "PC")

        blocked = await self.call(
            "get_material_stock", plant="ES12", material=MAT_VALVE, inventory_stock_type="07",
        )
        self.assertEqual(blocked["returned"], 1)
        self.assertEqual(blocked["items"][0]["MatlWrhsStkQtyInMatlBaseUnit"], BLOCKED_STOCK_QTY)

        gasket = await self.call(
            "get_material_stock", plant="ES11", material=MAT_GASKET, inventory_stock_type="02",
        )
        self.assertEqual(gasket["items"][0]["MatlWrhsStkQtyInMatlBaseUnit"], QI_STOCK_QTY)

        valencia = await self.call("get_material_stock", plant="ES11")
        self.assertGreaterEqual(valencia["returned"], 4)
        self.assertTrue(all(row["Plant"] == "ES11" for row in valencia["items"]))

    async def test_versioned_delivery_path_and_read_only_methods(self):
        context = ssl.create_default_context(cafile=str(self.running.ca_pem))
        response = httpx.get(
            f"{self.running.base_url}/sap/opu/odata/sap/API_OUTBOUND_DELIVERY_SRV;v=0002/A_OutbDeliveryHeader",
            params={"$filter": "SoldToParty eq '200001'", "$format": "json"},
            auth=("DEMO", "iberia-demo"), verify=context, timeout=10,
        )
        self.assertEqual(response.status_code, 200, response.text)
        deliveries = {row["DeliveryDocument"] for row in response.json()["d"]["results"]}
        self.assertEqual(deliveries, {"0080001001", "0080001003"})

        refused = httpx.post(
            f"{self.running.base_url}/sap/opu/odata/sap/API_SALES_ORDER_SRV/A_SalesOrder",
            auth=("DEMO", "iberia-demo"), verify=context, timeout=10,
        )
        self.assertEqual(refused.status_code, 501)

        partner = await self.call("get_business_partner", business_partner="200001")
        self.assertEqual(partner["banks"]["items"], [])
        self.assertNotIn("IBAN", str(partner))


if __name__ == "__main__":
    unittest.main()
