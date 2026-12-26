"""PR-80: FileOut exige download_url; el modelo lo calcula y la respuesta ya no devuelve 500."""
import uuid
from datetime import datetime

from app.models.file import UploadedFile
from app.schemas.file import FileOut


def _uploaded(file_id: uuid.UUID) -> UploadedFile:
    return UploadedFile(
        id=file_id,
        original_filename="evidencia.jpg",
        stored_filename="abc.jpg",
        mime_type="image/jpeg",
        size_bytes=123,
        storage_path="/tmp/abc.jpg",
        created_at=datetime(2026, 12, 26),
    )


def test_download_url_points_to_authenticated_download_route():
    file_id = uuid.uuid4()
    out = FileOut.model_validate(_uploaded(file_id))

    assert out.download_url == f"/files/{file_id}/download"
    assert out.original_filename == "evidencia.jpg"
