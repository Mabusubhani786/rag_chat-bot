"""Check qivo's provider connections without changing cloud resources."""

import re
from urllib.parse import unquote, urlsplit

import httpx
from pydantic import SecretStr

from app.core.config import Settings


def check_appwrite(settings: Settings) -> str:
    """Verify that the project key can read the configured TablesDB database."""
    api_key = settings.appwrite_api_key.get_secret_value()
    if not all((settings.appwrite_endpoint, settings.appwrite_project_id, api_key, settings.appwrite_database_id)):
        return "missing Appwrite endpoint, project ID, API key, or database ID"
    try:
        with httpx.Client(timeout=5, trust_env=False, follow_redirects=False) as client:
            response = client.get(
                f"{settings.appwrite_endpoint}/tablesdb/{settings.appwrite_database_id}",
                headers={"X-Appwrite-Project": settings.appwrite_project_id, "X-Appwrite-Key": api_key},
            )
    except httpx.HTTPError:
        return "connection failed"
    if response.status_code in (401, 403):
        return f"access denied (HTTP {response.status_code}); check the project key and databases.read scope"
    if response.status_code == 404:
        return f"database ID {settings.appwrite_database_id} not found"
    if response.is_success:
        try:
            database = response.json()
        except ValueError:
            return "invalid database response"
        if isinstance(database, dict) and database.get("$id") == settings.appwrite_database_id:
            return "ok"
        return "unexpected database identity"
    return f"unexpected response (HTTP {response.status_code})"


def check_cloudinary(cloudinary_url: SecretStr) -> str:
    """Verify the Cloudinary credentials against the authenticated ping endpoint."""
    if not cloudinary_url.get_secret_value():
        return "missing CLOUDINARY_URL"
    try:
        url = urlsplit(cloudinary_url.get_secret_value())
    except ValueError:
        return "invalid CLOUDINARY_URL"
    if not (
        url.scheme == "cloudinary"
        and url.username
        and url.password
        and re.fullmatch(r"[a-z0-9_-]+", url.hostname or "")
        and not url.path.strip("/")
        and not url.query
        and not url.fragment
    ):
        return "invalid CLOUDINARY_URL"
    try:
        with httpx.Client(timeout=5, trust_env=False, follow_redirects=False) as client:
            response = client.get(
                f"https://api.cloudinary.com/v1_1/{url.hostname}/ping",
                auth=(unquote(url.username), unquote(url.password)),
            )
    except httpx.HTTPError:
        return "connection failed"
    if response.status_code in (401, 403):
        return "credentials rejected"
    if response.is_success:
        try:
            payload = response.json()
        except ValueError:
            return "invalid ping response"
        if isinstance(payload, dict) and payload.get("status") == "ok":
            return "ok"
    return f"unexpected response (HTTP {response.status_code})"


def main() -> int:
    """Print provider status without printing URLs, credentials, or vendor response bodies."""
    settings = Settings()
    database = check_appwrite(settings)
    cloudinary = check_cloudinary(settings.cloudinary_url)
    print(f"Appwrite TablesDB: {database}")
    print(f"Cloudinary: {cloudinary}")
    return int(database != "ok" or cloudinary != "ok")


if __name__ == "__main__":
    raise SystemExit(main())
