"""Local fictitious S/4HANA FI/CO, SD and MM OData server for laptop demos.

The process listens on https://127.0.0.1 only. It does not change how
``shared.odata`` verifies certificates of any other host.
"""

MOCK_USERNAME = "DEMO"
MOCK_PASSWORD = "iberia-demo"
MOCK_CLIENT = "100"
MOCK_LANGUAGE = "ES"
DEFAULT_PORT = 8443
DEFAULT_HOST = "127.0.0.1"
