"""Fictitious Iberia Demo SD and MM data linked to the existing ES10 FI/CO story.

Company code ES10, currency EUR, fiscal year 2026. Customers 200001 / 200002 and
suppliers 100001 / 100002 / 100003 are the same business partners as the FI/CO
sample. Purchase-order, billing and accounting document numbers match the
existing journal items. Nothing here is a real company, material or bank account.
"""

from __future__ import annotations

COMPANY = "ES10"
SALES_ORG = "ES10"
PURCHASING_ORG = "ES10"
CURRENCY = "EUR"
YEAR = "2026"
PLANT_VALENCIA = "ES11"
PLANT_BARCELONA = "ES12"
SLOC = "0001"

SUPPLIER_ACEROS = "100001"
SUPPLIER_EBRO = "100002"
SUPPLIER_ATLANTICO = "100003"
CUSTOMER_DUERO = "200001"
CUSTOMER_NORDIC = "200002"

MAT_STEEL = "IB-ACERO12"
MAT_COMPONENT = "IB-COMPHID"
MAT_PALLET = "IB-PALLOG"
MAT_WINE = "IB-VINOGR"
MAT_CASE = "IB-CAJAEXP"
MAT_GASKET = "IB-JUNTAQI"
MAT_VALVE = "IB-VALVBLK"

PO_ACEROS = "4500002101"
PO_EBRO = "4500002180"
PO_ATLANTICO = "4500002214"
SO_DUERO = "0000001001"
SO_NORDIC = "0000001002"
SO_DUERO_OPEN = "0000001003"
DLV_DUERO = "0080001001"
DLV_NORDIC = "0080001002"
DLV_DUERO_PARTIAL = "0080001003"
BILL_DUERO = "0090001001"
BILL_NORDIC = "0090001002"
FI_AP_ACEROS = "5100000001"
FI_AP_EBRO = "5100000002"
FI_AP_ATLANTICO = "5100000003"
FI_AR_DUERO = "1400000001"
FI_AR_NORDIC = "1400000002"
GR_ACEROS = "5000002101"
GR_ATLANTICO = "5000002214"
GI_DUERO = "5000001001"
GI_NORDIC = "5000001002"
GI_DUERO_PARTIAL = "5000001003"

STEEL_NET = "10330.58"
EBRO_NET = "3966.94"
ATLANTICO_PO_NET = "6607.44"
ATLANTICO_INVOICE_NET = "7107.44"
DUERO_NET = "15000.00"
NORDIC_NET = "7500.00"
OPEN_SO_NET = "10000.00"
LOW_STOCK_QTY = "2.000"
BLOCKED_STOCK_QTY = "18.000"
QI_STOCK_QTY = "75.000"


def _dt(day: str) -> str:
    return f"{day}T00:00:00"


def build_sd_mm_rows() -> dict[tuple[str, str], list[dict]]:
    products = [
        (MAT_STEEL, "KG", "ROH", "Acero corrugado B500S 12 mm", "Corrugated steel B500S 12 mm"),
        (MAT_COMPONENT, "PC", "ROH", "Componente hidráulico de precisión", "Precision hydraulic component"),
        (MAT_PALLET, "PC", "HAWA", "Palet logístico reutilizable", "Reusable logistics pallet"),
        (MAT_WINE, "L", "FERT", "Vino a granel para proceso", "Bulk wine for processing"),
        (MAT_CASE, "PC", "HAWA", "Caja de exportación reforzada", "Reinforced export case"),
        (MAT_GASKET, "PC", "ROH", "Junta de estanqueidad en inspección", "Sealing gasket in quality inspection"),
        (MAT_VALVE, "PC", "HAWA", "Válvula de seguridad bloqueada", "Blocked safety valve"),
    ]
    product_rows = [{
        "Product": material,
        "ProductType": kind,
        "BaseUnit": unit,
        "IndustrySector": "M",
        "ProductGroup": "DEMO",
        "IsMarkedForDeletion": False,
        "CrossPlantStatus": "",
    } for material, unit, kind, _es, _en in products]
    descriptions = []
    plants = []
    for material, unit, _kind, spanish, english in products:
        descriptions.append({"Product": material, "Language": "ES", "ProductDescription": spanish})
        descriptions.append({"Product": material, "Language": "EN", "ProductDescription": english})
        for plant in (PLANT_VALENCIA, PLANT_BARCELONA):
            plants.append({
                "Product": material,
                "Plant": plant,
                "PurchasingGroup": "001",
                "ProfitCenter": "ES10-PC01" if plant == PLANT_VALENCIA else "ES10-PC02",
                "AvailabilityCheckType": "02",
            })

    customer_sales = [
        {"Customer": CUSTOMER_DUERO, "SalesOrganization": SALES_ORG, "DistributionChannel": "10",
         "Division": "00", "Currency": CURRENCY, "CustomerPaymentTerms": "0001"},
        {"Customer": CUSTOMER_NORDIC, "SalesOrganization": SALES_ORG, "DistributionChannel": "10",
         "Division": "00", "Currency": CURRENCY, "CustomerPaymentTerms": "0001"},
    ]

    sales_orders = [
        {"SalesOrder": SO_DUERO, "SalesOrderType": "OR", "SalesOrganization": SALES_ORG,
         "DistributionChannel": "10", "OrganizationDivision": "00", "SoldToParty": CUSTOMER_DUERO,
         "PurchaseOrderByCustomer": "DUERO-2026-091", "SalesOrderDate": _dt("2026-09-20"),
         "TotalNetAmount": DUERO_NET, "TransactionCurrency": CURRENCY,
         "OverallSDProcessStatus": "C", "OverallDeliveryStatus": "C", "OverallOrdReltdBillgStatus": "C",
         "OverallTotalDeliveryStatus": "C"},
        {"SalesOrder": SO_NORDIC, "SalesOrderType": "OR", "SalesOrganization": SALES_ORG,
         "DistributionChannel": "10", "OrganizationDivision": "00", "SoldToParty": CUSTOMER_NORDIC,
         "PurchaseOrderByCustomer": "NORDIC-EXP-441", "SalesOrderDate": _dt("2026-11-18"),
         "TotalNetAmount": NORDIC_NET, "TransactionCurrency": CURRENCY,
         "OverallSDProcessStatus": "C", "OverallDeliveryStatus": "C", "OverallOrdReltdBillgStatus": "C",
         "OverallTotalDeliveryStatus": "C"},
        {"SalesOrder": SO_DUERO_OPEN, "SalesOrderType": "OR", "SalesOrganization": SALES_ORG,
         "DistributionChannel": "10", "OrganizationDivision": "00", "SoldToParty": CUSTOMER_DUERO,
         "PurchaseOrderByCustomer": "DUERO-2026-118", "SalesOrderDate": _dt("2026-12-05"),
         "TotalNetAmount": OPEN_SO_NET, "TransactionCurrency": CURRENCY,
         "OverallSDProcessStatus": "B", "OverallDeliveryStatus": "B", "OverallOrdReltdBillgStatus": "A",
         "OverallTotalDeliveryStatus": "B"},
    ]
    sales_items = [
        {"SalesOrder": SO_DUERO, "SalesOrderItem": "000010", "Material": MAT_WINE,
         "SalesOrderItemText": "Vino a granel para proceso", "RequestedQuantity": "1000.000",
         "RequestedQuantityUnit": "L", "NetAmount": DUERO_NET, "TransactionCurrency": CURRENCY,
         "Plant": PLANT_VALENCIA, "StorageLocation": SLOC, "SDProcessStatus": "C",
         "DeliveryStatus": "C"},
        {"SalesOrder": SO_NORDIC, "SalesOrderItem": "000010", "Material": MAT_CASE,
         "SalesOrderItemText": "Caja de exportación reforzada", "RequestedQuantity": "150.000",
         "RequestedQuantityUnit": "PC", "NetAmount": NORDIC_NET, "TransactionCurrency": CURRENCY,
         "Plant": PLANT_BARCELONA, "StorageLocation": SLOC, "SDProcessStatus": "C",
         "DeliveryStatus": "C"},
        {"SalesOrder": SO_DUERO_OPEN, "SalesOrderItem": "000010", "Material": MAT_CASE,
         "SalesOrderItemText": "Caja de exportación, entrega parcial", "RequestedQuantity": "200.000",
         "RequestedQuantityUnit": "PC", "NetAmount": OPEN_SO_NET, "TransactionCurrency": CURRENCY,
         "Plant": PLANT_BARCELONA, "StorageLocation": SLOC, "SDProcessStatus": "B",
         "DeliveryStatus": "B"},
    ]
    sales_partners = []
    for order, customer in ((SO_DUERO, CUSTOMER_DUERO), (SO_NORDIC, CUSTOMER_NORDIC),
                            (SO_DUERO_OPEN, CUSTOMER_DUERO)):
        for function in ("AG", "WE", "RE", "RG"):
            sales_partners.append({
                "SalesOrder": order, "PartnerFunction": function, "Customer": customer,
            })
    sales_flow = [
        {"SalesOrder": SO_DUERO, "SubsequentDocument": DLV_DUERO, "SubsequentDocumentCategory": "J"},
        {"SalesOrder": SO_DUERO, "SubsequentDocument": BILL_DUERO, "SubsequentDocumentCategory": "M"},
        {"SalesOrder": SO_NORDIC, "SubsequentDocument": DLV_NORDIC, "SubsequentDocumentCategory": "J"},
        {"SalesOrder": SO_NORDIC, "SubsequentDocument": BILL_NORDIC, "SubsequentDocumentCategory": "M"},
        {"SalesOrder": SO_DUERO_OPEN, "SubsequentDocument": DLV_DUERO_PARTIAL, "SubsequentDocumentCategory": "J"},
    ]

    deliveries = [
        {"DeliveryDocument": DLV_DUERO, "DeliveryDocumentType": "LF", "SalesOrganization": SALES_ORG,
         "SoldToParty": CUSTOMER_DUERO, "ShipToParty": CUSTOMER_DUERO, "ShippingPoint": PLANT_VALENCIA,
         "DeliveryDate": _dt("2026-09-28"), "OverallGoodsMovementStatus": "C",
         "OverallPickingStatus": "C", "OverallSDProcessStatus": "C"},
        {"DeliveryDocument": DLV_NORDIC, "DeliveryDocumentType": "LF", "SalesOrganization": SALES_ORG,
         "SoldToParty": CUSTOMER_NORDIC, "ShipToParty": CUSTOMER_NORDIC, "ShippingPoint": PLANT_BARCELONA,
         "DeliveryDate": _dt("2026-11-26"), "OverallGoodsMovementStatus": "C",
         "OverallPickingStatus": "C", "OverallSDProcessStatus": "C"},
        {"DeliveryDocument": DLV_DUERO_PARTIAL, "DeliveryDocumentType": "LF", "SalesOrganization": SALES_ORG,
         "SoldToParty": CUSTOMER_DUERO, "ShipToParty": CUSTOMER_DUERO, "ShippingPoint": PLANT_BARCELONA,
         "DeliveryDate": _dt("2026-12-12"), "OverallGoodsMovementStatus": "C",
         "OverallPickingStatus": "C", "OverallSDProcessStatus": "B"},
    ]
    delivery_items = [
        {"DeliveryDocument": DLV_DUERO, "DeliveryDocumentItem": "000010", "Material": MAT_WINE,
         "ActualDeliveryQuantity": "1000.000", "DeliveryQuantityUnit": "L",
         "Plant": PLANT_VALENCIA, "StorageLocation": SLOC, "ReferenceSDDocument": SO_DUERO,
         "ReferenceSDDocumentItem": "000010", "GoodsMovementStatus": "C"},
        {"DeliveryDocument": DLV_NORDIC, "DeliveryDocumentItem": "000010", "Material": MAT_CASE,
         "ActualDeliveryQuantity": "150.000", "DeliveryQuantityUnit": "PC",
         "Plant": PLANT_BARCELONA, "StorageLocation": SLOC, "ReferenceSDDocument": SO_NORDIC,
         "ReferenceSDDocumentItem": "000010", "GoodsMovementStatus": "C"},
        {"DeliveryDocument": DLV_DUERO_PARTIAL, "DeliveryDocumentItem": "000010", "Material": MAT_CASE,
         "ActualDeliveryQuantity": "80.000", "DeliveryQuantityUnit": "PC",
         "Plant": PLANT_BARCELONA, "StorageLocation": SLOC, "ReferenceSDDocument": SO_DUERO_OPEN,
         "ReferenceSDDocumentItem": "000010", "GoodsMovementStatus": "C"},
    ]
    delivery_partners = []
    for delivery, customer in ((DLV_DUERO, CUSTOMER_DUERO), (DLV_NORDIC, CUSTOMER_NORDIC),
                               (DLV_DUERO_PARTIAL, CUSTOMER_DUERO)):
        delivery_partners.append({"SDDocument": delivery, "PartnerFunction": "AG", "Customer": customer})
        delivery_partners.append({"SDDocument": delivery, "PartnerFunction": "WE", "Customer": customer})
    delivery_flow = [
        {"PrecedingDocument": DLV_DUERO, "SubsequentDocument": BILL_DUERO, "SubsequentDocumentCategory": "M"},
        {"PrecedingDocument": DLV_NORDIC, "SubsequentDocument": BILL_NORDIC, "SubsequentDocumentCategory": "M"},
    ]

    billing = [
        {"BillingDocument": BILL_DUERO, "BillingDocumentType": "F2", "SalesOrganization": SALES_ORG,
         "SoldToParty": CUSTOMER_DUERO, "BillingDocumentDate": _dt("2026-10-01"),
         "TotalNetAmount": DUERO_NET, "TaxAmount": "3150.00", "TotalGrossAmount": "18150.00",
         "TransactionCurrency": CURRENCY, "AccountingDocument": FI_AR_DUERO,
         "CompanyCode": COMPANY, "FiscalYear": YEAR, "AccountingPostingStatus": "C",
         "BillingDocumentIsCancelled": False},
        {"BillingDocument": BILL_NORDIC, "BillingDocumentType": "F2", "SalesOrganization": SALES_ORG,
         "SoldToParty": CUSTOMER_NORDIC, "BillingDocumentDate": _dt("2026-12-01"),
         "TotalNetAmount": NORDIC_NET, "TaxAmount": "1575.00", "TotalGrossAmount": "9075.00",
         "TransactionCurrency": CURRENCY, "AccountingDocument": FI_AR_NORDIC,
         "CompanyCode": COMPANY, "FiscalYear": YEAR, "AccountingPostingStatus": "C",
         "BillingDocumentIsCancelled": False},
    ]
    billing_items = [
        {"BillingDocument": BILL_DUERO, "BillingDocumentItem": "000010", "Material": MAT_WINE,
         "BillingQuantity": "1000.000", "BillingQuantityUnit": "L", "NetAmount": DUERO_NET,
         "TransactionCurrency": CURRENCY, "ReferenceSDDocument": DLV_DUERO,
         "SalesDocument": SO_DUERO, "SalesDocumentItem": "000010"},
        {"BillingDocument": BILL_NORDIC, "BillingDocumentItem": "000010", "Material": MAT_CASE,
         "BillingQuantity": "150.000", "BillingQuantityUnit": "PC", "NetAmount": NORDIC_NET,
         "TransactionCurrency": CURRENCY, "ReferenceSDDocument": DLV_NORDIC,
         "SalesDocument": SO_NORDIC, "SalesDocumentItem": "000010"},
    ]
    billing_partners = [
        {"BillingDocument": BILL_DUERO, "PartnerFunction": "AG", "Customer": CUSTOMER_DUERO},
        {"BillingDocument": BILL_DUERO, "PartnerFunction": "RG", "Customer": CUSTOMER_DUERO},
        {"BillingDocument": BILL_NORDIC, "PartnerFunction": "AG", "Customer": CUSTOMER_NORDIC},
        {"BillingDocument": BILL_NORDIC, "PartnerFunction": "RG", "Customer": CUSTOMER_NORDIC},
    ]

    purchase_orders = [
        {"PurchaseOrder": PO_ACEROS, "PurchaseOrderType": "NB", "CompanyCode": COMPANY,
         "Supplier": SUPPLIER_ACEROS, "PurchasingOrganization": PURCHASING_ORG, "PurchasingGroup": "001",
         "DocumentCurrency": CURRENCY, "PurchaseOrderDate": _dt("2026-01-08"),
         "PurchasingCompletenessStatus": True, "PurchasingProcessingStatus": "05",
         "PurchaseOrderNetAmount": STEEL_NET, "ReleaseIsNotCompleted": False},
        {"PurchaseOrder": PO_EBRO, "PurchaseOrderType": "NB", "CompanyCode": COMPANY,
         "Supplier": SUPPLIER_EBRO, "PurchasingOrganization": PURCHASING_ORG, "PurchasingGroup": "001",
         "DocumentCurrency": CURRENCY, "PurchaseOrderDate": _dt("2026-02-02"),
         "PurchasingCompletenessStatus": False, "PurchasingProcessingStatus": "02",
         "PurchaseOrderNetAmount": EBRO_NET, "ReleaseIsNotCompleted": False},
        {"PurchaseOrder": PO_ATLANTICO, "PurchaseOrderType": "NB", "CompanyCode": COMPANY,
         "Supplier": SUPPLIER_ATLANTICO, "PurchasingOrganization": PURCHASING_ORG, "PurchasingGroup": "001",
         "DocumentCurrency": CURRENCY, "PurchaseOrderDate": _dt("2026-03-03"),
         "PurchasingCompletenessStatus": True, "PurchasingProcessingStatus": "05",
         "PurchaseOrderNetAmount": ATLANTICO_PO_NET, "ReleaseIsNotCompleted": False},
    ]
    purchase_items = [
        {"PurchaseOrder": PO_ACEROS, "PurchaseOrderItem": "00010", "Material": MAT_STEEL,
         "PurchaseOrderItemText": "Acero corrugado B500S 12 mm", "Plant": PLANT_VALENCIA,
         "StorageLocation": SLOC, "OrderQuantity": "2000.000", "PurchaseOrderQuantityUnit": "KG",
         "NetPriceAmount": STEEL_NET, "NetPriceQuantity": "2000", "DocumentCurrency": CURRENCY,
         "PurchaseOrderItemNetAmount": STEEL_NET, "IsCompletelyDelivered": True,
         "IsFinallyInvoiced": True, "AccountAssignmentCategory": "K",
         "GoodsReceiptIsExpected": True, "InvoiceIsExpected": True},
        {"PurchaseOrder": PO_EBRO, "PurchaseOrderItem": "00010", "Material": MAT_PALLET,
         "PurchaseOrderItemText": "Palet logístico reutilizable", "Plant": PLANT_BARCELONA,
         "StorageLocation": SLOC, "OrderQuantity": "80.000", "PurchaseOrderQuantityUnit": "PC",
         "NetPriceAmount": EBRO_NET, "NetPriceQuantity": "80", "DocumentCurrency": CURRENCY,
         "PurchaseOrderItemNetAmount": EBRO_NET, "IsCompletelyDelivered": False,
         "IsFinallyInvoiced": True, "AccountAssignmentCategory": "K",
         "GoodsReceiptIsExpected": True, "InvoiceIsExpected": True},
        {"PurchaseOrder": PO_ATLANTICO, "PurchaseOrderItem": "00010", "Material": MAT_COMPONENT,
         "PurchaseOrderItemText": "Componente hidráulico de precisión", "Plant": PLANT_VALENCIA,
         "StorageLocation": SLOC, "OrderQuantity": "40.000", "PurchaseOrderQuantityUnit": "PC",
         "NetPriceAmount": ATLANTICO_PO_NET, "NetPriceQuantity": "40", "DocumentCurrency": CURRENCY,
         "PurchaseOrderItemNetAmount": ATLANTICO_PO_NET, "IsCompletelyDelivered": True,
         "IsFinallyInvoiced": True, "AccountAssignmentCategory": "K",
         "GoodsReceiptIsExpected": True, "InvoiceIsExpected": True},
    ]
    account_assignments = [
        {"PurchaseOrder": PO_ACEROS, "PurchaseOrderItem": "00010", "AccountAssignmentNumber": "01",
         "GLAccount": "0060000000", "CostCenter": "ES10-2000", "Quantity": "2000.000",
         "DocumentCurrency": CURRENCY, "PurgDocNetAmount": STEEL_NET, "IsDeleted": False},
        {"PurchaseOrder": PO_EBRO, "PurchaseOrderItem": "00010", "AccountAssignmentNumber": "01",
         "GLAccount": "0060000000", "CostCenter": "ES10-4000", "Quantity": "80.000",
         "DocumentCurrency": CURRENCY, "PurgDocNetAmount": EBRO_NET, "IsDeleted": False},
        {"PurchaseOrder": PO_ATLANTICO, "PurchaseOrderItem": "00010", "AccountAssignmentNumber": "01",
         "GLAccount": "0060000000", "CostCenter": "ES10-2000", "Quantity": "40.000",
         "DocumentCurrency": CURRENCY, "PurgDocNetAmount": ATLANTICO_PO_NET, "IsDeleted": False},
    ]

    material_headers = [
        {"MaterialDocument": GR_ACEROS, "MaterialDocumentYear": YEAR, "PostingDate": _dt("2026-01-12"),
         "DocumentDate": _dt("2026-01-12"), "GoodsMovementCode": "01",
         "ReferenceDocument": PO_ACEROS, "MaterialDocumentHeaderText": "Entrada de acero Valencia"},
        {"MaterialDocument": GR_ATLANTICO, "MaterialDocumentYear": YEAR, "PostingDate": _dt("2026-03-08"),
         "DocumentDate": _dt("2026-03-08"), "GoodsMovementCode": "01",
         "ReferenceDocument": PO_ATLANTICO, "MaterialDocumentHeaderText": "Entrada de componentes Valencia"},
        {"MaterialDocument": GI_DUERO, "MaterialDocumentYear": YEAR, "PostingDate": _dt("2026-09-28"),
         "DocumentDate": _dt("2026-09-28"), "GoodsMovementCode": "03",
         "ReferenceDocument": DLV_DUERO, "MaterialDocumentHeaderText": "Salida de vino a granel Duero"},
        {"MaterialDocument": GI_NORDIC, "MaterialDocumentYear": YEAR, "PostingDate": _dt("2026-11-26"),
         "DocumentDate": _dt("2026-11-26"), "GoodsMovementCode": "03",
         "ReferenceDocument": DLV_NORDIC, "MaterialDocumentHeaderText": "Salida de cajas Nordic"},
        {"MaterialDocument": GI_DUERO_PARTIAL, "MaterialDocumentYear": YEAR, "PostingDate": _dt("2026-12-12"),
         "DocumentDate": _dt("2026-12-12"), "GoodsMovementCode": "03",
         "ReferenceDocument": DLV_DUERO_PARTIAL, "MaterialDocumentHeaderText": "Salida parcial cajas Duero"},
    ]
    material_items = [
        {"MaterialDocument": GR_ACEROS, "MaterialDocumentYear": YEAR, "MaterialDocumentItem": "0001",
         "Material": MAT_STEEL, "Plant": PLANT_VALENCIA, "StorageLocation": SLOC,
         "GoodsMovementType": "101", "QuantityInEntryUnit": "2000.000", "EntryUnit": "KG",
         "QuantityInBaseUnit": "2000.000", "MaterialBaseUnit": "KG", "PurchaseOrder": PO_ACEROS,
         "PurchaseOrderItem": "00010", "PostingDate": _dt("2026-01-12"), "CompanyCode": COMPANY},
        {"MaterialDocument": GR_ATLANTICO, "MaterialDocumentYear": YEAR, "MaterialDocumentItem": "0001",
         "Material": MAT_COMPONENT, "Plant": PLANT_VALENCIA, "StorageLocation": SLOC,
         "GoodsMovementType": "101", "QuantityInEntryUnit": "40.000", "EntryUnit": "PC",
         "QuantityInBaseUnit": "40.000", "MaterialBaseUnit": "PC", "PurchaseOrder": PO_ATLANTICO,
         "PurchaseOrderItem": "00010", "PostingDate": _dt("2026-03-08"), "CompanyCode": COMPANY},
        {"MaterialDocument": GI_DUERO, "MaterialDocumentYear": YEAR, "MaterialDocumentItem": "0001",
         "Material": MAT_WINE, "Plant": PLANT_VALENCIA, "StorageLocation": SLOC,
         "GoodsMovementType": "601", "QuantityInEntryUnit": "1000.000", "EntryUnit": "L",
         "QuantityInBaseUnit": "1000.000", "MaterialBaseUnit": "L", "DeliveryDocument": DLV_DUERO,
         "DeliveryDocumentItem": "000010", "PostingDate": _dt("2026-09-28"), "CompanyCode": COMPANY},
        {"MaterialDocument": GI_NORDIC, "MaterialDocumentYear": YEAR, "MaterialDocumentItem": "0001",
         "Material": MAT_CASE, "Plant": PLANT_BARCELONA, "StorageLocation": SLOC,
         "GoodsMovementType": "601", "QuantityInEntryUnit": "150.000", "EntryUnit": "PC",
         "QuantityInBaseUnit": "150.000", "MaterialBaseUnit": "PC", "DeliveryDocument": DLV_NORDIC,
         "DeliveryDocumentItem": "000010", "PostingDate": _dt("2026-11-26"), "CompanyCode": COMPANY},
        {"MaterialDocument": GI_DUERO_PARTIAL, "MaterialDocumentYear": YEAR, "MaterialDocumentItem": "0001",
         "Material": MAT_CASE, "Plant": PLANT_BARCELONA, "StorageLocation": SLOC,
         "GoodsMovementType": "601", "QuantityInEntryUnit": "80.000", "EntryUnit": "PC",
         "QuantityInBaseUnit": "80.000", "MaterialBaseUnit": "PC", "DeliveryDocument": DLV_DUERO_PARTIAL,
         "DeliveryDocumentItem": "000010", "PostingDate": _dt("2026-12-12"), "CompanyCode": COMPANY},
    ]

    invoices = [
        {"SupplierInvoice": FI_AP_ACEROS, "FiscalYear": YEAR, "CompanyCode": COMPANY,
         "InvoicingParty": SUPPLIER_ACEROS, "DocumentDate": _dt("2026-01-15"),
         "PostingDate": _dt("2026-01-16"), "SupplierInvoiceIDByInvcgParty": "FT-2026/014",
         "InvoiceGrossAmount": "12500.00", "DocumentCurrency": CURRENCY,
         "SupplierInvoiceStatus": "5", "PaymentBlockingReason": "",
         "AccountingDocument": FI_AP_ACEROS, "DueCalculationBaseDate": _dt("2026-01-16")},
        {"SupplierInvoice": FI_AP_EBRO, "FiscalYear": YEAR, "CompanyCode": COMPANY,
         "InvoicingParty": SUPPLIER_EBRO, "DocumentDate": _dt("2026-02-09"),
         "PostingDate": _dt("2026-02-10"), "SupplierInvoiceIDByInvcgParty": "FT-2026/088",
         "InvoiceGrossAmount": "4800.00", "DocumentCurrency": CURRENCY,
         "SupplierInvoiceStatus": "A", "PaymentBlockingReason": "A",
         "AccountingDocument": FI_AP_EBRO, "DueCalculationBaseDate": _dt("2026-02-10")},
        {"SupplierInvoice": FI_AP_ATLANTICO, "FiscalYear": YEAR, "CompanyCode": COMPANY,
         "InvoicingParty": SUPPLIER_ATLANTICO, "DocumentDate": _dt("2026-03-11"),
         "PostingDate": _dt("2026-03-12"), "SupplierInvoiceIDByInvcgParty": "FT-2026/141",
         "InvoiceGrossAmount": "8600.00", "DocumentCurrency": CURRENCY,
         "SupplierInvoiceStatus": "A", "PaymentBlockingReason": "P",
         "AccountingDocument": FI_AP_ATLANTICO, "DueCalculationBaseDate": _dt("2026-03-12")},
    ]
    invoice_po_items = [
        {"SupplierInvoice": FI_AP_ACEROS, "FiscalYear": YEAR, "SupplierInvoiceItem": "1",
         "PurchaseOrder": PO_ACEROS, "PurchaseOrderItem": "00010", "Plant": PLANT_VALENCIA,
         "SupplierInvoiceItemAmount": STEEL_NET, "DocumentCurrency": CURRENCY,
         "QuantityInPurchaseOrderUnit": "2000.000", "PurchaseOrderQuantityUnit": "KG"},
        {"SupplierInvoice": FI_AP_EBRO, "FiscalYear": YEAR, "SupplierInvoiceItem": "1",
         "PurchaseOrder": PO_EBRO, "PurchaseOrderItem": "00010", "Plant": PLANT_BARCELONA,
         "SupplierInvoiceItemAmount": EBRO_NET, "DocumentCurrency": CURRENCY,
         "QuantityInPurchaseOrderUnit": "80.000", "PurchaseOrderQuantityUnit": "PC"},
        {"SupplierInvoice": FI_AP_ATLANTICO, "FiscalYear": YEAR, "SupplierInvoiceItem": "1",
         "PurchaseOrder": PO_ATLANTICO, "PurchaseOrderItem": "00010", "Plant": PLANT_VALENCIA,
         "SupplierInvoiceItemAmount": ATLANTICO_INVOICE_NET, "DocumentCurrency": CURRENCY,
         "QuantityInPurchaseOrderUnit": "40.000", "PurchaseOrderQuantityUnit": "PC"},
    ]
    invoice_gl = [
        {"SupplierInvoice": FI_AP_ACEROS, "FiscalYear": YEAR, "SupplierInvoiceItem": "1",
         "GLAccount": "0060000000", "CostCenter": "ES10-2000",
         "SupplierInvoiceItemAmount": STEEL_NET, "DocumentCurrency": CURRENCY, "DebitCreditCode": "S"},
        {"SupplierInvoice": FI_AP_EBRO, "FiscalYear": YEAR, "SupplierInvoiceItem": "1",
         "GLAccount": "0060000000", "CostCenter": "ES10-4000",
         "SupplierInvoiceItemAmount": EBRO_NET, "DocumentCurrency": CURRENCY, "DebitCreditCode": "S"},
        {"SupplierInvoice": FI_AP_ATLANTICO, "FiscalYear": YEAR, "SupplierInvoiceItem": "1",
         "GLAccount": "0060000000", "CostCenter": "ES10-2000",
         "SupplierInvoiceItemAmount": ATLANTICO_PO_NET, "DocumentCurrency": CURRENCY, "DebitCreditCode": "S"},
        {"SupplierInvoice": FI_AP_ATLANTICO, "FiscalYear": YEAR, "SupplierInvoiceItem": "2",
         "GLAccount": "0060900000", "CostCenter": "ES10-2000",
         "SupplierInvoiceItemAmount": "500.00", "DocumentCurrency": CURRENCY, "DebitCreditCode": "S"},
    ]
    invoice_tax = [
        {"SupplierInvoice": FI_AP_ACEROS, "FiscalYear": YEAR, "TaxCode": "V1",
         "TaxAmount": "2169.42", "DocumentCurrency": CURRENCY},
        {"SupplierInvoice": FI_AP_EBRO, "FiscalYear": YEAR, "TaxCode": "V1",
         "TaxAmount": "833.06", "DocumentCurrency": CURRENCY},
        {"SupplierInvoice": FI_AP_ATLANTICO, "FiscalYear": YEAR, "TaxCode": "V1",
         "TaxAmount": "1492.56", "DocumentCurrency": CURRENCY},
    ]

    stock_headers = [{"Material": material, "MaterialBaseUnit": unit} for material, unit, *_rest in products]

    def stock(material: str, plant: str, stock_type: str, quantity: str, unit: str) -> dict:
        return {
            "Material": material, "Plant": plant, "StorageLocation": SLOC, "Batch": "",
            "Supplier": "", "Customer": "", "WBSElementInternalID": "00000000",
            "SDDocument": "", "SDDocumentItem": "000000", "InventorySpecialStockType": "",
            "InventoryStockType": stock_type, "MaterialBaseUnit": unit,
            "MatlWrhsStkQtyInMatlBaseUnit": quantity,
        }

    stock_rows = [
        stock(MAT_STEEL, PLANT_VALENCIA, "01", "850.000", "KG"),
        stock(MAT_COMPONENT, PLANT_VALENCIA, "01", "120.000", "PC"),
        stock(MAT_PALLET, PLANT_BARCELONA, "01", "40.000", "PC"),
        stock(MAT_WINE, PLANT_VALENCIA, "01", "4200.000", "L"),
        stock(MAT_CASE, PLANT_BARCELONA, "01", "310.000", "PC"),
        stock(MAT_GASKET, PLANT_VALENCIA, "01", "10.000", "PC"),
        stock(MAT_GASKET, PLANT_VALENCIA, "02", QI_STOCK_QTY, "PC"),
        stock(MAT_VALVE, PLANT_BARCELONA, "01", LOW_STOCK_QTY, "PC"),
        stock(MAT_VALVE, PLANT_BARCELONA, "07", BLOCKED_STOCK_QTY, "PC"),
    ]

    outbound = "API_OUTBOUND_DELIVERY_SRV;v=0002"
    return {
        ("API_PRODUCT_SRV", "A_Product"): product_rows,
        ("API_PRODUCT_SRV", "A_ProductDescription"): descriptions,
        ("API_PRODUCT_SRV", "A_ProductPlant"): plants,
        ("API_BUSINESS_PARTNER", "A_CustomerSalesArea"): customer_sales,
        ("API_SALES_ORDER_SRV", "A_SalesOrder"): sales_orders,
        ("API_SALES_ORDER_SRV", "A_SalesOrderItem"): sales_items,
        ("API_SALES_ORDER_SRV", "A_SalesOrderHeaderPartner"): sales_partners,
        ("API_SALES_ORDER_SRV", "A_SalesOrderSubsqntProcFlow"): sales_flow,
        (outbound, "A_OutbDeliveryHeader"): deliveries,
        (outbound, "A_OutbDeliveryItem"): delivery_items,
        (outbound, "A_OutbDeliveryPartner"): delivery_partners,
        (outbound, "A_OutbDeliveryDocFlow"): delivery_flow,
        ("API_BILLING_DOCUMENT_SRV", "A_BillingDocument"): billing,
        ("API_BILLING_DOCUMENT_SRV", "A_BillingDocumentItem"): billing_items,
        ("API_BILLING_DOCUMENT_SRV", "A_BillingDocumentPartner"): billing_partners,
        ("API_PURCHASEORDER_PROCESS_SRV", "A_PurchaseOrder"): purchase_orders,
        ("API_PURCHASEORDER_PROCESS_SRV", "A_PurchaseOrderItem"): purchase_items,
        ("API_PURCHASEORDER_PROCESS_SRV", "A_PurOrdAccountAssignment"): account_assignments,
        ("API_MATERIAL_DOCUMENT_SRV", "A_MaterialDocumentHeader"): material_headers,
        ("API_MATERIAL_DOCUMENT_SRV", "A_MaterialDocumentItem"): material_items,
        ("API_SUPPLIERINVOICE_PROCESS_SRV", "A_SupplierInvoice"): invoices,
        ("API_SUPPLIERINVOICE_PROCESS_SRV", "A_SuplrInvcItemPurOrdRef"): invoice_po_items,
        ("API_SUPPLIERINVOICE_PROCESS_SRV", "A_SupplierInvoiceItemGLAcct"): invoice_gl,
        ("API_SUPPLIERINVOICE_PROCESS_SRV", "A_SupplierInvoiceTax"): invoice_tax,
        ("API_SUPPLIERINVOICE_PROCESS_SRV", "A_SupplierInvoiceWhldgTax"): [],
        ("API_MATERIAL_STOCK_SRV", "A_MaterialStock"): stock_headers,
        ("API_MATERIAL_STOCK_SRV", "A_MatlStkInAcctMod"): stock_rows,
    }
