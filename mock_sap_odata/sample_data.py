"""Fictitious Iberia Demo FI/CO data, plus linked SD/MM rows from ``sd_mm_data``.

Nothing here is a real company or bank account.

Company code ES10, chart CAES, controlling area ES10, ledger 0L, currency EUR.
Open supplier items in 2026 are 12,500 + 4,800 + 8,600 = 25,900.
A further 5,000 invoice was cleared, so the payables trial balance credits
30,900, debits 5,000 and ends at -25,900 (credit balance).
"""

from __future__ import annotations

from mock_sap_odata.sd_mm_data import build_sd_mm_rows

COMPANY = "ES10"
CHART = "CAES"
AREA = "ES10"
LEDGER = "0L"
CURRENCY = "EUR"
VALID_TO = "9999-12-31T00:00:00"
YEAR = "2026"

# Story figures asserted by the integration test.
SUPPLIER_ACEROS = "100001"
SUPPLIER_EBRO = "100002"
SUPPLIER_ATLANTICO = "100003"
CUSTOMER_DUERO = "200001"
CUSTOMER_NORDIC = "200002"
EBRO_OPEN_AMOUNT = "4800.00"
ATLANTICO_VARIANCE = "500.00"
PAYABLES_GL = "0040000000"
PAYABLES_ENDING = "-25900.00"
INTERNAL_ORDER = "ORD-1001"
VALENCIA_ASSET = "000000110000"


def _text(key_fields: dict, language: str, name: str) -> dict:
    return {**key_fields, "Language": language, "Name": name}


def build_rows() -> dict[tuple[str, str], list[dict]]:
    company = [{
        "CompanyCode": COMPANY,
        "CompanyCodeName": "Iberia Demo Industrial S.L.",
        "CityName": "Madrid",
        "Country": "ES",
        "Currency": CURRENCY,
        "ChartOfAccounts": CHART,
        "FiscalYearVariant": "K4",
        "ControllingArea": AREA,
        "Language": "ES",
    }]
    chart = [{
        "ChartOfAccounts": CHART,
        "ChartOfAccountsName": "Plan de cuentas Iberia Demo",
    }]
    chart_text = [
        _text({"ChartOfAccounts": CHART}, "ES", "Plan de cuentas Iberia Demo"),
        _text({"ChartOfAccounts": CHART}, "EN", "Iberia Demo chart of accounts"),
    ]
    accounts = [
        ("0011300000", "Maquinaria", "A"),
        ("0011400000", "Utillaje", "A"),
        ("0021700000", "Equipos para procesos de información", "A"),
        ("0028100000", "Amortización acumulada de maquinaria", "A"),
        ("0040000000", "Proveedores", "K"),
        ("0041000000", "Acreedores por prestaciones de servicios", "K"),
        ("0043000000", "Clientes", "D"),
        ("0047200000", "HP IVA soportado", "S"),
        ("0047700000", "HP IVA repercutido", "S"),
        ("0057200000", "Bancos c/c EUR", "A"),
        ("0060000000", "Compras de mercaderías", "S"),
        ("0060900000", "Diferencias de precio en compras", "S"),
        ("0068100000", "Amortización del inmovilizado material", "S"),
        ("0070000000", "Ventas de mercaderías", "S"),
    ]
    gl = [{
        "ChartOfAccounts": CHART,
        "GLAccount": number,
        "GLAccountName": name,
        "GLAccountType": kind,
        "AccountIsBlockedForPosting": False,
    } for number, name, kind in accounts]
    gl_text = []
    for number, name, _kind in accounts:
        gl_text.append({"ChartOfAccounts": CHART, "GLAccount": number, "Language": "ES", "GLAccountName": name})
        gl_text.append({"ChartOfAccounts": CHART, "GLAccount": number, "Language": "EN", "GLAccountName": name})

    cost_centers = [
        ("ES10-1000", "Administración Madrid", "ES10-PC01"),
        ("ES10-2000", "Planta Valencia", "ES10-PC01"),
        ("ES10-2100", "Calidad Valencia", "ES10-PC01"),
        ("ES10-3000", "Comercial Barcelona", "ES10-PC02"),
        ("ES10-4000", "Logística Zaragoza", "ES10-PC02"),
    ]
    cost_center_rows = [{
        "ControllingArea": AREA,
        "CostCenter": number,
        "CostCenterName": name,
        "ProfitCenter": profit,
        "CompanyCode": COMPANY,
        "ValidityStartDate": "2020-01-01T00:00:00",
        "ValidityEndDate": VALID_TO,
        "Currency": CURRENCY,
    } for number, name, profit in cost_centers]
    cost_center_text = []
    for number, name, _profit in cost_centers:
        keys = {"ControllingArea": AREA, "CostCenter": number, "ValidityEndDate": VALID_TO}
        cost_center_text.append({**keys, "Language": "ES", "CostCenterName": name})
        cost_center_text.append({**keys, "Language": "EN", "CostCenterName": name})

    profit_centers = [
        ("ES10-PC01", "Industrial"),
        ("ES10-PC02", "Comercial"),
    ]
    profit_rows = [{
        "ControllingArea": AREA,
        "ProfitCenter": number,
        "ProfitCenterName": name,
        "CompanyCode": COMPANY,
        "ValidityStartDate": "2020-01-01T00:00:00",
        "ValidityEndDate": VALID_TO,
    } for number, name in profit_centers]
    profit_text = []
    for number, name in profit_centers:
        keys = {"ControllingArea": AREA, "ProfitCenter": number, "ValidityEndDate": VALID_TO}
        profit_text.append({**keys, "Language": "ES", "ProfitCenterName": name})
        profit_text.append({**keys, "Language": "EN", "ProfitCenterName": name})

    activity = [{
        "ControllingArea": AREA,
        "CostCtrActivityType": "MACH",
        "CostCtrActivityTypeName": "Hora de máquina",
        "ValidityEndDate": VALID_TO,
        "Unit": "H",
    }]
    activity_text = [
        {"ControllingArea": AREA, "CostCtrActivityType": "MACH", "ValidityEndDate": VALID_TO,
         "Language": "ES", "CostCtrActivityTypeName": "Hora de máquina"},
        {"ControllingArea": AREA, "CostCtrActivityType": "MACH", "ValidityEndDate": VALID_TO,
         "Language": "EN", "CostCtrActivityTypeName": "Machine hour"},
    ]
    skf = [{
        "ControllingArea": AREA,
        "StatisticalKeyFigure": "EMPL",
        "StatisticalKeyFigureName": "Plantilla media",
        "Unit": "EA",
    }]
    skf_text = [
        {"ControllingArea": AREA, "StatisticalKeyFigure": "EMPL", "Language": "ES",
         "StatisticalKeyFigureName": "Plantilla media"},
        {"ControllingArea": AREA, "StatisticalKeyFigure": "EMPL", "Language": "EN",
         "StatisticalKeyFigureName": "Average headcount"},
    ]

    def partner(number: str, name: str, city: str, country: str, role: str) -> dict:
        return {
            "number": number,
            "name": name,
            "city": city,
            "country": country,
            "role": role,
        }

    partners = [
        partner(SUPPLIER_ACEROS, "Aceros del Turia Demo S.L.", "Valencia", "ES", "supplier"),
        partner(SUPPLIER_EBRO, "Logística Ebro Demo S.A.", "Zaragoza", "ES", "supplier"),
        partner(SUPPLIER_ATLANTICO, "Componentes Atlántico Demo Lda.", "Porto", "PT", "supplier"),
        partner(CUSTOMER_DUERO, "Bodegas Duero Demo S.A.", "Valladolid", "ES", "customer"),
        partner(CUSTOMER_NORDIC, "Nordic Retail Demo AB", "Stockholm", "SE", "customer"),
    ]
    streets = {
        SUPPLIER_ACEROS: "Calle de la Demo 12",
        SUPPLIER_EBRO: "Avenida del Mock 8",
        SUPPLIER_ATLANTICO: "Rua do Ensaio 4",
        CUSTOMER_DUERO: "Camino del Piloto 3",
        CUSTOMER_NORDIC: "Demovägen 7",
    }
    business_partners = [{
        "BusinessPartner": item["number"],
        "BusinessPartnerFullName": item["name"],
        "BusinessPartnerCategory": "2",
        "BusinessPartnerGrouping": "BP02",
    } for item in partners]
    roles = []
    addresses = []
    taxes = []
    for item in partners:
        codes = ("FLVN00", "FLVN01") if item["role"] == "supplier" else ("FLCU00", "FLCU01")
        for code in codes:
            roles.append({"BusinessPartner": item["number"], "BusinessPartnerRole": code})
        addresses.append({
            "BusinessPartner": item["number"],
            "AddressID": "1",
            "StreetName": streets[item["number"]],
            "CityName": item["city"],
            "Country": item["country"],
        })
        taxes.append({
            "BusinessPartner": item["number"],
            "BPTaxType": "ES0" if item["country"] == "ES" else "XX0",
            "BPTaxNumber": "B00000000",
        })
    suppliers = [{
        "Supplier": item["number"],
        "SupplierName": item["name"],
        "Country": item["country"],
        "CityName": item["city"],
    } for item in partners if item["role"] == "supplier"]
    supplier_company = [{
        "Supplier": item["number"],
        "CompanyCode": COMPANY,
        "PaymentTerms": "0001",
        "PaymentTermsName": "30 días netos",
        "ReconciliationAccount": PAYABLES_GL,
    } for item in partners if item["role"] == "supplier"]
    supplier_purchasing = [{
        "Supplier": item["number"],
        "PurchasingOrganization": COMPANY,
        "PurchaseOrderCurrency": CURRENCY,
    } for item in partners if item["role"] == "supplier"]
    customers = [{
        "Customer": item["number"],
        "CustomerName": item["name"],
        "Country": item["country"],
        "CityName": item["city"],
    } for item in partners if item["role"] == "customer"]
    customer_company = [{
        "Customer": item["number"],
        "CompanyCode": COMPANY,
        "ReconciliationAccount": "0043000000",
        "PaymentTerms": "0001",
    } for item in partners if item["role"] == "customer"]

    def line(**fields) -> dict:
        row = {
            "CompanyCode": COMPANY,
            "FiscalYear": YEAR,
            "CompanyCodeCurrency": CURRENCY,
            "TransactionCurrency": CURRENCY,
            "IsCleared": False,
            "Ledger": LEDGER,
        }
        row.update(fields)
        row["AmountInCompanyCodeCurrency"] = row["AmountInTransactionCurrency"]
        return row

    journal = [
        line(AccountingDocument="5100000001", AccountingDocumentItem="001", AccountingDocumentType="KR",
             PostingDate="2026-01-16T00:00:00", DocumentDate="2026-01-15T00:00:00", NetDueDate="2026-02-15T00:00:00",
             Supplier=SUPPLIER_ACEROS, GLAccount=PAYABLES_GL, DebitCreditCode="H",
             AmountInTransactionCurrency="-12500.00", SupplierInvoice="FT-2026/014", PurchasingDocument="4500002101",
             DocumentItemText="Factura 2026/014 de acero corrugado. Pago no bloqueado."),
        line(AccountingDocument="5100000001", AccountingDocumentItem="002", AccountingDocumentType="KR",
             PostingDate="2026-01-16T00:00:00", DocumentDate="2026-01-15T00:00:00",
             GLAccount="0060000000", DebitCreditCode="S", AmountInTransactionCurrency="10330.58",
             CostCenter="ES10-2000", ProfitCenter="ES10-PC01", PurchasingDocument="4500002101",
             DocumentItemText="Compra de acero, planta Valencia."),
        line(AccountingDocument="5100000001", AccountingDocumentItem="003", AccountingDocumentType="KR",
             PostingDate="2026-01-16T00:00:00", DocumentDate="2026-01-15T00:00:00",
             GLAccount="0047200000", DebitCreditCode="S", AmountInTransactionCurrency="2169.42",
             DocumentItemText="IVA soportado 21%."),
        line(AccountingDocument="5100000002", AccountingDocumentItem="001", AccountingDocumentType="KR",
             PostingDate="2026-02-10T00:00:00", DocumentDate="2026-02-09T00:00:00", NetDueDate="2026-03-01T00:00:00",
             Supplier=SUPPLIER_EBRO, GLAccount=PAYABLES_GL, DebitCreditCode="H",
             AmountInTransactionCurrency="-4800.00", SupplierInvoice="FT-2026/088", PurchasingDocument="4500002180",
             PaymentBlockingReason="A", PaymentBlockingReasonText="Falta entrada de mercancías",
             DocumentItemText="Bloqueo de pago: falta la entrada de mercancías (GR) del pedido 4500002180."),
        line(AccountingDocument="5100000002", AccountingDocumentItem="002", AccountingDocumentType="KR",
             PostingDate="2026-02-10T00:00:00", DocumentDate="2026-02-09T00:00:00",
             GLAccount="0060000000", DebitCreditCode="S", AmountInTransactionCurrency="3966.94",
             CostCenter="ES10-4000", ProfitCenter="ES10-PC02", PurchasingDocument="4500002180",
             DocumentItemText="Servicio logístico pendiente de entrada de mercancías."),
        line(AccountingDocument="5100000002", AccountingDocumentItem="003", AccountingDocumentType="KR",
             PostingDate="2026-02-10T00:00:00", DocumentDate="2026-02-09T00:00:00",
             GLAccount="0047200000", DebitCreditCode="S", AmountInTransactionCurrency="833.06",
             DocumentItemText="IVA soportado 21%."),
        line(AccountingDocument="5100000003", AccountingDocumentItem="001", AccountingDocumentType="KR",
             PostingDate="2026-03-12T00:00:00", DocumentDate="2026-03-11T00:00:00", NetDueDate="2026-04-10T00:00:00",
             Supplier=SUPPLIER_ATLANTICO, GLAccount=PAYABLES_GL, DebitCreditCode="H",
             AmountInTransactionCurrency="-8600.00", SupplierInvoice="FT-2026/141", PurchasingDocument="4500002214",
             PaymentBlockingReason="P", PaymentBlockingReasonText="Diferencia de precio",
             DocumentItemText="Bloqueo de pago: diferencia de precio de 500,00 EUR frente al pedido 4500002214."),
        line(AccountingDocument="5100000003", AccountingDocumentItem="002", AccountingDocumentType="KR",
             PostingDate="2026-03-12T00:00:00", DocumentDate="2026-03-11T00:00:00",
             GLAccount="0060000000", DebitCreditCode="S", AmountInTransactionCurrency="6607.44",
             CostCenter="ES10-2000", ProfitCenter="ES10-PC01", PurchasingDocument="4500002214",
             DocumentItemText="Compra de componentes, base sin la diferencia de precio."),
        line(AccountingDocument="5100000003", AccountingDocumentItem="003", AccountingDocumentType="KR",
             PostingDate="2026-03-12T00:00:00", DocumentDate="2026-03-11T00:00:00",
             GLAccount="0060900000", DebitCreditCode="S", AmountInTransactionCurrency="500.00",
             CostCenter="ES10-2000", ProfitCenter="ES10-PC01", PurchasingDocument="4500002214",
             DocumentItemText="Diferencia de precio de 500,00 EUR."),
        line(AccountingDocument="5100000003", AccountingDocumentItem="004", AccountingDocumentType="KR",
             PostingDate="2026-03-12T00:00:00", DocumentDate="2026-03-11T00:00:00",
             GLAccount="0047200000", DebitCreditCode="S", AmountInTransactionCurrency="1492.56",
             DocumentItemText="IVA soportado 21%."),
        line(AccountingDocument="5100000099", AccountingDocumentItem="001", AccountingDocumentType="KR",
             PostingDate="2026-04-20T00:00:00", DocumentDate="2026-04-18T00:00:00", NetDueDate="2026-05-15T00:00:00",
             Supplier=SUPPLIER_ACEROS, GLAccount=PAYABLES_GL, DebitCreditCode="H",
             AmountInTransactionCurrency="-5000.00", IsCleared=True,
             ClearingDate="2026-06-30T00:00:00", ClearingAccountingDocument="1500000001",
             DocumentItemText="Factura ya compensada el 2026-06-30. No es una partida abierta."),
        line(AccountingDocument="1500000001", AccountingDocumentItem="001", AccountingDocumentType="KZ",
             PostingDate="2026-06-30T00:00:00", DocumentDate="2026-06-30T00:00:00",
             Supplier=SUPPLIER_ACEROS, GLAccount=PAYABLES_GL, DebitCreditCode="S",
             AmountInTransactionCurrency="5000.00", IsCleared=True,
             ClearingDate="2026-06-30T00:00:00", ClearingAccountingDocument="5100000099",
             DocumentItemText="Pago compensado de la factura 5100000099."),
        line(AccountingDocument="1400000001", AccountingDocumentItem="001", AccountingDocumentType="DR",
             PostingDate="2026-10-02T00:00:00", DocumentDate="2026-10-01T00:00:00", NetDueDate="2026-11-01T00:00:00",
             Customer=CUSTOMER_DUERO, GLAccount="0043000000", DebitCreditCode="S",
             AmountInTransactionCurrency="18150.00",
             DocumentItemText="Factura de vino a granel. Vencida el 2026-11-01 y sin compensar."),
        line(AccountingDocument="1400000001", AccountingDocumentItem="002", AccountingDocumentType="DR",
             PostingDate="2026-10-02T00:00:00", DocumentDate="2026-10-01T00:00:00",
             GLAccount="0070000000", DebitCreditCode="H", AmountInTransactionCurrency="-15000.00",
             CostCenter="ES10-3000", ProfitCenter="ES10-PC02",
             DocumentItemText="Venta de mercaderías, Bodegas Duero Demo."),
        line(AccountingDocument="1400000001", AccountingDocumentItem="003", AccountingDocumentType="DR",
             PostingDate="2026-10-02T00:00:00", DocumentDate="2026-10-01T00:00:00",
             GLAccount="0047700000", DebitCreditCode="H", AmountInTransactionCurrency="-3150.00",
             DocumentItemText="IVA repercutido 21%."),
        line(AccountingDocument="1400000002", AccountingDocumentItem="001", AccountingDocumentType="DR",
             PostingDate="2026-12-01T00:00:00", DocumentDate="2026-12-01T00:00:00", NetDueDate="2027-01-15T00:00:00",
             Customer=CUSTOMER_NORDIC, GLAccount="0043000000", DebitCreditCode="S",
             AmountInTransactionCurrency="9075.00",
             DocumentItemText="Factura de exportación demo. Vencimiento 2027-01-15, todavía no vencida."),
        line(AccountingDocument="1400000002", AccountingDocumentItem="002", AccountingDocumentType="DR",
             PostingDate="2026-12-01T00:00:00", DocumentDate="2026-12-01T00:00:00",
             GLAccount="0070000000", DebitCreditCode="H", AmountInTransactionCurrency="-7500.00",
             CostCenter="ES10-3000", ProfitCenter="ES10-PC02",
             DocumentItemText="Venta de mercaderías, Nordic Retail Demo."),
        line(AccountingDocument="1400000002", AccountingDocumentItem="003", AccountingDocumentType="DR",
             PostingDate="2026-12-01T00:00:00", DocumentDate="2026-12-01T00:00:00",
             GLAccount="0047700000", DebitCreditCode="H", AmountInTransactionCurrency="-1575.00",
             DocumentItemText="IVA repercutido 21%."),
        line(AccountingDocument="0100000001", AccountingDocumentItem="001", AccountingDocumentType="SA",
             PostingDate="2026-05-20T00:00:00", DocumentDate="2026-05-20T00:00:00",
             GLAccount="0011300000", DebitCreditCode="S", AmountInTransactionCurrency="48000.00",
             CostCenter="ES10-2000", ProfitCenter="ES10-PC01", OrderID=INTERNAL_ORDER,
             DocumentItemText="Alta de la línea de envasado Valencia, orden interna ORD-1001."),
        line(AccountingDocument="0100000001", AccountingDocumentItem="002", AccountingDocumentType="SA",
             PostingDate="2026-05-20T00:00:00", DocumentDate="2026-05-20T00:00:00",
             GLAccount="0057200000", DebitCreditCode="H", AmountInTransactionCurrency="-48000.00",
             DocumentItemText="Pago al contado demo de la línea de envasado. No es una partida de proveedor."),
    ]

    def balance(account: str, debit: str, credit: str, ending: str) -> dict:
        return {
            "CompanyCode": COMPANY,
            "Ledger": LEDGER,
            "GLAccount": account,
            "CompanyCodeCurrency": CURRENCY,
            "StartingBalanceAmtInCoCodeCrcy": "0.00",
            "DebitAmountInCoCodeCrcy": debit,
            "CreditAmountInCoCodeCrcy": credit,
            "EndingBalanceAmtInCoCodeCrcy": ending,
            "FiscalYear": YEAR,
        }

    trial = [
        balance(PAYABLES_GL, "5000.00", "30900.00", PAYABLES_ENDING),
        balance("0043000000", "27225.00", "0.00", "27225.00"),
        balance("0060000000", "20904.96", "0.00", "20904.96"),
        balance("0060900000", "500.00", "0.00", "500.00"),
        balance("0070000000", "0.00", "22500.00", "-22500.00"),
        balance("0011300000", "48000.00", "0.00", "48000.00"),
    ]

    def universal(document: str, item: str, account: str, amount: str, period: str, **extra) -> dict:
        return {
            "CompanyCode": COMPANY,
            "FiscalYear": YEAR,
            "LedgerFiscalYear": YEAR,
            "AccountingDocument": document,
            "Ledger": LEDGER,
            "LedgerGLLineItem": item,
            "SourceLedger": LEDGER,
            "GLAccount": account,
            "FiscalYearPeriod": period,
            "AmountInCompanyCodeCurrency": amount,
            "CompanyCodeCurrency": CURRENCY,
            "AmountInTransactionCurrency": amount,
            "TransactionCurrency": CURRENCY,
            "ControllingArea": AREA,
            **extra,
        }

    universal_rows = [
        universal("5100000002", "000001", PAYABLES_GL, "-4800.00", "2026002", Supplier=SUPPLIER_EBRO),
        universal("5100000002", "000002", "0060000000", "3966.94", "2026002",
                  CostCenter="ES10-4000", ProfitCenter="ES10-PC02"),
        universal("5100000003", "000003", "0060900000", "500.00", "2026003",
                  CostCenter="ES10-2000", ProfitCenter="ES10-PC01"),
        universal("0100000001", "000001", "0011300000", "48000.00", "2026005",
                  CostCenter="ES10-2000", ProfitCenter="ES10-PC01", OrderID=INTERNAL_ORDER),
    ]
    actuals = [
        {"ControllingArea": AREA, "Ledger": LEDGER, "LedgerFiscalYear": YEAR, "CostCenter": "ES10-2000",
         "GLAccount": "0060000000", "FiscalPeriod": "001", "AmountInCompanyCodeCurrency": "10330.58",
         "CompanyCodeCurrency": CURRENCY, "ControllingAreaCurrency": CURRENCY},
        {"ControllingArea": AREA, "Ledger": LEDGER, "LedgerFiscalYear": YEAR, "CostCenter": "ES10-2000",
         "GLAccount": "0060000000", "FiscalPeriod": "003", "AmountInCompanyCodeCurrency": "6607.44",
         "CompanyCodeCurrency": CURRENCY, "ControllingAreaCurrency": CURRENCY},
        {"ControllingArea": AREA, "Ledger": LEDGER, "LedgerFiscalYear": YEAR, "CostCenter": "ES10-2000",
         "GLAccount": "0060900000", "FiscalPeriod": "003", "AmountInCompanyCodeCurrency": ATLANTICO_VARIANCE,
         "CompanyCodeCurrency": CURRENCY, "ControllingAreaCurrency": CURRENCY},
        {"ControllingArea": AREA, "Ledger": LEDGER, "LedgerFiscalYear": YEAR, "CostCenter": "ES10-2000",
         "GLAccount": "0011300000", "FiscalPeriod": "005", "AmountInCompanyCodeCurrency": "48000.00",
         "CompanyCodeCurrency": CURRENCY, "ControllingAreaCurrency": CURRENCY, "OrderID": INTERNAL_ORDER},
        {"ControllingArea": AREA, "Ledger": LEDGER, "LedgerFiscalYear": YEAR, "CostCenter": "ES10-4000",
         "GLAccount": "0060000000", "FiscalPeriod": "002", "AmountInCompanyCodeCurrency": "3966.94",
         "CompanyCodeCurrency": CURRENCY, "ControllingAreaCurrency": CURRENCY},
    ]
    plan = [{
        "ControllingArea": AREA, "Ledger": LEDGER, "LedgerFiscalYear": YEAR, "CostCenter": "ES10-2000",
        "PlanningCategory": "PLN", "GLAccount": "0060000000", "FiscalPeriod": "000",
        "AmountInCompanyCodeCurrency": "25000.00", "CompanyCodeCurrency": CURRENCY,
    }]
    assets = [
        {"CompanyCode": COMPANY, "MasterFixedAsset": VALENCIA_ASSET, "FixedAsset": "0000",
         "FixedAssetDescription": "Línea de envasado Valencia", "CostCenter": "ES10-2000",
         "InternalOrder": INTERNAL_ORDER, "AssetCapitalizationDate": "2026-05-20T00:00:00"},
        {"CompanyCode": COMPANY, "MasterFixedAsset": "000000121000", "FixedAsset": "0000",
         "FixedAssetDescription": "Servidor de demostración Madrid", "CostCenter": "ES10-1000",
         "AssetCapitalizationDate": "2026-02-01T00:00:00"},
    ]
    valuations = [
        {"CompanyCode": COMPANY, "MasterFixedAsset": VALENCIA_ASSET, "FixedAsset": "0000",
         "DepreciationArea": "01", "DepreciationKey": "LINS", "PlannedUsefulLifeInYears": 10,
         "DepreciationCalculationStartDate": "2026-06-01T00:00:00"},
        {"CompanyCode": COMPANY, "MasterFixedAsset": "000000121000", "FixedAsset": "0000",
         "DepreciationArea": "01", "DepreciationKey": "LINS", "PlannedUsefulLifeInYears": 5,
         "DepreciationCalculationStartDate": "2026-03-01T00:00:00"},
    ]
    banks = [
        {"BankCountry": "ES", "BankInternalID": "21000418", "BankName": "Banco Demo Ibérico",
         "SWIFTCode": "IBDMESMMXXX", "CityName": "Madrid", "Country": "ES"},
        {"BankCountry": "ES", "BankInternalID": "00493000", "BankName": "Caja Demo Mediterráneo",
         "SWIFTCode": "CDMMESMMXXX", "CityName": "Valencia", "Country": "ES"},
        {"BankCountry": "DE", "BankInternalID": "99999999", "BankName": "Demo Bank Frankfurt",
         "SWIFTCode": "DMFTDEFFXXX", "CityName": "Frankfurt", "Country": "DE"},
    ]
    rows = {
        ("API_COMPANYCODE_SRV", "A_CompanyCode"): company,
        ("API_CHARTOFACCOUNTS_SRV", "A_ChartOfAccounts"): chart,
        ("API_CHARTOFACCOUNTS_SRV", "A_ChartOfAccountsText"): chart_text,
        ("API_GLACCOUNTINCHARTOFACCOUNTS_SRV", "A_GLAccountInChartOfAccounts"): gl,
        ("API_GLACCOUNTINCHARTOFACCOUNTS_SRV", "A_GLAccountText"): gl_text,
        ("API_CONTROLLINGAREA_SRV", "A_ControllingArea"): [{
            "ControllingArea": AREA,
            "ControllingAreaName": "Controlling Iberia Demo",
            "Currency": CURRENCY,
            "ChartOfAccounts": CHART,
            "FiscalYearVariant": "K4",
        }],
        ("API_COSTCENTER_SRV", "A_CostCenter"): cost_center_rows,
        ("API_COSTCENTER_SRV", "A_CostCenterText"): cost_center_text,
        ("API_PROFITCENTER_SRV", "A_ProfitCenter"): profit_rows,
        ("API_PROFITCENTER_SRV", "A_ProfitCenterText"): profit_text,
        ("API_COSTCENTERACTIVITYTYPE_SRV", "A_CostCenterActivityType"): activity,
        ("API_COSTCENTERACTIVITYTYPE_SRV", "A_CostCenterActivityTypeText"): activity_text,
        ("API_STATISTICALKEYFIGURE_SRV", "A_StatisticalKeyFigure"): skf,
        ("API_STATISTICALKEYFIGURE_SRV", "A_StatisticalKeyFigureText"): skf_text,
        ("API_OPLACCTGDOCITEMCUBE_SRV", "A_OperationalAcctgDocItemCube"): journal,
        ("C_TRIALBALANCE_CDS", "C_TRIALBALANCEResults"): trial,
        ("API_GLACCOUNTLINEITEM", "GLAccountLineItem"): universal_rows,
        ("API_JOURNALENTRYITEMBASIC_SRV", "A_JournalEntryItemBasic"): actuals,
        ("API_FINPLANNINGENTRYITEM_SRV", "A_FinPlanningEntryItem"): plan,
        ("API_BUSINESS_PARTNER", "A_BusinessPartner"): business_partners,
        ("API_BUSINESS_PARTNER", "A_BusinessPartnerRole"): roles,
        ("API_BUSINESS_PARTNER", "A_BusinessPartnerAddress"): addresses,
        ("API_BUSINESS_PARTNER", "A_BusinessPartnerBank"): [],
        ("API_BUSINESS_PARTNER", "A_BusinessPartnerTaxNumber"): taxes,
        ("API_BUSINESS_PARTNER", "A_BuPaIdentification"): [],
        ("API_BUSINESS_PARTNER", "A_Supplier"): suppliers,
        ("API_BUSINESS_PARTNER", "A_SupplierCompany"): supplier_company,
        ("API_BUSINESS_PARTNER", "A_SupplierPurchasingOrg"): supplier_purchasing,
        ("API_BUSINESS_PARTNER", "A_Customer"): customers,
        ("API_BUSINESS_PARTNER", "A_CustomerCompany"): customer_company,
        ("API_BUSINESS_PARTNER", "A_CustomerSalesArea"): [],
        ("api_fixedasset/srvd_a2x/sap/fixedasset/0001", "FixedAsset"): assets,
        ("api_fixedasset/srvd_a2x/sap/fixedasset/0001", "FixedAssetValuation"): valuations,
        ("api_bank/srvd_a2x/sap/bank/0001", "Bank"): banks,
    }
    rows.update(build_sd_mm_rows())
    return rows
