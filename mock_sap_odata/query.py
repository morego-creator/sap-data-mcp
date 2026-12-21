"""The slice of OData query options used by shared/odata.py and the FI/CO tools."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation


class QueryError(ValueError):
    """The request used a query option this mock does not understand."""


_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_TOLWER = re.compile(r"tolower\(([A-Za-z_][A-Za-z0-9_]*)\)", re.IGNORECASE)
_CMP = re.compile(
    r"^(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s+(?P<op>eq|ne|gt|ge|lt|le)\s+(?P<value>.+)$",
    re.IGNORECASE,
)
_FUNC = re.compile(r"^(?P<name>startswith|substringof|contains)\((?P<args>.*)\)$", re.IGNORECASE | re.DOTALL)


def split_outside(text: str, separator: str) -> list[str]:
    """Split on ``separator`` outside quotes and parentheses."""
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    quote = False
    index = 0
    while index < len(text):
        if quote:
            buf.append(text[index])
            if text[index] == "'":
                if index + 1 < len(text) and text[index + 1] == "'":
                    buf.append("'")
                    index += 2
                    continue
                quote = False
            index += 1
            continue
        if text[index] == "'":
            quote = True
            buf.append(text[index])
            index += 1
            continue
        if text[index] == "(":
            depth += 1
        elif text[index] == ")":
            depth = max(0, depth - 1)
        if depth == 0 and text.startswith(separator, index):
            parts.append("".join(buf).strip())
            buf = []
            index += len(separator)
            continue
        buf.append(text[index])
        index += 1
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _literal(raw: str):
    text = raw.strip()
    lowered = text.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    if lowered == "null":
        return None
    dated = re.fullmatch(r"datetime'([^']*)'", text, re.IGNORECASE)
    if dated:
        return dated.group(1)
    quoted = re.fullmatch(r"'((?:[^']|'')*)'", text)
    if quoted:
        return quoted.group(1).replace("''", "'")
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"-?\d+\.\d+", text):
        return Decimal(text)
    raise QueryError(f"Cannot read the OData literal {text[:80]!r}.")


def _number(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, Decimal)):
        return Decimal(value)
    if isinstance(value, float):
        return Decimal(str(value))
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _compare(left, operator: str, right) -> bool:
    operator = operator.lower()
    if operator in {"gt", "ge", "lt", "le"}:
        left_number, right_number = _number(left), _number(right)
        if left_number is not None and right_number is not None:
            left, right = left_number, right_number
        else:
            left, right = "" if left is None else str(left), "" if right is None else str(right)
    if operator == "eq":
        return left == right
    if operator == "ne":
        return left != right
    if operator == "gt":
        return left > right
    if operator == "ge":
        return left >= right
    if operator == "lt":
        return left < right
    if operator == "le":
        return left <= right
    raise QueryError(f"Unsupported operator {operator}.")


def _field_text(row: dict, expression: str, *, lower: bool = False) -> str:
    expression = expression.strip()
    wrapped = _TOLWER.fullmatch(expression)
    if wrapped:
        return str(row.get(wrapped.group(1), "") or "").lower()
    if _IDENT.fullmatch(expression):
        value = row.get(expression, "")
        text = "" if value is None else str(value)
        return text.lower() if lower else text
    raise QueryError(f"Cannot read the field expression {expression[:80]!r}.")


def _atom(row: dict, text: str) -> bool:
    text = text.strip()
    if text.startswith("(") and text.endswith(")"):
        return matches(row, text[1:-1].strip())
    comparison = _CMP.fullmatch(text)
    if comparison:
        return _compare(row.get(comparison["field"]), comparison["op"], _literal(comparison["value"]))
    function = _FUNC.fullmatch(text)
    if not function:
        raise QueryError(f"Cannot read the filter {text[:120]!r}.")
    name = function["name"].lower()
    args = split_outside(function["args"], ",")
    if name == "startswith" and len(args) == 2:
        return _field_text(row, args[0]).startswith(str(_literal(args[1])))
    if name == "substringof" and len(args) == 2:
        return str(_literal(args[0])) in _field_text(row, args[1])
    if name == "contains" and len(args) == 2:
        return str(_literal(args[1])) in _field_text(row, args[0])
    raise QueryError(f"Cannot read the function {text[:120]!r}.")


def matches(row: dict, expression: str) -> bool:
    expression = expression.strip()
    if not expression:
        return True
    return any(
        all(_atom(row, part) for part in split_outside(clause, " and "))
        for clause in split_outside(expression, " or ")
    )


def _order(rows: list[dict], orderby: str) -> list[dict]:
    ordered = list(rows)
    keys = []
    for piece in orderby.split(","):
        piece = piece.strip()
        if not piece:
            continue
        name, _, direction = piece.partition(" ")
        direction = direction.strip().lower() or "asc"
        if direction not in {"asc", "desc"} or not _IDENT.fullmatch(name):
            raise QueryError(f"Cannot read $orderby value {piece[:80]!r}.")
        keys.append((name, direction == "desc"))
    for name, reverse in reversed(keys):
        ordered.sort(key=lambda row: "" if row.get(name) is None else str(row.get(name)), reverse=reverse)
    return ordered


def _select(row: dict, select: str) -> dict:
    fields = [part.strip() for part in select.split(",") if part.strip()]
    if not fields or "*" in fields:
        return dict(row)
    unknown = [field for field in fields if not _IDENT.fullmatch(field)]
    if unknown:
        raise QueryError(f"Cannot read $select field {unknown[0][:40]!r}.")
    return {field: row[field] for field in fields if field in row}


def apply_query(rows: list[dict], params: dict[str, str]) -> tuple[list[dict], int]:
    """Return the requested page and the count before paging."""
    selected = [row for row in rows if matches(row, params.get("$filter", ""))]
    if "$orderby" in params:
        selected = _order(selected, params["$orderby"])
    total = len(selected)
    if "$skip" in params:
        skip = int(params["$skip"]) if params["$skip"].isdigit() else -1
        if skip < 0:
            raise QueryError("$skip must be a non-negative integer.")
        selected = selected[skip:]
    if "$top" in params:
        top = int(params["$top"]) if params["$top"].isdigit() else -1
        if top < 0:
            raise QueryError("$top must be a non-negative integer.")
        selected = selected[:top]
    if "$select" in params:
        selected = [_select(row, params["$select"]) for row in selected]
    return selected, total
