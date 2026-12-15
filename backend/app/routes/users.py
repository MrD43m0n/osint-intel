from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.auth import require_role, hash_password, log_audit
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate, UserOut, UserListResponse

router = APIRouter(prefix="/users", tags=["Users"], dependencies=[Depends(require_role("admin"))])


@router.get(
    "",
    response_model=UserListResponse,
    summary="Listar usuarios (paginado)",
    description="Lista los usuarios del sistema con paginación simple. Requiere rol `admin`.",
    responses={401: {"description": "No autenticado"}, 403: {"description": "El usuario autenticado no tiene rol admin"}},
)
def list_users(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0, description="Cantidad de registros a saltar (offset de paginación)"),
    limit: int = Query(100, description="Cantidad máxima de usuarios a devolver"),
):
    total = db.query(User).count()
    users = db.query(User).offset(skip).limit(limit).all()
    return {"users": users, "total": total}


@router.get(
    "/{user_id}",
    response_model=UserOut,
    summary="Obtener un usuario por id",
    description="Devuelve el detalle de un usuario puntual. Requiere rol `admin`.",
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "El usuario autenticado no tiene rol admin"},
        404: {"description": "No existe un usuario con ese id"},
    },
)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return user


@router.post(
    "",
    response_model=UserOut,
    summary="Crear un usuario (administración)",
    description="""Crea un usuario nuevo desde el panel de administración.

Requiere rol `admin`. A diferencia de `/auth/register`, no está sujeto al rate limit de registro
público. Registra un evento `user.create` en la bitácora de auditoría.""",
    responses={
        400: {"description": "El nombre de usuario o el email ya existen"},
        401: {"description": "No autenticado"},
        403: {"description": "El usuario autenticado no tiene rol admin"},
    },
)
def create_user(data: UserCreate, request: Request, current_user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    if db.query(User).filter((User.username == data.username) | (User.email == data.email)).first():
        raise HTTPException(status_code=400, detail="Usuario o email ya existe")
    user = User(
        username=data.username,
        email=data.email,
        hashed_password=hash_password(data.password),
        role=data.role if data.role in ("admin", "analyst", "viewer") else "viewer",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    log_audit(db, current_user, "user.create", f"users/{user.id}", f"Admin {current_user.username} creó {user.username}")
    return user


@router.patch(
    "/{user_id}",
    response_model=UserOut,
    summary="Actualizar un usuario (administración)",
    description="""Actualiza parcialmente los campos de un usuario (`username`, `email`, `password`,
`role`, `is_active`); solo se aplican los campos enviados (no `None`).

Requiere rol `admin`. Registra un evento `user.update` en la bitácora de auditoría.""",
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "El usuario autenticado no tiene rol admin"},
        404: {"description": "No existe un usuario con ese id"},
    },
)
def update_user(user_id: int, data: UserUpdate, current_user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    if data.username is not None:
        user.username = data.username
    if data.email is not None:
        user.email = data.email
    if data.password is not None:
        user.hashed_password = hash_password(data.password)
    if data.role is not None:
        user.role = data.role
    if data.is_active is not None:
        user.is_active = data.is_active
    db.commit()
    db.refresh(user)
    log_audit(db, current_user, "user.update", f"users/{user.id}", f"Admin {current_user.username} actualizó {user.username}")
    return user


@router.delete(
    "/{user_id}",
    summary="Eliminar un usuario (administración)",
    description="""Elimina permanentemente un usuario. Un admin no puede eliminarse a sí mismo.

Requiere rol `admin`. Registra un evento `user.delete` en la bitácora de auditoría antes de borrar
el registro.""",
    responses={
        400: {"description": "El admin autenticado intenta eliminar su propia cuenta"},
        401: {"description": "No autenticado"},
        403: {"description": "El usuario autenticado no tiene rol admin"},
        404: {"description": "No existe un usuario con ese id"},
    },
)
def delete_user(user_id: int, current_user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    if current_user.id == user_id:
        raise HTTPException(status_code=400, detail="No puedes eliminarte a ti mismo")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    log_audit(db, current_user, "user.delete", f"users/{user.id}", f"Admin {current_user.username} eliminó {user.username}")
    db.delete(user)
    db.commit()
    return {"status": "deleted"}
