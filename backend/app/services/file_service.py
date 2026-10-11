import os
import uuid
import logging
import mimetypes
from pathlib import Path

from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.file import UploadedFile
from app.utils.time_utils import utcnow

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {ext.strip().lower() for ext in settings.ALLOWED_EXTENSIONS.split(",") if ext.strip()}
MAX_SIZE = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024


def _ensure_upload_dir(subdir: str = "") -> Path:
    base = Path(settings.UPLOAD_DIR)
    target = base / subdir if subdir else base
    target.mkdir(parents=True, exist_ok=True)
    return target


def _validate_file(file: UploadFile) -> tuple[str, int]:
    ext = (Path(file.filename).suffix or "").lower().lstrip(".") if file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Extensión '{ext}' no permitida. Permitidas: {', '.join(sorted(ALLOWED_EXTENSIONS))}")
    content = file.file
    content.seek(0, os.SEEK_END)
    size = content.tell()
    content.seek(0)
    if size > MAX_SIZE:
        raise HTTPException(400, f"Archivo demasiado grande ({size / 1024 / 1024:.1f}MB). Máximo: {settings.MAX_UPLOAD_SIZE_MB}MB")
    return ext, size


def _generate_thumbnail(stored_path: Path, thumb_dir: Path) -> str | None:
    ext = stored_path.suffix.lower().lstrip(".")
    if ext not in ("jpg", "jpeg", "png", "gif", "webp"):
        return None
    try:
        from PIL import Image
        img = Image.open(stored_path)
        img.thumbnail((300, 300))
        thumb_name = stored_path.stem + "_thumb.jpg"
        thumb_path = thumb_dir / thumb_name
        img.convert("RGB").save(thumb_path, "JPEG", quality=80)
        return str(thumb_path)
    except Exception as e:
        logger.warning("Thumbnail generation failed for %s: %s", stored_path, e)
        return None


def _is_admin(user) -> bool:
    role = getattr(user, "role", None)
    return role == "admin"


def _can_access(db_file: UploadedFile, user) -> bool:
    if user is None:
        return False
    if _is_admin(user):
        return True
    return db_file.uploaded_by_id is not None and db_file.uploaded_by_id == getattr(user, "id", None)


def safe_storage_path(raw_path: str | None) -> str | None:
    """Resolve a stored path and ensure it stays inside UPLOAD_DIR."""
    if not raw_path:
        return None
    base = Path(settings.UPLOAD_DIR).resolve()
    candidate = Path(raw_path)
    if not candidate.is_absolute():
        candidate = base / candidate
    resolved = candidate.resolve()
    if base == resolved or base in resolved.parents:
        return str(resolved)
    logger.warning("Rejected path outside UPLOAD_DIR: %s", raw_path)
    return None


def save_file(file: UploadFile, db: Session, user_id: int | None = None,
              incident_id: str | None = None, event_id: int | None = None,
              description: str | None = None) -> UploadedFile:
    ext, size = _validate_file(file)

    subdir = utcnow().strftime("%Y/%m/%d")
    upload_dir = _ensure_upload_dir(subdir)
    stored_name = f"{uuid.uuid4().hex}.{ext}"
    stored_path = upload_dir / stored_name

    with open(stored_path, "wb") as f:
        content = file.file.read()
        f.write(content)

    thumb_dir = _ensure_upload_dir(os.path.join(subdir, "thumbs"))
    thumb_path = _generate_thumbnail(stored_path, thumb_dir)

    mime, _ = mimetypes.guess_type(file.filename or stored_name)
    db_file = UploadedFile(
        original_filename=file.filename or stored_name,
        stored_filename=stored_name,
        mime_type=mime or "application/octet-stream",
        size_bytes=size,
        storage_path=str(stored_path),
        thumbnail_path=str(thumb_path) if thumb_path else None,
        uploaded_by_id=user_id,
        incident_id=incident_id,
        event_id=event_id,
        description=description,
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)
    logger.info("File saved: %s (%s, %d bytes)", db_file.original_filename, db_file.mime_type, size)
    return db_file


def delete_file(file_id: str, db: Session, user=None) -> bool:
    db_file = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
    if not db_file:
        return False
    if user is not None and not _can_access(db_file, user):
        return False
    for path_attr in ("storage_path", "thumbnail_path"):
        p = getattr(db_file, path_attr, None)
        safe = safe_storage_path(p)
        if safe:
            try:
                Path(safe).unlink(missing_ok=True)
            except Exception as e:
                logger.warning("Failed to delete %s: %s", safe, e)
    db.delete(db_file)
    db.commit()
    return True


def get_file_record(file_id: str, db: Session, user=None) -> UploadedFile | None:
    db_file = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
    if not db_file:
        return None
    if user is not None and not _can_access(db_file, user):
        return None
    return db_file


def get_file_path(file_id: str, db: Session, variant: str | None = None, user=None) -> str | None:
    db_file = get_file_record(file_id, db, user=user)
    if not db_file:
        return None
    if variant == "thumb" and db_file.thumbnail_path:
        return safe_storage_path(db_file.thumbnail_path)
    return safe_storage_path(db_file.storage_path)


def list_files(db: Session, incident_id: str | None = None,
               event_id: int | None = None, skip: int = 0, limit: int = 50,
               user=None) -> tuple[list[UploadedFile], int]:
    q = db.query(UploadedFile)
    if incident_id:
        q = q.filter(UploadedFile.incident_id == incident_id)
    if event_id:
        q = q.filter(UploadedFile.event_id == event_id)
    if user is not None and not _is_admin(user):
        q = q.filter(UploadedFile.uploaded_by_id == getattr(user, "id", None))
    total = q.count()
    files = q.order_by(UploadedFile.created_at.desc()).offset(skip).limit(limit).all()
    return files, total
