import os
import logging

from fastapi import APIRouter, Depends, UploadFile, File, Form, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.schemas.file import FileOut, FileListResponse  # noqa: F401
from app.services import file_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/files", tags=["Files"], dependencies=[Depends(get_current_user)])


@router.post("/upload", response_model=FileOut, status_code=201)
def upload_file(
    file: UploadFile = File(...),
    incident_id: Optional[str] = Form(None),
    event_id: Optional[int] = Form(None),
    description: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db_file = file_service.save_file(
        file, db,
        user_id=current_user.id,
        incident_id=incident_id,
        event_id=event_id,
        description=description,
    )
    return FileOut.from_orm_file(db_file)


@router.get("", response_model=FileListResponse)
def list_files(
    incident_id: Optional[str] = Query(None),
    event_id: Optional[int] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    files, total = file_service.list_files(db, incident_id=incident_id, event_id=event_id, skip=skip, limit=limit, user=current_user)
    return {"files": [FileOut.from_orm_file(f) for f in files], "total": total}


@router.get("/{file_id}", response_model=FileOut)
def get_file(file_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db_file = file_service.get_file_record(file_id, db, user=current_user)
    if not db_file:
        from fastapi import HTTPException
        raise HTTPException(404, "Archivo no encontrado")
    return FileOut.from_orm_file(db_file)


@router.get("/{file_id}/download")
def download_file(file_id: str, variant: Optional[str] = Query(None), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db_file = file_service.get_file_record(file_id, db, user=current_user)
    if not db_file:
        from fastapi import HTTPException
        raise HTTPException(404, "Archivo no encontrado")
    path = file_service.get_file_path(file_id, db, variant=variant, user=current_user)
    if not path or not os.path.isfile(path):
        from fastapi import HTTPException
        raise HTTPException(404, "Archivo no encontrado en disco")
    media_type = db_file.mime_type if db_file else "application/octet-stream"
    filename = db_file.original_filename if db_file else os.path.basename(path)
    return FileResponse(path, media_type=media_type, filename=filename)


@router.delete("/{file_id}", status_code=204)
def delete_file(file_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not file_service.delete_file(file_id, db, user=current_user):
        from fastapi import HTTPException
        raise HTTPException(404, "Archivo no encontrado")
