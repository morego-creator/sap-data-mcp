"""FI/CO table allowlist for ``read_table`` and ``summarize_table``.

``DEFAULT_ALLOWED_TABLES`` is the pilot set. A gitignored local file may add
table names. Anything in the blocked set (password hashes and stored secrets)
is removed from the effective allowlist and cannot be restored by that file.

``list_table_fields`` does not use this allowlist. It still refuses the
blocked set.
"""

from __future__ import annotations

import os
import re
from pathlib import Path


_NAME = re.compile(r"[A-Z/][A-Z0-9_/]{0,29}")
_LOCAL_FILENAME = "allowed_tables.local"

# Grouped so a reviewer can see what the pilot may read.
COMPANY_AND_GL = frozenset({"T001", "SKA1", "SKB1", "SKAT"})
COST_AND_PROFIT_CENTERS = frozenset({"CSKS", "CSKT", "CEPC", "CEPCT"})
INTERNAL_ORDERS = frozenset({"AUFK"})
FI_DOCUMENTS = frozenset({"BKPF", "BSEG", "ACDOCA"})
ASSETS = frozenset({"ANLA", "ANLB", "ANLC"})
# Bank master (bank key, name, country). Not vendor/customer/BP bank accounts.
BANK_MASTER = frozenset({"BNKA"})
COUNTRY_TAX_AND_PAYMENT_TERMS = frozenset({"T005", "T007A", "T007S", "T052", "T052U"})
PURCHASING_AND_INVOICE = frozenset({"EKKO", "EKPO", "RBKP", "RSEG"})
# General and company-code data. Bank-detail tables (LFBK, KNBK, BUT0BK) are absent.
BUSINESS_PARTNERS = frozenset({"BUT000", "LFA1", "LFB1", "KNA1", "KNB1"})
IDOC_STATUS = frozenset({"EDIDC", "EDIDS"})

DEFAULT_ALLOWED_TABLES = frozenset().union(
    COMPANY_AND_GL,
    COST_AND_PROFIT_CENTERS,
    INTERNAL_ORDERS,
    FI_DOCUMENTS,
    ASSETS,
    BANK_MASTER,
    COUNTRY_TAX_AND_PAYMENT_TERMS,
    PURCHASING_AND_INVOICE,
    BUSINESS_PARTNERS,
    IDOC_STATUS,
)

# Names kept out of the default set on purpose. This is not a second denylist:
# row reads are refused because the name is absent above. HR (PA*) and user
# (USR*) tables are excluded the same way; USR02 is also in the blocked set.
EXCLUDED_FROM_DEFAULT = frozenset({"LFBK", "KNBK", "BUT0BK", "PA0001", "USR02"})


def config_dir() -> Path:
    """Return ``private_cloud/rfc/config``."""
    return Path(__file__).resolve().parents[2] / "config"


def local_override_path() -> Path:
    """Path of the optional extra-table file.

    ``SAP_TABLE_ALLOWLIST_FILE`` overrides the default location
    ``config/allowed_tables.local`` when it is set to a non-empty path.
    """
    configured = os.environ.get("SAP_TABLE_ALLOWLIST_FILE", "").strip()
    if configured:
        return Path(configured)
    return config_dir() / _LOCAL_FILENAME


def parse_allowlist_text(text: str) -> frozenset[str]:
    """Parse ``#`` comments and one table name per line. Raise ``ValueError`` on a bad name."""
    names: list[str] = []
    for line_number, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip().upper()
        if not line:
            continue
        if not _NAME.fullmatch(line):
            raise ValueError(
                f"Invalid table name in the allowlist override at line {line_number}: {line[:40]}"
            )
        names.append(line)
    return frozenset(names)


def load_local_extra(path: Path | None = None) -> frozenset[str]:
    """Return extra table names from the local file. A missing file adds nothing."""
    file = local_override_path() if path is None else path
    if not file.is_file():
        return frozenset()
    return parse_allowlist_text(file.read_text(encoding="utf-8"))


def effective_allowed_tables(
    blocked: frozenset[str],
    extra: frozenset[str] | None = None,
) -> frozenset[str]:
    """Return ``DEFAULT_ALLOWED_TABLES`` plus local extras, minus every blocked name.

    ``blocked`` always wins. A name listed in the default set or in the local
    file is still absent from the result when it is blocked. Pass ``extra`` to
    skip reading the local file (an empty set means "no additions").
    """
    added = load_local_extra() if extra is None else extra
    return frozenset(name for name in (DEFAULT_ALLOWED_TABLES | added) if name not in blocked)
