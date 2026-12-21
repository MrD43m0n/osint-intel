import os
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.core.auth import get_current_user, require_write_role
from app.models.user import User
from app.models.file import UploadedFile
from app.schemas.file import FileOut, FileListResponse
from app.services import file_service

logger = logging.getLogger(__name__)

# Todo el router exige autenticación (`get_current_user` a nivel de router): 401 si no hay
# sesión válida. Subir, listar, ver metadata y descargar no tienen restricción de rol/autoría
# adicional (ver decisión de producto en la descripción de `/{file_id}/download`). Borrar SÍ
# exige autorización adicional: solo el autor original o un admin pueden borrar (ver
# `/{file_id}` DELETE), por ser una acción destructiva e irreversible.
router = APIRouter(prefix="/files", tags=["Files"], dependencies=[Depends(get_current_user)])


@router.post(
    "/upload",
    response_model=FileOut,
    status_code=201,
    dependencies=[Depends(require_write_role("analyst"))],
    summary="Subir un archivo adjunto (evidencia/multimedia)",
    description="""Sube un archivo y lo asocia opcionalmente a un incidente (`incident_id`) y/o un evento (`event_id`). Efectos secundarios reales: guarda el archivo en disco bajo `UPLOAD_DIR/YYYY/MM/DD/<uuid>.<ext>`, genera una miniatura si es una imagen soportada (jpg/jpeg/png/gif/webp), y crea el registro en la tabla `uploaded_files`.

    Requiere autenticación. La extensión debe estar en la lista blanca configurada (`ALLOWED_EXTENSIONS`) y el tamaño no debe superar `MAX_UPLOAD_SIZE_MB`.
    """,
    responses={
        400: {"description": "Extensión de archivo no permitida, o archivo más grande que el máximo configurado"},
    },
)
def upload_file(
    file: UploadFile = File(..., description="Archivo a subir; la extensión debe estar en la lista blanca configurada"),
    incident_id: Optional[str] = Form(None, description="ID del incidente (COP) al que se asocia el archivo, si aplica"),
    event_id: Optional[int] = Form(None, description="ID del evento al que se asocia el archivo, si aplica"),
    description: Optional[str] = Form(None, description="Descripción libre del archivo"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return file_service.save_file(
        file, db,
        user_id=current_user.id,
        incident_id=incident_id,
        event_id=event_id,
        description=description,
    )


@router.get(
    "",
    response_model=FileListResponse,
    summary="Listar archivos subidos, con filtros y paginación",
    description="Lista los archivos registrados en `uploaded_files`, opcionalmente filtrados por incidente o evento asociado, con paginación `skip`/`limit`. Requiere autenticación.",
)
def list_files(
    incident_id: Optional[str] = Query(None, description="Filtrar por ID de incidente (COP) asociado"),
    event_id: Optional[int] = Query(None, description="Filtrar por ID de evento asociado"),
    skip: int = Query(0, ge=0, description="Número de registros a saltar (paginación)"),
    limit: int = Query(50, ge=1, le=200, description="Número máximo de registros a devolver"),
    db: Session = Depends(get_db),
):
    files, total = file_service.list_files(db, incident_id=incident_id, event_id=event_id, skip=skip, limit=limit)
    return {"files": files, "total": total}


@router.get(
    "/{file_id}",
    response_model=FileOut,
    summary="Obtener metadata de un archivo por ID",
    description="Devuelve el registro de metadata (`uploaded_files`) de un archivo subido: nombre original, tipo MIME, tamaño, rutas de almacenamiento, asociaciones, etc. Requiere autenticación.",
    responses={
        404: {"description": "No existe un archivo con ese ID en la base de datos"},
    },
)
def get_file(file_id: uuid.UUID, db: Session = Depends(get_db)):
    db_file = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
    if not db_file:
        raise HTTPException(404, "Archivo no encontrado")
    return db_file


@router.get(
    "/{file_id}/download",
    summary="Descargar el archivo original",
    description="""Descarga el contenido binario del archivo (no su metadata) con el `media_type`/nombre originales registrados en `uploaded_files`.

    Requiere autenticación, pero deliberadamente NO restringe por autoría: los archivos subidos como evidencia de un incidente o evento (`incident_id`/`event_id`) son recursos compartidos para todo el equipo que trabaja ese caso en la sala situacional (COP), así que cualquier usuario autenticado puede descargarlos, haya sido o no quien los subió. Esto es distinto del borrado (ver `DELETE /{file_id}`), que sí es una acción destructiva restringida al autor o a un admin.
    """,
    responses={
        404: {"description": "No existe el registro en la base de datos, o el archivo ya no está presente en disco"},
    },
)
def download_file(file_id: uuid.UUID, db: Session = Depends(get_db)):
    path = file_service.get_file_path(str(file_id), db)
    if not path or not os.path.isfile(path):
        raise HTTPException(404, "Archivo no encontrado en disco")
    db_file = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
    media_type = db_file.mime_type if db_file else "application/octet-stream"
    filename = db_file.original_filename if db_file else os.path.basename(path)
    return FileResponse(path, media_type=media_type, filename=filename)


@router.delete(
    "/{file_id}",
    status_code=204,
    summary="Eliminar un archivo (metadata + disco)",
    description="""Elimina el registro del archivo en `uploaded_files` y, mejor esfuerzo, sus archivos físicos en disco (original y miniatura, si existía).

    Requiere autenticación y autorización: solo puede borrar el archivo (a) el usuario que lo subió originalmente (`uploaded_by_id`) o (b) un usuario con rol `admin`. Si el archivo no tiene autor registrado (legado o subido por el sistema, `uploaded_by_id` nulo), solo un admin puede borrarlo. A diferencia de la descarga, que es de acceso compartido por diseño, el borrado es una acción destructiva e irreversible y por eso se restringe.

    Si falla el borrado físico en disco, se registra un warning en el log pero la operación se considera exitosa igualmente.
    """,
    responses={
        403: {"description": "El usuario autenticado no es el autor del archivo ni tiene rol admin"},
        404: {"description": "No existe un archivo con ese ID"},
    },
)
def delete_file(file_id: uuid.UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # PR-45: un id que no es UUID ahora da 422 en vez de 500.
    db_file = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
    if not db_file:
        raise HTTPException(404, "Archivo no encontrado")

    is_owner = db_file.uploaded_by_id is not None and db_file.uploaded_by_id == current_user.id
    is_admin = current_user.role == "admin"
    if not is_owner and not is_admin:
        raise HTTPException(
            403,
            "No tienes permiso para eliminar este archivo: solo el autor original o un administrador pueden hacerlo",
        )

    file_service.delete_file(str(file_id), db)
