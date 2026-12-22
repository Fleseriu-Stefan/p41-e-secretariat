"""Private request attachments backed by the Azure Blob SDK."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import PurePosixPath
from urllib.parse import quote, urlsplit, urlunsplit
from uuid import uuid4

from azure.core.exceptions import AzureError, ResourceExistsError
from azure.storage.blob import BlobSasPermissions, BlobServiceClient, ContentSettings, generate_blob_sas
from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.settings import AppSettings

MAX_FILE_SIZE = 5_000_000
IMAGE_TYPES = {"JPEG": "image/jpeg", "PNG": "image/png"}
EXTENSIONS = {".pdf": "application/pdf", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


@dataclass(frozen=True)
class Attachment:
    filename: str
    content_type: str
    data: bytes


def read_attachment(upload: UploadFile) -> Attachment:
    filename = PurePosixPath((upload.filename or "").replace("\\", "/")).name
    if not filename or len(filename) > 160 or any(ord(char) < 32 for char in filename):
        raise HTTPException(422, detail="invalid_attachment_type")
    data = upload.file.read(MAX_FILE_SIZE + 1)
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(413, detail="attachment_too_large")
    expected = EXTENSIONS.get(PurePosixPath(filename).suffix.lower())
    try:
        if expected == "application/pdf" and data.startswith(b"%PDF-"):
            reader = PdfReader(BytesIO(data), strict=True)
            valid = not reader.is_encrypted and len(reader.pages) > 0
        elif expected in IMAGE_TYPES.values():
            with Image.open(BytesIO(data), formats=list(IMAGE_TYPES)) as image:
                valid = IMAGE_TYPES[image.format] == expected and image.width * image.height <= 20_000_000
                if valid and image.format == "JPEG":
                    image.load()
                elif valid:
                    image.verify()
        else:
            valid = False
    except (PdfReadError, UnidentifiedImageError, OSError, ValueError, KeyError, SyntaxError,
            Image.DecompressionBombError):
        valid = False
    if not valid:
        raise HTTPException(422, detail="invalid_attachment_type")
    return Attachment(filename, expected, data)


class BlobStorage:
    def __init__(self, settings: AppSettings):
        connection = settings.azure_storage_connection_string.get_secret_value()
        try:
            parts = dict(part.split("=", 1) for part in connection.strip(";").split(";"))
            self.account_key = parts["AccountKey"]
            if not self.account_key:
                raise ValueError
            self.client = BlobServiceClient.from_connection_string(connection, retry_total=1, api_version="2023-11-03")
        except (ValueError, KeyError):
            raise RuntimeError("Azure Blob requires a storage account connection string.") from None
        if settings.app_env == "production" and urlsplit(self.client.url).scheme != "https":
            raise RuntimeError("Azure Blob requires HTTPS in production.")
        self.container = self.client.get_container_client(settings.azure_storage_container)
        self.development = settings.app_env == "development"
        self.browser_origin = settings.azure_storage_browser_origin

    def close(self):
        self.client.close()

    def upload(self, attachment: Attachment, blob_name: str):
        try:
            if self.development:
                try:
                    self.container.create_container()
                except ResourceExistsError:
                    pass
            self.container.upload_blob(
                blob_name, attachment.data, logging_enable=False,
                content_settings=ContentSettings(
                    content_type=attachment.content_type, cache_control="private, no-store",
                ),
            )
        except AzureError:
            raise HTTPException(503, detail="attachment_storage_unavailable") from None

    def discard(self, blob_name: str):
        try:
            self.container.delete_blob(blob_name, logging_enable=False)
        except AzureError:
            # The random name was never published or committed to a request.
            pass

    def download_url(self, blob_name: str, filename: str) -> str:
        blob = urlsplit(self.container.get_blob_client(blob_name).url)
        public = urlsplit(self.browser_origin) if self.browser_origin else blob
        token = generate_blob_sas(
            account_name=self.client.account_name, container_name=self.container.container_name,
            blob_name=blob_name, account_key=self.account_key, permission=BlobSasPermissions(read=True),
            expiry=datetime.now(UTC) + timedelta(minutes=5),
            protocol="https" if public.scheme == "https" else "https,http",
            content_disposition="attachment; filename*=UTF-8''" + quote(filename, safe=""),
        )
        return urlunsplit((public.scheme, public.netloc, blob.path, token, ""))


def random_blob_name() -> str:
    return uuid4().hex
