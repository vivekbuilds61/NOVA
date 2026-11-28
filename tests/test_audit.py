import sqlite3
import pytest

from nova.infrastructure.audit import AuditRepository


@pytest.fixture
def audit(tmp_path):
    database_path = tmp_path / "test_audit.sqlite3"
    return AuditRepository(str(database_path))


def test_recent_returns_empty_list_when_no_records_exist(audit):
    assert audit.recent() == []


@pytest.mark.parametrize("limit", [0, -1, -100])
def test_recent_rejects_non_positive_limits(audit, limit):
    with pytest.raises(ValueError):
        audit.recent(limit)


@pytest.mark.parametrize("limit", ["invalid", None, 1.5, True])
def test_recent_rejects_invalid_limit_types(audit, limit):
    with pytest.raises((TypeError, ValueError)):
        audit.recent(limit)


def test_recent_rejects_limit_above_maximum(audit):
    with pytest.raises(ValueError):
        audit.recent(101)

def create_audit_record(audit, command_id, request_id):
    return audit.record(
        command_id=command_id,
        request_id=request_id,
        command_text="Test command",
        provider="mock",
        status="planned",
        plan={"objective": "Test objective"},
        policy_reasons=[],
    )


def test_duplicate_command_id_is_rejected(audit):
    create_audit_record(audit, "cmd-001", "req-001")

    with pytest.raises(sqlite3.IntegrityError):
        create_audit_record(audit, "cmd-001", "req-002")

    assert len(audit.recent()) == 1


def test_recent_returns_records_newest_first(audit):
    create_audit_record(audit, "cmd-001", "req-001")
    create_audit_record(audit, "cmd-002", "req-002")
    create_audit_record(audit, "cmd-003", "req-003")

    records = audit.recent(limit=3)

    assert [record["command_id"] for record in records] == [
        "cmd-003",
        "cmd-002",
        "cmd-001",
    ]


def test_failed_insert_does_not_create_partial_record(audit):
    create_audit_record(audit, "cmd-001", "req-001")

    with pytest.raises(Exception):
        create_audit_record(audit, "cmd-001", "req-002")

    records = audit.recent()

    assert len(records) == 1
    assert records[0]["request_id"] == "req-001"
