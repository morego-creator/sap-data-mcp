# Guía rápida: piloto FI/CO de solo lectura

Puesta en marcha del fork [`morego-creator/sap-data-mcp`](https://github.com/morego-creator/sap-data-mcp) para una demo y un piloto de FI/CO sobre SAP S/4HANA on-premise o Private Cloud. El mismo mock local incluye ya el ciclo SD (pedido de venta → entrega → factura) y el ciclo MM (pedido de compra → entrada de mercancías → factura MIRO → stock), enlazados con las partidas FI de la sociedad ES10. No sustituye el diseño de autorizaciones del cliente: es la lista que Basis y Seguridad pueden revisar antes de conectar un sistema de DEV, sandbox o QAS.

## Qué cambia respecto a `w1ccc/sap-data-mcp`

El upstream publica un servidor MCP de solo lectura. Este fork mantiene ese límite y cierra dos vías que en un piloto FI/CO sobran.

| Tema | Upstream `w1ccc/sap-data-mcp` | Este fork |
|---|---|---|
| Ejecutar reports | La tool `run_report` llama a `INST_EXECUTE_REPORT`. Puede lanzar cualquier report que el usuario SAP arranque con SA38, limitado a un JSON de reports revisados. | Tool eliminada. `INST_EXECUTE_REPORT` no está en `READ_ONLY_FUNCTIONS`. El conector la rechaza antes de enviar nada a SAP. |
| Leer código ABAP | La tool `read_program_source` llama a `RPY_PROGRAM_READ` (equivalente a SE38 en visualización). | Tool eliminada. `RPY_PROGRAM_READ` tampoco está en la allowlist de funciones. |
| Lectura de tablas | `read_table` y `summarize_table` leen casi cualquier tabla, salvo una denylist de secretos (`USR02`, `RFCDES` y otras). | Se mantiene `_BLOCKED_TABLES` y, además, solo se aceptan las tablas de la allowlist FI/CO. |
| Ficheros locales | `.gitignore` cubre `.env` y los logs. | También `**/.env`, `**/.env.*` (siguen versionados los `*.env.example`), `**/config/SAP_SYSTEM_INFO*`, `**/logs/`, `*.jsonl` y `dev_rfc.log`. |
| Demo sin SAP | No hay un sistema de prueba en el repositorio. | `mock_sap_odata` sirve un OData HTTPS ficticio en `127.0.0.1`, con CA local. La verificación TLS de hosts remotos no se toca. |

La allowlist por defecto está en `private_cloud/rfc/tools/basis/table_allowlist.py`:

`T001`, `SKA1`, `SKB1`, `SKAT`, `CSKS`, `CSKT`, `CEPC`, `CEPCT`, `AUFK`, `BKPF`, `BSEG`, `ACDOCA`, `ANLA`, `ANLB`, `ANLC`, `BNKA`, `T005`, `T007A`, `T007S`, `T052`, `T052U`, `EKKO`, `EKPO`, `RBKP`, `RSEG`, `BUT000`, `LFA1`, `LFB1`, `KNA1`, `KNB1`, `EDIDC`, `EDIDS`.

Quedan fuera a propósito las cuentas bancarias de interlocutor (`LFBK`, `KNBK`, `BUT0BK`), los datos de HR (`PA*`) y las tablas de usuarios (`USR*`). `BNKA` es el maestro de bancos (entidad y clave bancaria), no el número de cuenta del proveedor o del cliente. `list_table_fields` puede seguir describiendo una tabla que no esté en la denylist de secretos; las filas solo salen por `read_table` y `summarize_table`, y esas dos exigen la allowlist.

Para añadir una tabla ya aprobada en local, copie `private_cloud/rfc/config/allowed_tables.local.example` a `allowed_tables.local` (no se versiona) o defina `SAP_TABLE_ALLOWLIST_FILE` con la ruta de un fichero del mismo formato. Un nombre que esté en `_BLOCKED_TABLES` sigue rechazado aunque figure en ese fichero.

## OData primero; RFC solo si hace falta

En S/4HANA on-premise o Private Cloud, el camino del piloto es `private_cloud/odata` (cliente MCP `sap_private_odata`).

- Habla por HTTPS con servicios OData estándar. No abre un destino RFC, no llama a `RFC_READ_TABLE` y no puede ejecutar programas.
- La autorización se recorta por servicio (`S_SERVICE`) y por el rol de visualización FI/CO. Eso se explica mejor en un comité de seguridad que un usuario RFC con acceso genérico a tablas.
- Los datos salen con la semántica del API (sociedad, cuenta de mayor, centro de coste, partidas), no como filas crudas de `BSEG` o `ACDOCA`.

Servicios FI/CO que este repositorio ya mapea y que bastan para la demo:

- Sociedad, plan de cuentas y cuenta de mayor: `API_COMPANYCODE_SRV`, `API_CHARTOFACCOUNTS_SRV`, `API_GLACCOUNTINCHARTOFACCOUNTS_SRV`.
- Partidas y balance: `API_OPLACCTGDOCITEMCUBE_SRV`, `API_GLACCOUNTLINEITEM`, `C_TRIALBALANCE_CDS`.
- Controlling: `API_CONTROLLINGAREA_SRV`, `API_COSTCENTER_SRV`, `API_PROFITCENTER_SRV`, `API_COSTCENTERACTIVITYTYPE_SRV`, `API_STATISTICALKEYFIGURE_SRV`, `API_JOURNALENTRYITEMBASIC_SRV`, `API_FINPLANNINGENTRYITEM_SRV`.
- Activo fijo y banco (maestro): `api_fixedasset`, `api_bank`.
- Interlocutor comercial, proveedor y cliente: `API_BUSINESS_PARTNER`.

`API_BUSINESS_PARTNER` incluye la entidad `A_BusinessPartnerBank`. En el piloto no pida números de cuenta. Si el rol de Gateway puede limitar entidades, deje esa entidad fuera.

Use RFC (`private_cloud/rfc`, cliente `sap_private_rfc`) solo cuando el caso no tenga servicio OData y Basis haya aceptado el destino. En ese modo siguen los BAPI de lectura y las dos tools de tabla, acotadas a la allowlist. Sigue sin haber ejecución de reports ni lectura de código fuente.

## Puesta en marcha local (Python 3.12)

Hace falta Python 3.12. Los comandos son para Linux o macOS. En Windows PowerShell el intérprete del entorno es `.venv\Scripts\python.exe` y `cp` se sustituye por `Copy-Item`.

### Cinco minutos en el portátil, sin SAP

Esta demo no abre ninguna conexión con un sistema SAP. Levanta un OData ficticio en `https://127.0.0.1:8443`, solo en el bucle local, con datos de la sociedad **ES10** «Iberia Demo Industrial S.L.» (EUR), ejercicio 2026. Incluye FI/CO y, enlazados con esas partidas, pedidos de venta, entregas, facturas SD, pedidos de compra, movimientos de mercancía, facturas MIRO y stock. El cliente MCP sigue exigiendo HTTPS y comprueba el certificado: el mock genera una CA local y hay que indicarla en `SAP_API_CA_BUNDLE`. Esa CA no sirve para un host remoto, y el código de `shared/odata.py` no desactiva la verificación.

Hace falta `openssl` en el `PATH` (en Windows vale el que instala Git). Una sola vez:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Terminal 1, desde la raíz del repositorio:

```bash
.venv/bin/python -m mock_sap_odata
```

El proceso escribe la CA en `private_cloud/odata/config/certs/mock-sap-ca.pem` e imprime el bloque de configuración. Déjelo en marcha.

Terminal 2. Cree `private_cloud/odata/.env` (no se versiona) con exactamente estos valores:

```text
SAP_API_BASE_URL=https://127.0.0.1:8443
SAP_API_AUTH=basic
SAP_API_USERNAME=DEMO
SAP_API_PASSWORD=iberia-demo
SAP_API_CLIENT=100
SAP_API_LANGUAGE=ES
SAP_API_CA_BUNDLE=config/certs/mock-sap-ca.pem
```

`DEMO` / `iberia-demo` solo autentican este proceso local. No son un usuario SAP.

Registre el servidor MCP `sap_private_odata` como en la sección siguiente, con `private_cloud/odata/server.py`. En Cursor o Claude Desktop, la primera comprobación es `health_check` y `test_sap_api_connection(service="company_code")`. Después puede preguntar, en español:

1. ¿Qué razón social y moneda tiene la sociedad ES10?
2. En la sociedad ES10 y el ejercicio 2026, ¿por qué no se ha pagado la factura del proveedor 100002?
3. De las partidas abiertas de proveedor en ES10 en 2026, ¿cuáles están vencidas y cuáles tienen bloqueo de pago? Distingue el motivo.
4. ¿Cuál es el saldo de la cuenta de mayor 0040000000 en el ledger 0L de ES10 entre el 2026-01-01 y el 2026-12-31?
5. ¿Qué centros de coste hay en el área de controlling ES10 y qué activo fijo de la planta de Valencia está ligado a la orden interna ORD-1001?

Los interlocutores de la demo son 100001 Aceros del Turia Demo, 100002 Logística Ebro Demo, 100003 Componentes Atlántico Demo, 200001 Bodegas Duero Demo y 200002 Nordic Retail Demo. El mock no trae números de cuenta bancaria de esos interlocutores: `A_BusinessPartnerBank` existe y está vacío. Los bancos que devuelve son maestros ficticios (Banco Demo Ibérico, Caja Demo Mediterráneo, Demo Bank Frankfurt).

### SD y MM en el mismo mock ES10

Los servicios OData de ventas y compras ya estaban mapeados en `private_cloud/odata`. El mock sirve ahora datos coherentes para preguntar por el flujo completo. En un S/4HANA real hay que activar cada servicio en Gateway y autorizar `S_SERVICE` igual que para FI/CO. El conector sigue siendo de solo lectura: únicamente GET, sin alta ni modificación de pedidos.

| Ciclo | Servicio | Entidades que lee la demo |
|---|---|---|
| Maestro de material | `API_PRODUCT_SRV` | `A_Product`, `A_ProductDescription`, `A_ProductPlant` |
| Pedido de venta | `API_SALES_ORDER_SRV` | `A_SalesOrder`, `A_SalesOrderItem`, `A_SalesOrderHeaderPartner` |
| Entrega de salida | `API_OUTBOUND_DELIVERY_SRV;v=0002` | `A_OutbDeliveryHeader`, `A_OutbDeliveryItem` |
| Factura SD | `API_BILLING_DOCUMENT_SRV` | `A_BillingDocument`, `A_BillingDocumentItem` |
| Pedido de compra | `API_PURCHASEORDER_PROCESS_SRV` | `A_PurchaseOrder`, `A_PurchaseOrderItem`, `A_PurOrdAccountAssignment` |
| Documento de material | `API_MATERIAL_DOCUMENT_SRV` | `A_MaterialDocumentHeader`, `A_MaterialDocumentItem` |
| Factura MM / MIRO | `API_SUPPLIERINVOICE_PROCESS_SRV` | `A_SupplierInvoice`, `A_SuplrInvcItemPurOrdRef` |
| Stock | `API_MATERIAL_STOCK_SRV` | `A_MaterialStock`, `A_MatlStkInAcctMod` |

Plantas de la demo: `ES11` Valencia y `ES12` Barcelona. Organización de ventas y de compras: `ES10`. Materiales ficticios: `IB-ACERO12`, `IB-COMPHID`, `IB-PALLOG`, `IB-VINOGR`, `IB-CAJAEXP`, `IB-JUNTAQI`, `IB-VALVBLK`. Tipos de stock en `A_MatlStkInAcctMod`: `01` libre utilización, `02` control de calidad, `07` bloqueado.

Preguntas de demo, en español, después de `test_sap_api_connection(service="sales_order")` o `service="purchase_order"`:

6. Sigue el pedido de venta `0000001001` de Bodegas Duero Demo (`200001`): entrega, factura SD y partida abierta FI del documento `1400000001`.
7. ¿Qué pedido de venta de `200001` está entregado solo en parte y todavía no se ha facturado?
8. ¿Por qué no se ha pagado el pedido `4500002180` de Logística Ebro Demo? Comprueba si hay entrada de mercancías 101 y el bloqueo de pago `A` de la factura `5100000002`.
9. En el pedido `4500002214` de Componentes Atlántico Demo, ¿la factura `5100000003` trae una diferencia de 500,00 EUR y el bloqueo `P`?
10. ¿Cuánto stock libre, en calidad y bloqueado hay de `IB-VALVBLK` en la planta `ES12`? ¿Y de `IB-JUNTAQI` en control de calidad en `ES11`?

Trazas que deben poder reconstruirse:

- **O2C Duero:** pedido `0000001001` → entrega `0080001001` → factura `0090001001` → FI-AR `1400000001` (18.150,00 EUR, vencida).
- **O2C Nordic:** pedido `0000001002` → entrega `0080001002` → factura `0090001002` → FI-AR `1400000002` (9.075,00 EUR).
- **O2C abierto:** pedido `0000001003` pide 200 PC de `IB-CAJAEXP`; la entrega `0080001003` saca 80 PC y no hay factura.
- **P2P Aceros:** pedido `4500002101` → entrada 101 `5000002101` → MIRO `5100000001`, sin bloqueo.
- **P2P Ebro:** pedido `4500002180` sin entrada de mercancías → MIRO `5100000002` con bloqueo `A`.
- **P2P Atlántico:** pedido `4500002214` → entrada 101 `5000002214` → MIRO `5100000003` con 500,00 EUR de diferencia y bloqueo `P`.

Ctrl+C en la terminal 1 detiene el mock. Para apuntar el mismo MCP a un S/4HANA de DEV o QAS, sustituya el `.env` por los datos reales y no reutilice esta CA.

### Servidor OData contra un S/4HANA real

```bash
git clone https://github.com/morego-creator/sap-data-mcp.git
cd sap-data-mcp
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example private_cloud/odata/.env
```

Edite `private_cloud/odata/.env` solo en la máquina local. No lo copie al chat ni al repositorio. Como mínimo: `SAP_API_BASE_URL`, `SAP_API_AUTH=basic`, `SAP_API_USERNAME`, `SAP_API_PASSWORD` y `SAP_API_CLIENT`. La comprobación TLS permanece activa.

Compruebe el proceso a mano:

```bash
.venv/bin/python private_cloud/odata/server.py
```

El proceso espera en stdio. Eso es lo normal en un servidor MCP. Deténgalo con Ctrl+C y regístrelo en el cliente.

**Cursor.** Fichero de proyecto `.cursor/mcp.json`, o de usuario `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "sap_private_odata": {
      "command": "/ruta/absoluta/sap-data-mcp/.venv/bin/python",
      "args": ["/ruta/absoluta/sap-data-mcp/private_cloud/odata/server.py"]
    }
  }
}
```

**Claude Desktop.** El mismo bloque `mcpServers`, en:

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- Linux: `~/.config/Claude/claude_desktop_config.json`

Reinicie Claude Desktop después de guardar. En Claude Code:

```bash
claude mcp add sap_private_odata -- /ruta/absoluta/sap-data-mcp/.venv/bin/python /ruta/absoluta/sap-data-mcp/private_cloud/odata/server.py
```

La primera comprobación es `health_check` y `test_sap_api_connection`. Una pregunta de demo puede ser «¿Qué centros de coste hay en la sociedad 1000?» o «Muestra las partidas abiertas del proveedor X en la sociedad Y». El asistente debe usar las tools de negocio.

### Servidor RFC (solo si OData no cubre el caso)

Además de Python 3.12 hacen falta el SAP NW RFC SDK y PyRFC. La instalación está en `private_cloud/rfc/docs/GOLDEN_PATH.md`.

```bash
.venv/bin/python -m pip install -r private_cloud/rfc/requirements.txt
cp private_cloud/rfc/.env.example private_cloud/rfc/.env
cp private_cloud/rfc/config/SAP_SYSTEM_INFO.example private_cloud/rfc/config/SAP_SYSTEM_INFO
```

Rellene usuario y contraseña en `.env`, y host, system number, mandante e idioma en `SAP_SYSTEM_INFO`. Los dos ficheros están en `.gitignore`. El sistema tiene que ser DEV, sandbox o QAS.

Registre el servidor con la etiqueta `sap_private_rfc` y el argumento `private_cloud/rfc/server.py`, con la misma forma de JSON que arriba. En la lista de tools no deben aparecer `run_report` ni `read_program_source`. La primera llamada de cada sesión es `test_sap_rfc_connection`.

## Checklist de autorizaciones (Basis / Seguridad)

Alcance: un usuario técnico de **DEV, sandbox o QAS**. No conecte producción para esta demo. No asigne `SAP_ALL` ni `SAP_NEW`. El usuario no necesita diálogo de SAP GUI.

### Si el piloto va por OData

1. Active en el Gateway solo los servicios de la lista anterior que la demo vaya a usar (`/IWFND/MAINT_SERVICE` o la transacción equivalente). Si la demo incluye SD/MM, active también los servicios de la tabla «SD y MM en el mismo mock ES10». No active el catálogo completo.
2. Autorice `S_SERVICE` solo para esos servicios (tipo HTTP / `HT`, nombre de servicio concreto). No use un comodín de servicios.
3. Asigne un rol de **visualización** FI/CO: sociedad, plan de cuentas, cuenta de mayor, documentos contables, centro de coste, centro de beneficio, orden interna y activo fijo, con actividad 03. Si entra SD/MM, el mismo criterio de visualización para pedido de venta, entrega, factura SD, pedido de compra, documento de material, factura MIRO, stock y maestro de material. Sin contabilizar, sin modificar maestros y sin aprobar.
4. No conceda `S_DEVELOP`. No conceda la transacción `SA38` ni autorización para `INST_EXECUTE_REPORT`. En OData no se usan, y tampoco deben quedar «por si acaso».
5. Trate `API_BUSINESS_PARTNER` con cuidado por `A_BusinessPartnerBank`.

### Si además se abre RFC

1. `S_RFC`, actividad 16, solo para los módulos o grupos de funciones que están en `READ_ONLY_FUNCTIONS` (`private_cloud/rfc/connectors/sap_rfc_connector.py`). No conceda `RFC_NAME = *`.
2. No autorice `INST_EXECUTE_REPORT` ni `RPY_PROGRAM_READ`. Este fork los rechaza en el conector, y el usuario SAP tampoco debe poder ejecutarlos.
3. No conceda la transacción `SA38` (ni `SE38`) ni el objeto `S_DEVELOP`, tampoco con actividad 03. Este fork no lee código fuente ni lanza reports. Esos permisos no aportan nada al piloto y sí amplían el alcance si alguien usa el mismo usuario fuera del MCP.
4. `S_TABU_NAM`, actividad **03**, únicamente para los nombres de la allowlist FI/CO. Prefiera `S_TABU_NAM` por tabla a un `S_TABU_DIS` con grupos amplios (`&NC&` u otros que arrastren `USR*`, `PA*` o cuentas bancarias).
5. El mismo rol de visualización FI/CO del apartado OData. Los BAPI de FI/CO devuelven lo que ese rol deja ver.
6. Compruebe con un usuario de prueba, antes de entregar el MCP al equipo de la demo:
   - `read_table` sobre `T001` y `BKPF` responde, o SAP devuelve falta de autorización. No debe devolver otra tabla.
   - `read_table` sobre `LFBK`, `PA0001` y `USR02` lo rechaza el servidor, sin llamada a SAP.
   - El usuario no puede abrir SA38 ni SE38.
   - En el cliente MCP no están `run_report` ni `read_program_source`.

## Gobierno del dato

El servidor MCP se ejecuta en local y las credenciales se quedan en `.env`. Lo que SAP responde entra en el contexto del modelo del cliente (Cursor, Claude Desktop u otro).

Antes de apuntar el piloto a datos reales de un cliente, use un **LLM empresarial aprobado** (contrato, residencia del dato y sin entrenamiento con los prompts) o un **modelo local**. No conecte un sistema con datos de clientes a un chat de consumo público, ni pegue extractos de partidas, proveedores o cuentas en ese chat.

Las credenciales, `SAP_SYSTEM_INFO` y los logs (`logs/*.jsonl`, `dev_rfc.log`) no se suben al repositorio. Si un log ya contiene datos de negocio, se trata como dato del cliente.

## Comprobar el endurecimiento sin SAP

Los tests de `tests/` no inician sesión en SAP:

```bash
python3.12 -m pytest tests
```

Cubren, entre otras cosas, que el conector rechaza `INST_EXECUTE_REPORT` y `RPY_PROGRAM_READ`, que `read_table` / `summarize_table` aceptan `T001` y `BKPF` y rechazan `LFBK`, `PA0001` y `USR02`, que las tools OData de FI/CO leen la sociedad ficticia ES10 del mock local por HTTPS, y que las tools SD/MM reconstruyen el ciclo pedido → entrega → factura y el ciclo compra → entrada → MIRO → stock de esa misma sociedad.
