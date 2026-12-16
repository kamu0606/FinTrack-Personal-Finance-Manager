# FinTrack-Personal-Finance-Manager
Personal Finance Tracker built with Python, CustomTkinter and SQLite

## Setup and tests

Install the application and test dependencies, then run the test suite:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

Tests create their own SQLite databases in pytest temporary directories. The application database is initialized only when `main.py` starts; importing database functions does not create or write `database/finance.db`.

## Monetary storage and migration safety

The current database schema stores transaction amounts, budgets, and savings goals as SQLite `REAL` values. Phase 1 preserves that schema so existing finance databases are not silently converted. New monetary inputs must be finite, positive where required, represent no more than two decimal places, and remain representable to cents when converted to the current storage type. Returned totals are rounded for currency display, but SQLite `REAL` aggregation is still binary floating-point and is not an exact accounting representation.

A future integer-cents migration should be a separately reviewed, versioned migration, not an implicit startup conversion. Before migration, create a recoverable SQLite backup; convert every monetary value only if its decimal value is exactly representable in cents; abort and preserve the original database if any value fails that check; migrate within a transaction; and verify row counts and financial totals before switching the application to the new schema. Existing values with sub-cent precision must be reported for explicit resolution rather than rounded automatically.
