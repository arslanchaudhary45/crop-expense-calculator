# Crop Expense Calculator

Calculate cultivation costs, including seeds, fertilizer, labor, and irrigation. Data is stored in `expenses.json` next to the code.
Use it from the command line or from the web app below.

## Web app

```bash
cd crop-expense-calculator
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. The web app has the same
features as the command line: add, list, edit and delete every record type,
plus the dashboard statistics. Set the `PORT` environment variable to run
on a different port.

## Setup

```bash
cd crop-expense-calculator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Requirements

- Python 3.12+
- Flask (for the web app only; see `requirements.txt`)

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests in `tests/` cover the service layer in `crop_expense_calculator.py`: adding,
editing and deleting records, validation errors and corrupted data files.

## Architecture

- `crop_expense_calculator.py` — the service layer: record rules, validation and storage
  (typed functions, `ExpenseError` on bad input). The `cmd_*` functions
  at the bottom are thin command-line wrappers around it.
- `app.py` — the Flask web UI: thin routes that validate HTTP input
  and call the service. No record rules live in the routes.
- `templates/` + `static/` — the web pages and the shared design
  system (same layout, colors and components as the other projects).
- `expenses.json` — the data file (created on first use; shipped with
  a small set of clearly-marked demo records).

## Command line

```bash
cd crop-expense-calculator
python3 crop_expense_calculator.py --help
```

## Commands

### Calculations

```bash
python3 crop_expense_calculator.py add-calculation --crop <crop> --season <season> --area_acres <area_acres>
python3 crop_expense_calculator.py list-calculations
python3 crop_expense_calculator.py edit-calculation 1 --crop <new value>
python3 crop_expense_calculator.py delete-calculation 1
```

### Cost items

```bash
python3 crop_expense_calculator.py add-cost_item --calculation_id <calculation_id> --category <category> --description <description> --amount <amount>
python3 crop_expense_calculator.py list-cost_items
python3 crop_expense_calculator.py edit-cost_item 1 --calculation_id <new value>
python3 crop_expense_calculator.py delete-cost_item 1
```

### Show a cost breakdown

```bash
python3 crop_expense_calculator.py show 1
```

Prints the per-category totals, the overall total and the cost per acre.
The same breakdown is shown on the calculation's detail page in the web app.


## Data

Records are saved in `expenses.json` in this folder.
