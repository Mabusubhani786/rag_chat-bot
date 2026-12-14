"""Owner-scoped originals in a private Cloud Storage bucket."""

from google.api_core.exceptions import GoogleAPIError, NotFound
from google.cloud.storage import Blob, Bucket

from app.core.errors import AppError, unavailable
from app.providers.contracts import FileInfo
from app.providers.local import LocalPlatform
from app.schemas import Actor


class CloudOriginals:
    """Store new originals in the bucket and preserve access to existing local files."""

    def __init__(self, bucket: Bucket, local: LocalPlatform, timeout: float, max_bytes: int) -> None:
        self.bucket = bucket
        self.local = local
        self.timeout = timeout
        self.max_bytes = max_bytes

    def _blob(self, owner: Actor, file_id: str) -> Blob:
        return self.bucket.blob(f"originals/{owner.id}/{file_id}")

    def file_info(self, owner: Actor, file_id: str) -> FileInfo:
        blob = self._blob(owner, file_id)
        try:
            blob.reload(timeout=self.timeout, retry=None)
        except NotFound:
            return self.local.file_info(owner, file_id)
        except GoogleAPIError as error:
            raise unavailable() from error
        name = (blob.metadata or {}).get("filename")
        if not name or blob.size is None:
            raise unavailable()
        return FileInfo(name=name, size=blob.size)

    def put_file(self, owner: Actor, file_id: str, name: str, data: bytes) -> None:
        blob = self._blob(owner, file_id)
        blob.metadata = {"filename": name}
        try:
            blob.upload_from_string(
                data, content_type="application/octet-stream", if_generation_match=0, timeout=self.timeout, retry=None
            )
        except GoogleAPIError as error:
            raise unavailable() from error

    def read_file(self, owner: Actor, file_id: str) -> bytes:
        blob = self._blob(owner, file_id)
        try:
            blob.reload(timeout=self.timeout, retry=None)
            if blob.size is None or not 0 < blob.size <= self.max_bytes:
                raise AppError(422, "file_size", "The file is empty or exceeds the upload limit.")
            return bytes(blob.download_as_bytes(if_generation_match=blob.generation, timeout=self.timeout, retry=None))
        except NotFound:
            return self.local.read_file(owner, file_id)
        except GoogleAPIError as error:
            raise unavailable() from error

    def remove_file(self, owner: Actor, file_id: str) -> None:
        try:
            self._blob(owner, file_id).delete(timeout=self.timeout, retry=None)
        except NotFound:
            pass
        except GoogleAPIError as error:
            raise unavailable() from error
        self.local.remove_file(owner, file_id)
