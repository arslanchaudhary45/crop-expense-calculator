#!/usr/bin/env python3
"""Crop Expense Calculator — web UI (Flask).

Thin routes only: each handler parses and validates its HTTP input,
calls one service function from :mod:`crop_expense_calculator`, then renders a page or
redirects. All rules (validation, ids, sorting, statuses) live in
``crop_expense_calculator.py``; nothing about records is decided here.

Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works exactly as before: python3 crop_expense_calculator.py --help
"""

import os
import sys
from datetime import date

from flask import Flask, flash, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import crop_expense_calculator as service

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Crop Expense Calculator"
APP_TAGLINE = "Cultivation costs per crop, per acre"


def parse_date_field(value: str | None) -> date | None:
    """Parse a ``YYYY-MM-DD`` form value; ``None`` when blank.

    Raises :class:`service.ExpenseError` on a malformed date.
    """
    value = (value or "").strip()
    if not value:
        return None
    return service.parse_date(value)


def parse_number_field(value: str | None, label: str, kind: str = "float") -> float | int | None:
    """Parse a numeric form value; ``None`` when blank."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        return float(value) if kind == "float" else int(value)
    except ValueError:
        raise service.ExpenseError(f"{label} must be a number, got {value!r}.")


@app.context_processor
def inject_globals() -> dict:
    """Make the app name and tagline available to every template."""
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index() -> str:
    """Dashboard: stat cards, forms and tables for every record type."""
    calculations = service.list_calculations()
    cost_items = service.list_cost_items()
    try:
        stats = service.dashboard_stats()
    except service.ExpenseError as exc:
        flash(str(exc), "error")
        stats = {}
    calculations_names = {r['id']: r.get('crop') or str(r['id']) for r in calculations}
    calc_totals = {c["id"]: service.calculation_summary(c["id"]) for c in calculations}
    return render_template("index.html", stats=stats, calculations=calculations, cost_items=cost_items, calculations_names=calculations_names, calc_totals=calc_totals)


@app.route("/add-calculation", methods=["POST"])
def add_calculation() -> str:
    """Add a calculation from the dashboard form, then go back."""
    try:
        crop = request.form.get("crop", "")
        season = request.form.get("season", "")
        area_acres = parse_number_field(request.form.get("area_acres"), "Area (acres)", "float")
        record = service.add_calculation(crop=crop, season=season, area_acres=area_acres)
    except service.ExpenseError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Added calculation [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/delete-calculation/<int:record_id>", methods=["POST"])
def delete_calculation(record_id: int) -> str:
    """Delete a calculation, then go back to the list."""
    try:
        record = service.delete_calculation(record_id)
    except service.ExpenseError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Deleted calculation [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/edit-calculation/<int:record_id>")
def edit_calculation_form(record_id: int) -> str:
    """Show the edit form for one calculation."""
    record = service.get_calculation(record_id)
    if record is None:
        flash(f"No calculation with id {record_id}.", "error")
        return redirect(url_for("index"))
    return render_template("edit_calculation.html", record=record)


@app.route("/edit-calculation/<int:record_id>", methods=["POST"])
def edit_calculation(record_id: int) -> str:
    """Save an edited calculation, then go back to the list."""
    current = service.get_calculation(record_id)
    if current is None:
        flash(f"No calculation with id {record_id}.", "error")
        return redirect(url_for("index"))
    try:
        crop = request.form.get("crop", "")
        season = request.form.get("season", "")
        area_acres = parse_number_field(request.form.get("area_acres"), "Area (acres)", "float")
        record, changed = service.update_calculation(record_id, crop=crop.strip() if crop.strip() != (current.get("crop") or '') else None, season=season if season != current.get("season") else None, area_acres=area_acres if area_acres != current.get("area_acres") else None)
    except service.ExpenseError as exc:
        flash(str(exc), "error")
        return redirect(url_for("edit_calculation_form", record_id=record_id))
    flash(f"Updated calculation [#{record['id']}]: {', '.join(changed)}.", "success")
    return redirect(url_for("index"))


@app.route("/add-cost_item", methods=["POST"])
def add_cost_item() -> str:
    """Add a cost item from the dashboard form, then go back."""
    try:
        calculation_id = parse_number_field(request.form.get("calculation_id"), "Calculation", "int")
        category = request.form.get("category", "")
        description = request.form.get("description", "")
        amount = parse_number_field(request.form.get("amount"), "Amount (PKR)", "float")
        record = service.add_cost_item(calculation_id=calculation_id, category=category, description=description, amount=amount)
    except service.ExpenseError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Added cost item [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/delete-cost_item/<int:record_id>", methods=["POST"])
def delete_cost_item(record_id: int) -> str:
    """Delete a cost item, then go back to the list."""
    try:
        record = service.delete_cost_item(record_id)
    except service.ExpenseError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Deleted cost item [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/edit-cost_item/<int:record_id>")
def edit_cost_item_form(record_id: int) -> str:
    """Show the edit form for one cost item."""
    record = service.get_cost_item(record_id)
    if record is None:
        flash(f"No cost_item with id {record_id}.", "error")
        return redirect(url_for("index"))
    return render_template("edit_cost_item.html", record=record, calculations=service.list_calculations())


@app.route("/edit-cost_item/<int:record_id>", methods=["POST"])
def edit_cost_item(record_id: int) -> str:
    """Save an edited cost item, then go back to the list."""
    current = service.get_cost_item(record_id)
    if current is None:
        flash(f"No cost_item with id {record_id}.", "error")
        return redirect(url_for("index"))
    try:
        calculation_id = parse_number_field(request.form.get("calculation_id"), "Calculation", "int")
        category = request.form.get("category", "")
        description = request.form.get("description", "")
        amount = parse_number_field(request.form.get("amount"), "Amount (PKR)", "float")
        record, changed = service.update_cost_item(record_id, calculation_id=calculation_id if calculation_id != current.get("calculation_id") else None, category=category if category != current.get("category") else None, description=description.strip() if description.strip() != (current.get("description") or '') else None, amount=amount if amount != current.get("amount") else None)
    except service.ExpenseError as exc:
        flash(str(exc), "error")
        return redirect(url_for("edit_cost_item_form", record_id=record_id))
    flash(f"Updated cost item [#{record['id']}]: {', '.join(changed)}.", "success")
    return redirect(url_for("index"))



@app.route("/calculation/<int:record_id>")
def show_calculation(record_id: int) -> str:
    """Detail page: one calculation with its category breakdown."""
    calc = service.get_calculation(record_id)
    if calc is None:
        flash(f"No calculation with id {record_id}.", "error")
        return redirect(url_for("index"))
    try:
        summary = service.calculation_summary(record_id)
    except service.ExpenseError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    items = [i for i in service.list_cost_items()
             if i["calculation_id"] == record_id]
    return render_template("calculation.html", calc=calc, summary=summary,
                           items=items)



if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
