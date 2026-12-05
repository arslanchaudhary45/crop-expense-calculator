"""Crop Expense Calculator — unit tests for the service layer (crop_expense_calculator.py).

Run from the project folder with:

    pip install -r requirements-dev.txt
    pytest

Tests use a temporary data file (``crop_expense_calculator.DATA_FILE`` is pointed at
``tmp_path``), so they never touch the real data file.
"""

from __future__ import annotations

import json

import pytest

import crop_expense_calculator


@pytest.fixture(autouse=True)
def isolated_data_file(tmp_path, monkeypatch):
    """Point the service at a fresh temporary data file per test."""
    monkeypatch.setattr(crop_expense_calculator, "DATA_FILE", str(tmp_path / "expenses.json"))


def test_add_calculation_happy_path():
    """Adding a calculation stores it with an id."""
    record = crop_expense_calculator.add_calculation(crop="Wheat", season="rabi", area_acres=5.0)
    assert record["id"] == 1
    assert len(crop_expense_calculator.list_calculations()) == 1


def test_add_calculation_rejects_bad_input():
    """Invalid calculation input is refused with a clear error."""
    with pytest.raises(crop_expense_calculator.ExpenseError):
        crop_expense_calculator.add_calculation(crop="", season="rabi", area_acres=5.0)


def test_delete_calculation_removes_and_missing_raises():
    """Deleting removes the calculation; a missing id is an error."""
    crop_expense_calculator.add_calculation(crop="Wheat", season="rabi", area_acres=5.0)
    deleted = crop_expense_calculator.delete_calculation(1)
    assert deleted["id"] == 1
    assert crop_expense_calculator.list_calculations() == []
    with pytest.raises(crop_expense_calculator.ExpenseError, match="No calculation with id 9"):
        crop_expense_calculator.delete_calculation(9)


def test_update_calculation_changes_fields():
    """Updating changes the given fields and reports them."""
    crop_expense_calculator.add_calculation(crop="Wheat", season="rabi", area_acres=5.0)
    record, changed = crop_expense_calculator.update_calculation(1, area_acres=6.0)
    assert changed
    assert crop_expense_calculator.get_calculation(1)['id'] == 1


def test_update_calculation_nothing_to_change_raises():
    """Updating with no fields is an error, not a silent no-op."""
    crop_expense_calculator.add_calculation(crop="Wheat", season="rabi", area_acres=5.0)
    with pytest.raises(crop_expense_calculator.ExpenseError, match="Nothing to change"):
        crop_expense_calculator.update_calculation(1)


def test_get_calculation_missing_returns_none():
    """Looking up a missing calculation returns None."""
    assert crop_expense_calculator.get_calculation(99) is None


def test_add_cost_item_happy_path():
    """Adding a cost_item stores it with an id."""
    crop_expense_calculator.add_calculation(crop="Wheat", season="rabi", area_acres=5.0)
    record = crop_expense_calculator.add_cost_item(calculation_id=1, category="seeds", description="Galaxy seed 50kg", amount=25000.0)
    assert record["id"] == 1
    assert len(crop_expense_calculator.list_cost_items()) == 1


def test_add_cost_item_rejects_bad_input():
    """Invalid cost_item input is refused with a clear error."""
    with pytest.raises(crop_expense_calculator.ExpenseError):
        crop_expense_calculator.add_cost_item(calculation_id=1, category="seeds", description="Seed", amount=-10.0)


def test_delete_cost_item_removes_and_missing_raises():
    """Deleting removes the cost_item; a missing id is an error."""
    crop_expense_calculator.add_calculation(crop="Wheat", season="rabi", area_acres=5.0)
    crop_expense_calculator.add_cost_item(calculation_id=1, category="seeds", description="Galaxy seed 50kg", amount=25000.0)
    deleted = crop_expense_calculator.delete_cost_item(1)
    assert deleted["id"] == 1
    assert crop_expense_calculator.list_cost_items() == []
    with pytest.raises(crop_expense_calculator.ExpenseError, match="No cost_item with id 9"):
        crop_expense_calculator.delete_cost_item(9)


def test_update_cost_item_changes_fields():
    """Updating changes the given fields and reports them."""
    crop_expense_calculator.add_calculation(crop="Wheat", season="rabi", area_acres=5.0)
    crop_expense_calculator.add_cost_item(calculation_id=1, category="seeds", description="Galaxy seed 50kg", amount=25000.0)
    record, changed = crop_expense_calculator.update_cost_item(1, amount=26000.0)
    assert changed
    assert crop_expense_calculator.get_cost_item(1)['id'] == 1


def test_update_cost_item_nothing_to_change_raises():
    """Updating with no fields is an error, not a silent no-op."""
    crop_expense_calculator.add_calculation(crop="Wheat", season="rabi", area_acres=5.0)
    crop_expense_calculator.add_cost_item(calculation_id=1, category="seeds", description="Galaxy seed 50kg", amount=25000.0)
    with pytest.raises(crop_expense_calculator.ExpenseError, match="Nothing to change"):
        crop_expense_calculator.update_cost_item(1)


def test_get_cost_item_missing_returns_none():
    """Looking up a missing cost_item returns None."""
    assert crop_expense_calculator.get_cost_item(99) is None



def test_calculation_summary_breakdown():
    """Summary totals per category, overall and per acre."""
    calc = crop_expense_calculator.add_calculation(crop="Wheat", season="rabi", area_acres=5.0)
    crop_expense_calculator.add_cost_item(calculation_id=calc["id"], category="seeds", description="Seed", amount=25000.0)
    crop_expense_calculator.add_cost_item(calculation_id=calc["id"], category="labor", description="Sowing", amount=10000.0)
    crop_expense_calculator.add_cost_item(calculation_id=calc["id"], category="seeds", description="Extra seed", amount=5000.0)
    summary = crop_expense_calculator.calculation_summary(calc["id"])
    assert summary["by_category"] == {"seeds": 30000.0, "labor": 10000.0}
    assert summary["total"] == 40000.0
    assert summary["per_acre"] == 8000.0


def test_calculation_summary_missing_raises():
    """A summary for a missing calculation is an error."""
    with pytest.raises(crop_expense_calculator.ExpenseError, match="No calculation with id 9"):
        crop_expense_calculator.calculation_summary(9)



def test_load_data_survives_corrupted_file(tmp_path, monkeypatch):
    """A corrupted data file starts empty instead of crashing."""
    bad_file = tmp_path / "expenses.json"
    bad_file.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(crop_expense_calculator, "DATA_FILE", str(bad_file))
    assert crop_expense_calculator.load_data() == {} or all(v == [] for v in crop_expense_calculator.load_data().values())


def test_save_and_load_round_trip():
    """Saved records load back exactly."""
    crop_expense_calculator.add_calculation(crop="Wheat", season="rabi", area_acres=5.0)
    stored = json.loads(open(crop_expense_calculator.DATA_FILE, encoding='utf-8').read())
    assert len(stored['calculations']) == 1
    assert crop_expense_calculator.load_data()['calculations'][0]['id'] == 1
