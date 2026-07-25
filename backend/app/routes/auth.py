
from app.utils.time_utils import utcnow

from fastapi import APIRouter, Depends, HTTPException, Request
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.auth import (
    hash_password, verify_password, create_access_token,
    create_refresh_token, get_current_user, log_audit,
)
from app.core.rate_limiter import rate_limit, check_login_failed_limit, record_login_failure
from app.models.user import User
from app.schemas.user import (
    UserCreate, UserOut, LoginRequest, TokenResponse, RefreshRequest,
    ProfileUpdate, PasswordChange,
)

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.post("/register", response_model=UserOut)
def register(data: UserCreate, _rl: bool = Depends(rate_limit("register")), db: Session = Depends(get_db)):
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
    log_audit(db, user, "user.register", f"users/{user.id}", f"Registro de {user.username}")
    return user

@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, request: Request, _rl: bool = Depends(rate_limit("login")), db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"

    if not check_login_failed_limit(data.username, client_ip):
        raise HTTPException(
            status_code=429,
            detail="Demasiados intentos fallidos. Espere 15 minutos.",
        )

    user = db.query(User).filter(User.username == data.username).first()
    if not user or not verify_password(data.password, user.hashed_password):
        record_login_failure(data.username, client_ip)
        log_audit(
            db, None, "user.login_failed",
            detail=f"Login fallido para {data.username} desde {client_ip}",
            ip=client_ip, outcome="failure",
        )
        raise HTTPException(status_code=401, detail="Credenciales inválidas")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Usuario desactivado")

    access = create_access_token(user)
    refresh = create_refresh_token(user)
    user.last_login_at = utcnow()
    db.commit()
    log_audit(db, user, "user.login", detail=f"Login desde {request.client.host if request.client else 'unknown'}")
    return {"access_token": access, "refresh_token": refresh, "token_type": "bearer", "user": user}

@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user

@router.put("/me", response_model=UserOut)
def update_profile(
    data: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if data.username is not None:
        existing = db.query(User).filter(User.username == data.username, User.id != current_user.id).first()
        if existing:
            raise HTTPException(status_code=400, detail="Nombre de usuario ya existe")
        current_user.username = data.username
    if data.email is not None:
        existing = db.query(User).filter(User.email == data.email, User.id != current_user.id).first()
        if existing:
            raise HTTPException(status_code=400, detail="Email ya existe")
        current_user.email = data.email
    db.commit()
    db.refresh(current_user)
    log_audit(db, current_user, "profile.update", detail=f"Perfil actualizado por {current_user.username}")
    return current_user

@router.put("/me/password")
def change_password(
    data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(data.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Contraseña actual incorrecta")
    current_user.hashed_password = hash_password(data.new_password)
    db.commit()
    log_audit(db, current_user, "password.change", detail=f"Contraseña cambiada por {current_user.username}")
    return {"message": "Contraseña actualizada correctamente"}

@router.post("/refresh")
def refresh(data: RefreshRequest, db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(data.refresh_token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=401, detail="Refresh token inválido o expirado")

    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Tipo de token inválido")

    user = db.query(User).filter(User.id == int(payload["sub"])).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Usuario no encontrado o desactivado")

    new_access = create_access_token(user)
    return {"access_token": new_access, "token_type": "bearer"}

@router.get("/check")
def check(current_user: User = Depends(get_current_user)):
    return {"authenticated": True, "user": {"id": current_user.id, "username": current_user.username, "role": current_user.role}}
