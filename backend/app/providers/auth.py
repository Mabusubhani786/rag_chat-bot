"""Appwrite Auth and private TablesDB transport for the account flow."""

import json
from typing import Any
from urllib.parse import quote

import httpx

from app.core.config import Settings

type Record = dict[str, Any]


class AppwriteFailure(RuntimeError):
    def __init__(self, status: int) -> None:
        self.status = status


class AppwriteAuth:
    def __init__(self, client: httpx.AsyncClient, settings: Settings) -> None:
        self.client = client
        self.settings = settings
        self.tables = f"/tablesdb/{settings.appwrite_database_id}/tables"

    async def request(
        self, method: str, path: str, *, data: Record | None = None,
        queries: list[Record] | None = None, jwt: str = "", session: str = "", admin: bool = True,
    ) -> Record:
        settings = self.settings
        key = settings.appwrite_api_key.get_secret_value()
        if not all((settings.appwrite_endpoint, settings.appwrite_project_id, settings.appwrite_database_id, key)):
            raise AppwriteFailure(503)
        headers = {"X-Appwrite-Project": settings.appwrite_project_id}
        if jwt:
            headers["X-Appwrite-JWT"] = jwt
        elif session:
            headers["X-Appwrite-Session"] = session
        elif admin:
            headers["X-Appwrite-Key"] = key
        params = {"queries[]": [json.dumps(query, separators=(",", ":")) for query in queries or []]}
        try:
            response = await self.client.request(
                method, settings.appwrite_endpoint + path, headers=headers, json=data, params=params,
            )
        except httpx.HTTPError:
            raise AppwriteFailure(503) from None
        if not response.is_success:
            raise AppwriteFailure(response.status_code)
        if not response.content:
            return {}
        try:
            result = response.json()
        except ValueError:
            raise AppwriteFailure(502) from None
        if not isinstance(result, dict):
            raise AppwriteFailure(502)
        return result

    async def row(self, table: str, row_id: str) -> Record:
        return await self.request("GET", f"{self.tables}/{table}/rows/{quote(row_id, safe='')}")

    async def rows(self, table: str, queries: list[Record]) -> list[Record]:
        result = await self.request("GET", f"{self.tables}/{table}/rows", queries=queries)
        rows = result.get("rows")
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise AppwriteFailure(502)
        return rows

    async def create_row(self, table: str, row_id: str, data: Record) -> Record:
        return await self.request(
            "POST", f"{self.tables}/{table}/rows", data={"rowId": row_id, "data": data, "permissions": []},
        )

    async def update_row(self, table: str, row_id: str, data: Record) -> None:
        await self.request("PATCH", f"{self.tables}/{table}/rows/{quote(row_id, safe='')}", data={"data": data})
