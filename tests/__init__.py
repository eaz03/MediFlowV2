"""
Project-level safety-net tests (R12).

Run with:  uv run python manage.py test tests

Everything here uses fictional patients generated in memory (tests/fixtures/).
Tests run against a temporary database and a temporary media folder, so the
real db.sqlite3 and media/ are never touched.
"""
