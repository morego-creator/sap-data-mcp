"""Service paths the private-cloud OData client is allowed to call."""

from __future__ import annotations

from shared.odata import COMMON_V4, V2_SERVICES


def build_catalog() -> dict[str, dict]:
    """Map each technical service name to its OData version and entity sets.

    Several logical tools share one technical service (for example
    ``API_BUSINESS_PARTNER``). The entity list is the union, so
    ``$metadata`` satisfies every tool that uses that service.
    """
    catalog: dict[str, dict] = {}

    def add(mapping: dict, version: str) -> None:
        for spec in mapping.values():
            technical = spec[0]
            entry = catalog.setdefault(technical, {"version": version, "entities": set()})
            if entry["version"] != version:
                raise RuntimeError(f"{technical} is mapped as both V2 and V4.")
            entry["entities"].update(spec[1:])

    add(V2_SERVICES, "v2")
    add(COMMON_V4, "v4")
    add({"mdg_my_change_request": ("MDG_MYCR_SRV", "ChangeRequests")}, "v2")
    return catalog


def match_service(path: str, catalog: dict[str, dict]) -> tuple[str, str, str] | None:
    """Return ``(version, technical_name, entity)`` for a request path."""
    prefixes = (("/sap/opu/odata4/sap/", "v4"), ("/sap/opu/odata/sap/", "v2"))
    for prefix, version in prefixes:
        if not path.startswith(prefix):
            continue
        rest = path[len(prefix):].strip("/")
        for technical in sorted(catalog, key=len, reverse=True):
            if catalog[technical]["version"] != version:
                continue
            if rest == technical:
                return version, technical, ""
            marker = technical + "/"
            if rest.startswith(marker):
                return version, technical, rest[len(marker):]
        return None
    return None
