"""Additional checks for Telegram Rich HTML maps and table grids."""
from decimal import Decimal
import re
from xml.etree import ElementTree as ET

MAX_COLUMNS = 20


def check_map(attrs):
    """Check exact decimal bounds without rounding a coordinate at the boundary."""
    if not isinstance(attrs, dict):
        raise ValueError("expected tg-map attributes")
    unknown = attrs.keys() - {"lat", "long", "zoom"}
    if unknown:
        raise ValueError(f"unknown map attribute {next(iter(unknown))!r}")
    for key, bound in (("lat", 90), ("long", 180)):
        raw = attrs.get(key)
        if (not isinstance(raw, str) or len(raw) > 64
                or not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)", raw)
                or not -bound <= Decimal(raw) <= bound):
            raise ValueError(f"tg-map {key} must be a decimal between {-bound} and {bound}")
    zoom = attrs.get("zoom", "0")
    if (not isinstance(zoom, str) or len(zoom) > 64
            or not re.fullmatch(r"[+-]?[0-9]+", zoom) or not 0 <= int(zoom) <= 24):
        raise ValueError("tg-map zoom must be an integer from 0 to 24")


def _alignment(element, row):
    if element.get("align", "left") not in ("left", "center", "right"):
        raise ValueError(f"invalid horizontal alignment in row {row}")
    if element.get("valign", "top") not in ("top", "middle", "bottom"):
        raise ValueError(f"invalid vertical alignment in row {row}")


def _span(cell, name):
    raw = cell.get(name, "1")
    if not re.fullmatch(r"[0-9]{1,9}", raw) or not int(raw):
        raise ValueError(f"{name} must be a positive integer")
    return int(raw)


def check_table(table):
    """Track the first free row of each column, including carried rowspans."""
    if not isinstance(table, ET.Element) or table.tag != "table":
        raise ValueError("expected table")
    rows = list(table)
    if rows and rows[0].tag == "caption":
        rows.pop(0)
    if not rows:
        raise ValueError("table needs rows")
    free = [0] * MAX_COLUMNS
    for i, row in enumerate(rows):
        if row.tag != "tr" or not len(row):
            raise ValueError("expected nonempty rows after one optional caption")
        _alignment(row, i + 1)
        col = 0
        for cell in row:
            if cell.tag not in ("td", "th"):
                raise ValueError(f"invalid cell in row {i + 1}")
            _alignment(cell, i + 1)
            while col < MAX_COLUMNS and free[col] > i:
                col += 1
            end = col + _span(cell, "colspan")
            bottom = i + _span(cell, "rowspan")
            if end > MAX_COLUMNS:
                raise ValueError(f"row {i + 1} exceeds {MAX_COLUMNS} columns")
            if bottom > len(rows):
                raise ValueError(f"rowspan in row {i + 1} extends beyond table")
            if any(n > i for n in free[col:end]):
                raise ValueError(f"overlapping cells in row {i + 1}")
            free[col:end] = [bottom] * (end - col)
            col = end
