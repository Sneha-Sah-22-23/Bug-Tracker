import pytest
from db import db_connection, init_db, add_defect, list_defects, count_by_cause


@pytest.fixture
def cursor(tmp_path):
    db_path = tmp_path / "test.db"
    with db_connection(db_path) as cur:
        init_db(cur)
        yield cur


def test_add_and_list(cursor):
    add_defect(cursor, "Login bug", "auth", "logic", "high")
    rows = list_defects(cursor)
    assert len(rows) == 1
    assert rows[0][1] == "Login bug"


def test_count_by_cause(cursor):
    add_defect(cursor, "Bug 1", "auth", "logic", "low")
    add_defect(cursor, "Bug 2", "ui", "logic", "medium")
    add_defect(cursor, "Bug 3", "ui", "typo", "low")
    assert count_by_cause(cursor) == [("logic", 2), ("typo", 1)]


def test_empty_db(cursor):
    assert list_defects(cursor) == []