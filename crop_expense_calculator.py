#!/usr/bin/env python3
"""Crop Expense Calculator — Calculate cultivation costs, including seeds, fertilizer, labor, and irrigation.

Architecture
------------
This module is the **service layer**: pure functions that own the data
and the rules (``load_data`` / ``save_data`` plus one add/list/update/
delete set per record type). They raise :class:`ExpenseError` on bad input or a
missing record instead of printing or exiting, so the command-line app
and the Flask web app (``app.py``) can both use them.

The ``cmd_*`` functions at the bottom are the thin command-line
wrappers: they turn parsed arguments into service calls and print the
results. ``app.py`` does the same for HTTP requests.

Records are stored in ``expenses.json`` next to this file. Standard
library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "expenses.json")


class ExpenseError(ValueError):
    """Raised when a crop expense calculator operation is invalid (bad input, missing record)."""


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_data() -> dict:
    """Load the whole store from :data:`DATA_FILE`.

    Returns an empty store when the file does not exist yet, and also
    when it is corrupted (a warning is printed to stderr in that case).
    """
    if not os.path.exists(DATA_FILE):
        return {"calculations": [], "cost_items": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting with an "
                  "empty store.", file=sys.stderr)
            return {"calculations": [], "cost_items": []}
    if not isinstance(data, dict):
        return {"calculations": [], "cost_items": []}
    data.setdefault("calculations", [])
    data.setdefault("cost_items", [])
    return data


def save_data(data: dict) -> None:
    """Persist ``data`` to :data:`DATA_FILE` as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Pure helpers (no I/O)
# ---------------------------------------------------------------------------

def parse_date(value: str, name: str = "date") -> date:
    """Parse a ``YYYY-MM-DD`` string into a :class:`datetime.date`.

    Raises :class:`ExpenseError` on bad input.
    """
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        raise ExpenseError(f"invalid {name} {value!r}: expected YYYY-MM-DD")


def next_id(items: list[dict]) -> int:
    """Return the next free id for ``items``."""
    return max((t["id"] for t in items), default=0) + 1


def find_item(items: list[dict], item_id: int) -> dict | None:
    """Return the record with ``item_id``, or ``None`` when missing."""
    for item in items:
        if item["id"] == item_id:
            return item
    return None


def _req_str(value: object, label: str) -> str:
    """Require a non-blank string; raise :class:`ExpenseError` otherwise."""
    text = str(value or '').strip()
    if not text:
        raise ExpenseError(f"{label} is required.")
    return text


def _opt_str(value: object) -> str | None:
    """Return a stripped string, or ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


def _to_float(value: object, label: str) -> float:
    """Coerce ``value`` to a float >= 0; raise :class:`ExpenseError` otherwise."""
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ExpenseError(f"{label} must be a number, got {value!r}.")
    if number < 0:
        raise ExpenseError(f"{label} cannot be negative.")
    return number


def _to_float_any(value: object, label: str) -> float:
    """Coerce ``value`` to a float (negatives allowed); raise :class:`ExpenseError` otherwise."""
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ExpenseError(f"{label} must be a number, got {value!r}.")


def _to_int(value: object, label: str) -> int:
    """Coerce ``value`` to an int >= 0; raise :class:`ExpenseError` otherwise."""
    try:
        number = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ExpenseError(f"{label} must be a whole number, got {value!r}.")
    if number < 0:
        raise ExpenseError(f"{label} cannot be negative.")
    return number


def _to_date(value: object, label: str = "date") -> date | None:
    """Coerce ``value`` to a date (or ``None`` when blank)."""
    if value is None or str(value).strip() == '':
        return None
    if isinstance(value, date):
        return value
    return parse_date(str(value), label)


# ---------------------------------------------------------------------------
# Calculations
# ---------------------------------------------------------------------------

def add_calculation(crop: str = "", season: str = "", area_acres: float | None = None) -> dict:
    """Create a calculation, persist it and return it.

    Raises :class:`ExpenseError` on invalid input.
    """
    crop = _req_str(crop, "Crop")
    season = str(season or "").strip()
    if season not in ('rabi', 'kharif', 'other'):
        raise ExpenseError(f"Invalid season {season!r}: "
                        f"expected one of rabi, kharif, other.")
    area_acres = _to_float(area_acres, "Area (acres)")
    data = load_data()
    record = {
        "id": next_id(data["calculations"]),
        "crop": crop,
        "season": season,
        "area_acres": area_acres,
        "created": date.today().isoformat(),
    }
    data["calculations"].append(record)
    save_data(data)
    return record


def list_calculations() -> list[dict]:
    """Return all calculations, newest first by id."""
    return sorted(load_data()["calculations"], key=lambda r: r["id"], reverse=True)


def get_calculation(calculation_id: int) -> dict | None:
    """Return the calculation with ``calculation_id``, or ``None``."""
    return find_item(load_data()["calculations"], calculation_id)


def update_calculation(calculation_id: int, crop: str | None = None, season: str | None = None, area_acres: float | None = None) -> tuple[dict, list[str]]:
    """Update a calculation and return ``(record, changed)``.

    Raises :class:`ExpenseError` when the calculation is missing, nothing
    changes, or a value is invalid.
    """
    data = load_data()
    record = find_item(data["calculations"], calculation_id)
    if record is None:
        raise ExpenseError(f"No calculation with id {calculation_id}.")
    changed: list[str] = []
    if crop is not None:
        crop = _req_str(crop, "Crop")
        record["crop"] = crop
        changed.append("Crop")
    if season is not None:
        season = str(season or "").strip()
        if season not in ('rabi', 'kharif', 'other'):
            raise ExpenseError(f"Invalid season {season!r}: "
                            f"expected one of rabi, kharif, other.")
        record["season"] = season
        changed.append("Season")
    if area_acres is not None:
        area_acres = _to_float(area_acres, "Area (acres)")
        record["area_acres"] = area_acres
        changed.append("Area (acres)")
    if not changed:
        raise ExpenseError("Nothing to change — pass at least one field to update.")
    save_data(data)
    return record, changed


def delete_calculation(calculation_id: int) -> dict:
    """Delete a calculation and return it.

    Raises :class:`ExpenseError` when the calculation is missing.
    """
    data = load_data()
    record = find_item(data["calculations"], calculation_id)
    if record is None:
        raise ExpenseError(f"No calculation with id {calculation_id}.")
    data["calculations"].remove(record)
    save_data(data)
    return record


# ---------------------------------------------------------------------------
# Cost items
# ---------------------------------------------------------------------------

def add_cost_item(calculation_id: int | None = None, category: str = "", description: str = "", amount: float | None = None) -> dict:
    """Create a cost_item, persist it and return it.

    Raises :class:`ExpenseError` on invalid input.
    """
    calculation_id = _to_int(calculation_id, "Calculation")
    _data_fk = load_data()
    if find_item(_data_fk["calculations"], calculation_id) is None:
        raise ExpenseError(f"No calculation with id {calculation_id}.")
    category = str(category or "").strip()
    if category not in ('seeds', 'fertilizer', 'labor', 'irrigation', 'machinery', 'other'):
        raise ExpenseError(f"Invalid category {category!r}: "
                        f"expected one of seeds, fertilizer, labor, irrigation, machinery, other.")
    description = _req_str(description, "Description")
    amount = _to_float(amount, "Amount (PKR)")
    data = load_data()
    record = {
        "id": next_id(data["cost_items"]),
        "calculation_id": calculation_id,
        "category": category,
        "description": description,
        "amount": amount,
        "created": date.today().isoformat(),
    }
    data["cost_items"].append(record)
    save_data(data)
    return record


def list_cost_items() -> list[dict]:
    """Return all cost_items, newest first by id."""
    return sorted(load_data()["cost_items"], key=lambda r: r["id"], reverse=True)


def get_cost_item(cost_item_id: int) -> dict | None:
    """Return the cost_item with ``cost_item_id``, or ``None``."""
    return find_item(load_data()["cost_items"], cost_item_id)


def update_cost_item(cost_item_id: int, calculation_id: int | None = None, category: str | None = None, description: str | None = None, amount: float | None = None) -> tuple[dict, list[str]]:
    """Update a cost_item and return ``(record, changed)``.

    Raises :class:`ExpenseError` when the cost_item is missing, nothing
    changes, or a value is invalid.
    """
    data = load_data()
    record = find_item(data["cost_items"], cost_item_id)
    if record is None:
        raise ExpenseError(f"No cost_item with id {cost_item_id}.")
    changed: list[str] = []
    if calculation_id is not None:
        calculation_id = _to_int(calculation_id, "Calculation")
        _data_fk = load_data()
        if find_item(_data_fk["calculations"], calculation_id) is None:
            raise ExpenseError(f"No calculation with id {calculation_id}.")
        record["calculation_id"] = calculation_id
        changed.append("Calculation")
    if category is not None:
        category = str(category or "").strip()
        if category not in ('seeds', 'fertilizer', 'labor', 'irrigation', 'machinery', 'other'):
            raise ExpenseError(f"Invalid category {category!r}: "
                            f"expected one of seeds, fertilizer, labor, irrigation, machinery, other.")
        record["category"] = category
        changed.append("Category")
    if description is not None:
        description = _req_str(description, "Description")
        record["description"] = description
        changed.append("Description")
    if amount is not None:
        amount = _to_float(amount, "Amount (PKR)")
        record["amount"] = amount
        changed.append("Amount (PKR)")
    if not changed:
        raise ExpenseError("Nothing to change — pass at least one field to update.")
    save_data(data)
    return record, changed


def delete_cost_item(cost_item_id: int) -> dict:
    """Delete a cost_item and return it.

    Raises :class:`ExpenseError` when the cost_item is missing.
    """
    data = load_data()
    record = find_item(data["cost_items"], cost_item_id)
    if record is None:
        raise ExpenseError(f"No cost_item with id {cost_item_id}.")
    data["cost_items"].remove(record)
    save_data(data)
    return record



def calculation_summary(calculation_id: int) -> dict:
    """Return the cost breakdown for one calculation.

    Returns ``{"by_category", "total", "per_acre", "items"}``. Raises
    :class:`ExpenseError` when the calculation is missing.
    """
    calc = get_calculation(calculation_id)
    if calc is None:
        raise ExpenseError(f"No calculation with id {calculation_id}.")
    items = [i for i in load_data()["cost_items"]
             if i["calculation_id"] == calculation_id]
    by_category: dict[str, float] = {}
    for item in items:
        by_category[item["category"]] = (
            by_category.get(item["category"], 0.0) + float(item["amount"]))
    total = sum(by_category.values())
    area = float(calc["area_acres"]) or 1.0
    return {"by_category": by_category, "total": total,
            "per_acre": round(total / area, 2), "items": len(items)}


def dashboard_stats() -> dict:
    """Return ``{"calculations", "items", "total_cost", "avg_per_acre"}``."""
    data = load_data()
    total = sum(float(i.get("amount") or 0) for i in data["cost_items"])
    area = sum(float(c.get("area_acres") or 0) for c in data["calculations"])
    return {
        "calculations": len(data["calculations"]),
        "items": len(data["cost_items"]),
        "total_cost": total,
        "avg_per_acre": round(total / area, 2) if area else 0,
    }



# ---------------------------------------------------------------------------
# Command-line wrappers (thin: arguments -> service -> printed output)
# ---------------------------------------------------------------------------

def cmd_add_calculation(args: argparse.Namespace) -> int:
    """Add a calculation from parsed CLI arguments."""
    try:
        record = add_calculation(crop=args.crop, season=args.season, area_acres=args.area_acres)
    except ExpenseError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Added Calculation [#{record['id']}] {record.get('crop') or ''}")
    return 0


def cmd_list_calculations(args: argparse.Namespace) -> int:
    """List calculations from parsed CLI arguments."""
    records = list_calculations()
    if not records:
        print("No calculations found.")
        return 0
    for record in records:
        print(format_calculation(record))
    return 0


def cmd_delete_calculation(args: argparse.Namespace) -> int:
    """Delete a calculation from parsed CLI arguments."""
    try:
        record = delete_calculation(args.id)
    except ExpenseError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Deleted Calculation [#{record['id']}].")
    return 0


def cmd_edit_calculation(args: argparse.Namespace) -> int:
    """Edit a calculation from parsed CLI arguments."""
    try:
        record, changed = update_calculation(args.id, crop=args.crop, season=args.season, area_acres=args.area_acres)
    except ExpenseError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Updated Calculation [#{record['id']}]: {', '.join(changed)}.")
    return 0


def format_calculation(record: dict) -> str:
    """Render one calculation as a line for the command line."""
    return f"[{record['id']}] Crop: {record.get('crop') or '-'} | Season: {record.get('season') or '-'} | Area (acres): {record.get('area_acres') or '-'}"


def cmd_add_cost_item(args: argparse.Namespace) -> int:
    """Add a cost_item from parsed CLI arguments."""
    try:
        record = add_cost_item(calculation_id=args.calculation_id, category=args.category, description=args.description, amount=args.amount)
    except ExpenseError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Added Cost item [#{record['id']}] {record.get('description') or ''}")
    return 0


def cmd_list_cost_items(args: argparse.Namespace) -> int:
    """List cost_items from parsed CLI arguments."""
    records = list_cost_items()
    if not records:
        print("No cost_items found.")
        return 0
    for record in records:
        print(format_cost_item(record))
    return 0


def cmd_delete_cost_item(args: argparse.Namespace) -> int:
    """Delete a cost_item from parsed CLI arguments."""
    try:
        record = delete_cost_item(args.id)
    except ExpenseError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Deleted Cost item [#{record['id']}].")
    return 0


def cmd_edit_cost_item(args: argparse.Namespace) -> int:
    """Edit a cost_item from parsed CLI arguments."""
    try:
        record, changed = update_cost_item(args.id, calculation_id=args.calculation_id, category=args.category, description=args.description, amount=args.amount)
    except ExpenseError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Updated Cost item [#{record['id']}]: {', '.join(changed)}.")
    return 0


def format_cost_item(record: dict) -> str:
    """Render one cost_item as a line for the command line."""
    return f"[{record['id']}] Calculation: {record.get('calculation_id') or '-'} | Category: {record.get('category') or '-'} | Description: {record.get('description') or '-'} | Amount (PKR): {record.get('amount') or '-'}"



def cmd_show(args: argparse.Namespace) -> int:
    """Show the cost breakdown for one calculation."""
    try:
        summary = calculation_summary(args.id)
        calc = get_calculation(args.id)
    except ExpenseError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Calculation [{calc['id']}] {calc['crop']} ({calc['season']}, "
          f"{calc['area_acres']} acres)")
    for category, amount in sorted(summary["by_category"].items()):
        print(f"    {category}: PKR {amount:,.2f}")
    print(f"    Total: PKR {summary['total']:,.2f}")
    print(f"    Cost per acre: PKR {summary['per_acre']:,.2f}")
    return 0



def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="crop_expense_calculator.py",
        description="Crop Expense Calculator — Calculate cultivation costs, including seeds, fertilizer, labor, and irrigation.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add-calculation", help="Add a new calculation.")
    p_add.add_argument("--crop", required=True, help="Crop.")
    p_add.add_argument("--season", choices=['rabi', 'kharif', 'other'], default='rabi', help="Season.")
    p_add.add_argument("--area_acres", type=float, required=True, help="Area (acres).")
    p_add.set_defaults(func=cmd_add_calculation)

    p_list = sub.add_parser("list-calculations", help="List calculations.")
    p_list.set_defaults(func=cmd_list_calculations)

    p_del = sub.add_parser("delete-calculation", help="Delete a calculation.")
    p_del.add_argument("id", type=int, help="Record id.")
    p_del.set_defaults(func=cmd_delete_calculation)

    p_edit = sub.add_parser("edit-calculation", help="Edit a calculation.")
    p_edit.add_argument("id", type=int, help="Record id.")
    p_edit.add_argument("--crop", help="New crop.")
    p_edit.add_argument("--season", choices=['rabi', 'kharif', 'other'], help="New season.")
    p_edit.add_argument("--area_acres", type=float, help="New area (acres).")
    p_edit.set_defaults(func=cmd_edit_calculation)

    p_add = sub.add_parser("add-cost_item", help="Add a new cost item.")
    p_add.add_argument("--calculation_id", type=int, required=True, help="Calculation (id).")
    p_add.add_argument("--category", choices=['seeds', 'fertilizer', 'labor', 'irrigation', 'machinery', 'other'], default='seeds', help="Category.")
    p_add.add_argument("--description", required=True, help="Description.")
    p_add.add_argument("--amount", type=float, required=True, help="Amount (PKR).")
    p_add.set_defaults(func=cmd_add_cost_item)

    p_list = sub.add_parser("list-cost_items", help="List cost_items.")
    p_list.set_defaults(func=cmd_list_cost_items)

    p_del = sub.add_parser("delete-cost_item", help="Delete a cost item.")
    p_del.add_argument("id", type=int, help="Record id.")
    p_del.set_defaults(func=cmd_delete_cost_item)

    p_edit = sub.add_parser("edit-cost_item", help="Edit a cost item.")
    p_edit.add_argument("id", type=int, help="Record id.")
    p_edit.add_argument("--calculation_id", type=int, help="New calculation (id).")
    p_edit.add_argument("--category", choices=['seeds', 'fertilizer', 'labor', 'irrigation', 'machinery', 'other'], help="New category.")
    p_edit.add_argument("--description", help="New description.")
    p_edit.add_argument("--amount", type=float, help="New amount (pkr).")
    p_edit.set_defaults(func=cmd_edit_cost_item)


    p_show = sub.add_parser("show", help="Show the cost breakdown for a calculation.")
    p_show.add_argument("id", type=int, help="Calculation id.")
    p_show.set_defaults(func=cmd_show)


    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
