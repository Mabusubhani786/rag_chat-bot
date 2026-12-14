"""Apply the checked-in Firestore indexes, field exemptions, and TTL policy."""

import argparse
import json
import sys
from time import monotonic, sleep
from typing import Any
from urllib.parse import quote

from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import AuthorizedSession
from requests.exceptions import RequestException

from app.core.config import BACKEND_ROOT, Settings
from app.providers.firebase import open_firebase

API = "https://firestore.googleapis.com/v1/"
SCHEMA = BACKEND_ROOT / "firestore.indexes.json"


def index_signature(index: dict[str, Any]) -> tuple[str, str, str, str]:
    fields = list(index["fields"])
    if any("vectorConfig" in field for field in fields):
        fields = [field for field in fields if field["fieldPath"] != "__name__"]
    elif fields[-1]["fieldPath"] != "__name__":
        fields.append({"fieldPath": "__name__", "order": fields[-1].get("order", "ASCENDING")})
    return (
        index["queryScope"],
        index.get("apiScope", "ANY_API"),
        index.get("density", "SPARSE_ALL"),
        json.dumps(fields, sort_keys=True),
    )


class Migration:
    def __init__(self, session: AuthorizedSession, project: str, timeout: int) -> None:
        self.session = session
        self.database = f"projects/{project}/databases/(default)"
        self.timeout = timeout

    def request(
        self, method: str, path: str, *, missing_ok: bool = False, **kwargs: Any
    ) -> dict[str, Any]:
        response = self.session.request(method, API + path, timeout=20, **kwargs)  # type: ignore[no-untyped-call]
        if missing_ok and response.status_code == 404:
            return {}
        if not response.ok:
            error = response.json().get("error", {})
            raise RuntimeError(f"{method} {path} returned {response.status_code}: {error.get('message', response.reason)}")
        data: dict[str, Any] = response.json()
        return data

    def indexes(self, parent: str) -> list[dict[str, Any]]:
        indexes: list[dict[str, Any]] = []
        params: dict[str, str] = {}
        while True:
            page = self.request("GET", f"{parent}/indexes", params=params)
            indexes.extend(page.get("indexes", []))
            token = page.get("nextPageToken")
            if not token:
                return indexes
            params["pageToken"] = token

    def wait_for_operation(self, operation: dict[str, Any], deadline: float) -> None:
        while not operation.get("done", False):
            if monotonic() >= deadline:
                raise RuntimeError(f"Operation is still running: {operation['name']}. Rerun to check it.")
            sleep(2)
            operation = self.request("GET", operation["name"])
        if error := operation.get("error"):
            raise RuntimeError(error.get("message", "Firestore rejected the operation."))

    def apply(self, schema: dict[str, Any]) -> None:
        operations = []
        building_indexes = []
        pending_policies = []
        for definition in schema["indexes"]:
            parent = f"{self.database}/collectionGroups/{quote(definition['collectionGroup'], safe='')}"
            desired = {key: value for key, value in definition.items() if key != "collectionGroup"}
            match = next((index for index in self.indexes(parent) if index_signature(index) == index_signature(desired)), None)
            if match is None:
                operations.append(self.request("POST", f"{parent}/indexes", json=desired))
            elif match.get("state") != "READY":
                building_indexes.append(match["name"])

        for override in schema["fieldOverrides"]:
            group = quote(override["collectionGroup"], safe="")
            field = quote(override["fieldPath"], safe="")
            path = f"{self.database}/collectionGroups/{group}/fields/{field}"
            current = self.request("GET", path, missing_ok=True)
            changes: dict[str, Any] = {}
            inherited = current.get("indexConfig", {})
            if "indexes" in override and (not inherited or inherited.get("usesAncestorConfig") or inherited.get("indexes", [])):
                changes["indexConfig"] = {"indexes": []}
            if override.get("ttl"):
                ttl_state = current.get("ttlConfig", {}).get("state")
                if ttl_state == "CREATING":
                    pending_policies.append(path)
                elif ttl_state != "ACTIVE":
                    changes["ttlConfig"] = {}
            if changes:
                operations.append(
                    self.request("PATCH", path, params={"updateMask": ",".join(changes)}, json={"name": path, **changes})
                )

        deadline = monotonic() + self.timeout
        for operation in operations:
            self.wait_for_operation(operation, deadline)
        for name in building_indexes:
            while (state := self.request("GET", name).get("state")) == "CREATING" and monotonic() < deadline:
                sleep(2)
            if state != "READY":
                raise RuntimeError(f"Index {name} is {state}. Check the Firestore console and rerun.")
        for path in pending_policies:
            while (
                state := self.request("GET", path).get("ttlConfig", {}).get("state")
            ) == "CREATING" and monotonic() < deadline:
                sleep(2)
            if state != "ACTIVE":
                raise RuntimeError(f"TTL policy for {path} is {state}. Check the Firestore console and rerun.")
        print("Firestore index and field migration complete.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Apply changes to the configured Firebase project.")
    parser.add_argument("--timeout", type=int, default=300, help="Seconds to wait for submitted operations.")
    args = parser.parse_args()
    try:
        schema = json.loads(SCHEMA.read_text())
        for override in schema["fieldOverrides"]:
            if override.get("indexes", []) or override.get("ttl") is False:
                raise ValueError("This migration supports field index exemptions and enabling TTL.")
        settings = Settings()
        if not settings.firebase_project_id:
            raise ValueError("Set RAG_FIREBASE_PROJECT_ID before running the migration.")
        print(f"Firestore project {settings.firebase_project_id}, database (default)")
        print(f"Schema contains {len(schema['indexes'])} composite indexes and {len(schema['fieldOverrides'])} field overrides.")
        if args.apply:
            with open_firebase(settings) as app:
                session = AuthorizedSession(app.credential.get_credential())  # type: ignore[no-untyped-call]
                with session:
                    Migration(session, settings.firebase_project_id, args.timeout).apply(schema)
        else:
            print("Preview only. Use --apply to apply the schema.")
    except (OSError, KeyError, ValueError, GoogleAuthError, RequestException, RuntimeError) as error:
        print(f"Firestore migration failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
