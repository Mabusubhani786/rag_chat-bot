"""Check the small account schema and additive Appwrite migration."""

import json

import httpx
import pytest

from app.migrations.schema import MANIFEST, Manifest, SchemaError, Table, main, sync_table

ROOT = "/tablesdb/qivo/tables"


def tables() -> dict[str, Table]:
    manifest = Manifest.model_validate_json(MANIFEST.read_bytes())
    return {table.id: table for table in manifest.application}


def test_manifest_contains_profile_and_non_secret_session_metadata() -> None:
    schema = tables()
    shared = {"uuid", "created_date", "updated_time", "created_by", "updated_by"}
    assert len(schema) == 15
    assert {column.key for column in schema["account"].columns} == {
        "account_name",
        "email",
        "first_name",
        "last_name",
        "email_verified_at",
        "consent_version",
        "consented_at",
        "status",
    } | shared
    assert {column.key for column in schema["account_jwt_auth"].columns} == {
        "account_id",
        "appwrite_session_id",
        "jwt_issued_at",
        "jwt_expires_at",
        "last_activity_at",
        "reauthenticated_at",
        "revoked_at",
    } | shared
    assert [table.id for table in schema.values() if table.row_security] == ["notification_signal"]
    assert all(
        not column.required
        for table_id in ("account", "account_jwt_auth")
        for column in schema[table_id].columns
        if column.key in {"consent_version", "consented_at", "last_activity_at", "reauthenticated_at"}
    )


def test_chatbot_plan_selects_approved_tables(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.argv", ["schema", "plan", "--chatbot"])
    assert main() == 0
    heading, *entries = capsys.readouterr().out.splitlines()
    assert heading == "Qivo schema v4: 14 tables"
    assert {entry.split(":", 1)[0] for entry in entries} == tables().keys() - {"governance_record"}


def test_all_tables_share_uuid_timestamps_and_system_actor_columns() -> None:
    manifest = Manifest.model_validate_json(MANIFEST.read_bytes())
    assert [table.id for table in manifest.control] == ["control_record"]
    assert [table.id for table in manifest.application + manifest.control if table.row_security] == [
        "notification_signal"
    ]
    for table in manifest.application + manifest.control:
        assert table.permissions == []
        columns = {column.key: column for column in table.columns}
        assert columns["uuid"].required and columns["uuid"].size == 36
        assert any(index.type == "unique" and index.columns == ["uuid"] for index in table.indexes)
        for key in ("created_by", "updated_by"):
            assert columns[key].type == "varchar"
            assert columns[key].default == "system"
            assert not columns[key].required
        for key in ("created_date", "updated_time"):
            assert columns[key].type == "datetime"
            assert columns[key].required
        assert not {"id", "updated_date", "$createdAt", "$updatedAt"} & columns.keys()
        assert len(columns) == len(table.columns)
        for index in table.indexes:
            assert set(index.columns) <= columns.keys()


def test_create_once_and_recheck_without_writes() -> None:
    table = tables()["account"]
    remote: dict[str, object] = {}
    calls: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request.method)
        if request.method == "GET":
            return httpx.Response(200, json=remote) if remote else httpx.Response(404)
        assert request.method == "POST"
        assert request.url.path == ROOT
        payload = json.loads(request.content)
        assert payload["tableId"] == "account"
        assert payload["permissions"] == []
        assert payload["rowSecurity"] is False
        remote.update(
            {
                "$id": table.id,
                "$permissions": [],
                "rowSecurity": False,
                "enabled": True,
                "columns": [column | {"status": "available"} for column in payload["columns"]],
                "indexes": [
                    {"key": index["key"], "type": index["type"], "columns": index["attributes"], "status": "available"}
                    for index in payload["indexes"]
                ],
            }
        )
        return httpx.Response(201, json=remote)

    with httpx.Client(base_url="https://test.invalid", transport=httpx.MockTransport(handle)) as client:
        assert not sync_table(client, ROOT, table, apply=False)
        assert sync_table(client, ROOT, table, apply=True)
        assert sync_table(client, ROOT, table, apply=True)
        assert sync_table(client, ROOT, table, apply=False)
    assert calls.count("POST") == 1


def test_drift_blocks_edits_to_permissions() -> None:
    table = tables()["account"]

    def handle(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        return httpx.Response(
            200,
            json={
                "$id": table.id,
                "$permissions": ['read("any")'],
                "rowSecurity": False,
                "enabled": True,
                "columns": [],
                "indexes": [],
            },
        )

    with (
        httpx.Client(base_url="https://test.invalid", transport=httpx.MockTransport(handle)) as client,
        pytest.raises(SchemaError, match="permissions"),
    ):
        sync_table(client, ROOT, table, apply=True)


def test_resume_adds_missing_index_without_recreating_table() -> None:
    table = tables()["account_jwt_auth"]
    remote_indexes = [index.model_dump() | {"status": "available"} for index in table.indexes[1:]]
    index = table.indexes[0]

    def handle(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            assert request.url.path == f"{ROOT}/{table.id}/indexes"
            assert json.loads(request.content)["columns"] == ["appwrite_session_id"]
            remote_indexes.append(index.model_dump() | {"status": "available"})
            return httpx.Response(201, json=remote_indexes[-1])
        return httpx.Response(
            200,
            json={
                "$id": table.id,
                "$permissions": [],
                "rowSecurity": False,
                "enabled": True,
                "columns": [column.model_dump(exclude_none=True) | {"status": "available"} for column in table.columns],
                "indexes": remote_indexes,
            },
        )

    with httpx.Client(base_url="https://test.invalid", transport=httpx.MockTransport(handle)) as client:
        assert sync_table(client, ROOT, table, apply=True)
        assert sync_table(client, ROOT, table, apply=True)
    assert len(remote_indexes) == len(table.indexes)


def test_required_uuid_does_not_mutate_populated_tables_without_backfill() -> None:
    table = tables()["account"]
    missing = {"uuid", "created_by", "updated_by"}

    def handle(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        if request.url.path.endswith("/rows"):
            return httpx.Response(200, json={"rows": [{"$id": "existing-account"}]})
        return httpx.Response(
            200,
            json={
                "$id": table.id,
                "$permissions": [],
                "rowSecurity": False,
                "enabled": True,
                "columns": [
                    column.model_dump(exclude_none=True) | {"status": "available"}
                    for column in table.columns
                    if column.key not in missing
                ],
                "indexes": [table.indexes[0].model_dump() | {"status": "available"}],
            },
        )

    with (
        httpx.Client(base_url="https://test.invalid", transport=httpx.MockTransport(handle)) as client,
        pytest.raises(SchemaError, match="staged backfill"),
    ):
        sync_table(client, ROOT, table, apply=True)
