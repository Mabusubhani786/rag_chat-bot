"""Apply or verify the additive Qivo TablesDB schema."""

import argparse
import sys
from pathlib import Path
from time import monotonic, sleep
from typing import Any, Literal

import httpx
from pydantic import BaseModel, SecretStr, ValidationError

from app.core.config import AppwriteDatabaseId, AppwriteEndpoint, Settings

type Metadata = dict[str, Any]

MANIFEST = Path(__file__).with_name("schema_v4.json")
DDL_TIMEOUT = 120.0


class SchemaError(RuntimeError):
    """An actionable migration error without vendor bodies or credentials."""


class Column(BaseModel, extra="forbid"):
    key: str
    type: Literal["varchar", "text", "mediumtext", "integer", "bigint", "boolean", "datetime", "enum"]
    required: bool
    size: int | None = None
    elements: list[str] | None = None
    array: bool = False
    default: str | None = None

    def matches(self, actual: Metadata) -> bool:
        expected_kind = self.type
        kind = actual.get("type")
        # Some Cloud metadata versions expose the underlying type and its format separately.
        if kind == "string" and actual.get("format") in {"enum", "varchar", "text", "mediumtext"}:
            kind = actual["format"]
        return (
            kind == expected_kind
            and actual.get("required") is self.required
            and actual.get("array", False) is self.array
            and actual.get("default") == self.default
            and actual.get("encrypt", False) is False
            and (self.size is None or actual.get("size") == self.size)
            and (self.elements is None or actual.get("elements") == self.elements)
        )


class Index(BaseModel, extra="forbid"):
    key: str
    type: Literal["key", "unique", "fulltext"]
    columns: list[str]

    def matches(self, actual: Metadata) -> bool:
        return (
            actual.get("type") == self.type
            and actual.get("columns") == self.columns
            and actual.get("orders", []) in ([], ["ASC"] * len(self.columns))
            and all(length is None or length == 0 for length in (actual.get("lengths") or []))
        )


class Table(BaseModel, extra="forbid"):
    id: str
    permissions: list[str]
    row_security: bool
    columns: list[Column]
    indexes: list[Index]


class Manifest(BaseModel, extra="forbid"):
    version: Literal[4]
    application: list[Table]
    control: list[Table]


class MigrationSettings(Settings):
    appwrite_migration_api_key: SecretStr = SecretStr("")
    appwrite_ctrl_endpoint: AppwriteEndpoint = ""
    appwrite_ctrl_project_id: str = ""
    appwrite_ctrl_database_id: AppwriteDatabaseId = ""
    appwrite_ctrl_migration_api_key: SecretStr = SecretStr("")

    def connection(self, *, control: bool = False) -> tuple[str, str, str, str]:
        app_key = self.appwrite_migration_api_key.get_secret_value() or self.appwrite_api_key.get_secret_value()
        application = (
            self.appwrite_endpoint,
            self.appwrite_project_id,
            self.appwrite_database_id,
            app_key,
        )
        if not control:
            endpoint, project, database, key = application
        else:
            endpoint = self.appwrite_ctrl_endpoint
            project = self.appwrite_ctrl_project_id
            database = self.appwrite_ctrl_database_id
            key = self.appwrite_ctrl_migration_api_key.get_secret_value()
            if not self.appwrite_project_id:
                raise SchemaError("Configure APPWRITE_PROJECT_ID to verify the control project is separate")
            if project == self.appwrite_project_id or (
                key and key in (app_key, self.appwrite_api_key.get_secret_value())
            ):
                raise SchemaError("The control schema requires an independent Appwrite project and key")
        if not all((endpoint, project, database, key)):
            raise SchemaError("Missing Appwrite endpoint, project ID, database ID or key")
        return endpoint, project, database, key


def request(
    client: httpx.Client,
    method: Literal["GET", "POST"],
    path: str,
    *,
    payload: Metadata | None = None,
    absent: int | None = None,
    params: dict[str, str] | None = None,
) -> Metadata | None:
    for attempt in range(3):
        try:
            response = client.request(method, path, json=payload, params=params)
        except httpx.HTTPError:
            # A timed-out create may have succeeded. Restart from the next read.
            raise SchemaError(f"{method} {path}: connection failed; rerun to resume") from None
        if response.status_code != 429 or attempt == 2:
            break
        delay = response.headers.get("Retry-After", "")
        sleep(min(10, int(delay)) if delay.isascii() and delay.isdecimal() and len(delay) < 5 else 2**attempt)
    if response.status_code == absent:
        return None
    if not response.is_success:
        hint = "; check Appwrite schema key scopes" if response.status_code in (401, 403) else ""
        try:
            error = response.json()
        except ValueError:
            error = None
        code = error.get("type") if isinstance(error, dict) else None
        safe_code = (
            f" ({code})"
            if isinstance(code, str) and len(code) < 80 and code.isascii() and code.replace("_", "").isalnum()
            else ""
        )
        raise SchemaError(f"{method} {path}: HTTP {response.status_code}{safe_code}{hint}")
    try:
        result = response.json()
    except ValueError:
        raise SchemaError(f"{method} {path}: invalid Appwrite response") from None
    if not isinstance(result, dict):
        raise SchemaError(f"{method} {path}: expected Appwrite metadata")
    return result


def missing_resources[T: (Column, Index)](path: str, desired: list[T], actual: object) -> list[T]:
    if not isinstance(actual, list) or any(
        not isinstance(entry, dict) or not isinstance(entry.get("key"), str) for entry in actual
    ):
        raise SchemaError(f"{path}: invalid schema metadata")
    by_key = {entry["key"]: entry for entry in actual}
    unexpected = by_key.keys() - {entry.key for entry in desired}
    if unexpected:
        raise SchemaError(f"{path}: unexpected schema entries ({len(unexpected)}); review drift")
    missing = []
    for entry in desired:
        remote = by_key.get(entry.key)
        if remote is None:
            missing.append(entry)
        elif remote.get("status") not in ("available", "processing"):
            raise SchemaError(f"{path}/{entry.key}: resource is neither available nor processing")
        elif not entry.matches(remote):
            raise SchemaError(f"{path}/{entry.key}: definition differs; review drift")
    return missing


def inspect_table(table: Table, remote: Metadata) -> tuple[list[Column], list[Index]]:
    if (
        remote.get("$id") != table.id
        or remote.get("$permissions") != table.permissions
        or remote.get("rowSecurity") is not table.row_security
        or remote.get("enabled") is not True
    ):
        raise SchemaError(
            f"{table.id}: table identity, permissions, row security or enabled state differs; review drift"
        )
    return (
        missing_resources(f"{table.id}/columns", table.columns, remote.get("columns")),
        missing_resources(f"{table.id}/indexes", table.indexes, remote.get("indexes")),
    )


def wait_for_table(client: httpx.Client, path: str, table: Table, *, indexes_ready: bool) -> list[Index]:
    deadline = monotonic() + DDL_TIMEOUT
    while monotonic() < deadline:
        remote = request(client, "GET", path, absent=404)
        if remote is not None:
            columns, indexes = inspect_table(table, remote)
            ready = not columns and all(entry["status"] == "available" for entry in remote["columns"])
            if indexes_ready:
                ready = ready and not indexes and all(entry["status"] == "available" for entry in remote["indexes"])
            if ready:
                return indexes
        sleep(1)
    raise SchemaError(f"{table.id}: timed out waiting for schema resources; rerun to resume")


def column_payload(column: Column) -> Metadata:
    return column.model_dump(exclude_none=True, exclude_defaults=True) | {"required": column.required}


def sync_table(client: httpx.Client, root: str, table: Table, *, apply: bool) -> bool:
    path = f"{root}/{table.id}"
    remote = request(client, "GET", path, absent=404)
    if remote is None:
        if not apply:
            print(f"{table.id}: missing")
            return False
        request(
            client,
            "POST",
            root,
            payload={
                "tableId": table.id,
                "name": table.id,
                "rowSecurity": table.row_security,
                "permissions": table.permissions,
                "columns": [column_payload(column) for column in table.columns],
                "indexes": [
                    {"key": index.key, "type": index.type, "attributes": index.columns} for index in table.indexes
                ],
            },
            absent=409,
        )
        remote = request(client, "GET", path)
        if remote is None:
            raise SchemaError(f"{table.id}: could not verify table creation")
    missing_columns, missing_indexes = inspect_table(table, remote)
    pending = any(entry["status"] != "available" for entry in remote["columns"] + remote["indexes"])
    if not apply and (missing_columns or missing_indexes or pending):
        print(
            f"{table.id}: {len(missing_columns)} column(s) missing, {len(missing_indexes)} index(es) missing, pending={pending}"
        )
        return False
    if apply and (missing_columns or missing_indexes or pending):
        if any(column.required and column.default is None for column in missing_columns):
            rows = request(client, "GET", f"{path}/rows", params={"queries[]": '{"method":"limit","values":[1]}'})
            if rows is None or rows.get("rows") != []:
                raise SchemaError(f"{table.id}: existing rows need a staged backfill before adding required columns")
        for column in missing_columns:
            payload = column_payload(column)
            payload.pop("type")
            request(client, "POST", f"{path}/columns/{column.type}", payload=payload, absent=409)
        missing_indexes = wait_for_table(client, path, table, indexes_ready=False)
        for index in missing_indexes:
            request(client, "POST", f"{path}/indexes", payload=index.model_dump(), absent=409)
        wait_for_table(client, path, table, indexes_ready=True)
    print(f"{table.id}: ready")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=("plan", "check", "apply"),
        help="Print offline schema, compare live, or create missing schema",
    )
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--launch", action="store_true", help="Select all 15 planned application tables")
    scope.add_argument("--chatbot", action="store_true", help="Select the approved chatbot application tables")
    scope.add_argument("--control", action="store_true", help="Select the independent control table")
    scope.add_argument("--table", help="Select one planned application table by ID")
    args = parser.parse_args()
    try:
        manifest = Manifest.model_validate_json(MANIFEST.read_bytes())
        if args.control:
            tables = manifest.control
        elif args.launch:
            tables = manifest.application
        elif args.chatbot:
            tables = [table for table in manifest.application if table.id != "governance_record"]
        elif args.table:
            tables = [table for table in manifest.application if table.id == args.table]
            if not tables:
                raise SchemaError("Unknown application table; use plan --launch to list table IDs")
        else:
            tables = [table for table in manifest.application if table.id in {"account", "account_jwt_auth"}]
        print(f"Qivo schema v{manifest.version}: {len(tables)} tables")
        if args.action == "plan":
            for table in tables:
                print(f"{table.id}: {len(table.columns)} columns, {len(table.indexes)} indexes")
            return 0
        endpoint, project, database, key = MigrationSettings().connection(control=args.control)
        with httpx.Client(
            base_url=endpoint,
            headers={"X-Appwrite-Project": project, "X-Appwrite-Key": key, "Accept": "application/json"},
            timeout=20,
            trust_env=False,
            follow_redirects=False,
        ) as client:
            root = f"/tablesdb/{database}"
            remote = request(client, "GET", root)
            if remote is None or remote.get("$id") != database:
                raise SchemaError("Appwrite returned a different database identity")
            ready = sum(sync_table(client, f"{root}/tables", table, apply=args.action == "apply") for table in tables)
        print(f"Appwrite: {ready}/{len(tables)} tables ready")
        return int(ready != len(tables))
    except (OSError, SchemaError, ValidationError) as error:
        message = str(error) if isinstance(error, SchemaError) else "Could not load the schema or migration settings"
        print(message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
