
from app.utils.time_utils import utcnow

from fastapi import APIRouter, Depends, HTTPException, Request
import jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.auth import (
    hash_password, verify_password, create_access_token,
    create_refresh_token, get_current_user, get_jwt_secret, log_audit,
    token_matches_credentials,
)
from app.core.rate_limiter import (
    rate_limit, check_login_failed_limit, record_login_failure, reset_login_failures,
)
from app.models.user import User
from app.schemas.user import (
    UserCreate, UserOut, LoginRequest, TokenResponse, RefreshRequest,
    ProfileUpdate, PasswordChange,
)

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.post(
    "/register",
    response_model=UserOut,
    summary="Registrar un nuevo usuario",
    description="""Crea una cuenta de usuario nueva.

No requiere autenticación previa. El registro público **siempre crea cuentas `viewer`**: el campo `role`
se ignora. Los analistas y administradores los crea un administrador en `/users`. Sujeto a rate limiting (`register`:
2 solicitudes / 10 min por IP, ver `app.core.rate_limiter.RATE_LIMITS`). Registra un evento
`user.register` en la bitácora de auditoría.""",
    responses={
        400: {
            "description": "El nombre de usuario o el email ya están registrados",
            "content": {"application/json": {"example": {"detail": "Usuario o email ya existe"}}},
        },
        429: {
            "description": "Demasiadas solicitudes de registro desde esta IP",
            "content": {
                "application/json": {
                    "example": {"detail": "Demasiadas solicitudes. Intente nuevamente más tarde."}
                }
            },
        },
    },
)
def register(data: UserCreate, _rl: bool = Depends(rate_limit("register")), db: Session = Depends(get_db)):
    if not settings.PUBLIC_REGISTRATION_ENABLED:
        # PR-51: antes cualquiera creaba un viewer con acceso a WS y a los datos autenticados.
        raise HTTPException(status_code=403, detail="El registro público está desactivado; solicite una cuenta a un administrador")
    if db.query(User).filter((User.username == data.username) | (User.email == data.email)).first():
        raise HTTPException(status_code=400, detail="Usuario o email ya existe")

    user = User(
        username=data.username,
        email=data.email,
        hashed_password=hash_password(data.password),
        # Seguridad (PR-01): el registro público nunca puede otorgar un rol privilegiado.
        role="viewer",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    log_audit(db, user, "user.register", f"users/{user.id}", f"Registro de {user.username}")
    return user

@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Iniciar sesión y obtener tokens JWT",
    description="""Autentica con usuario y contraseña y devuelve un access token y un refresh token.

No requiere autenticación previa. Sujeto a rate limiting (`login`: 5 solicitudes / min por IP) y a un
límite adicional anti fuerza-bruta por combinación usuario+IP (`login_failed`: 3 intentos fallidos / 15 min,
ver `check_login_failed_limit`/`record_login_failure`). Tanto el intento exitoso como el fallido quedan
registrados en la bitácora de auditoría (`user.login` / `user.login_failed`).""",
    responses={
        401: {
            "description": "Usuario inexistente o contraseña incorrecta",
            "content": {"application/json": {"example": {"detail": "Credenciales inválidas"}}},
        },
        403: {
            "description": "El usuario existe pero está desactivado (`is_active=False`)",
            "content": {"application/json": {"example": {"detail": "Usuario desactivado"}}},
        },
        429: {
            "description": "Demasiados intentos fallidos de login desde esta combinación usuario/IP, o demasiadas solicitudes de login desde esta IP",
            "content": {
                "application/json": {
                    "example": {"detail": "Demasiados intentos fallidos. Espere 15 minutos."}
                }
            },
        },
    },
)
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
    # Login correcto: se limpia el contador de fallos de esta combinación usuario/IP (PR-13).
    reset_login_failures(data.username, client_ip)

    access = create_access_token(user)
    refresh = create_refresh_token(user)
    user.last_login_at = utcnow()
    db.commit()
    log_audit(db, user, "user.login", detail=f"Login desde {request.client.host if request.client else 'unknown'}")
    return {"access_token": access, "refresh_token": refresh, "token_type": "bearer", "user": user}

@router.get(
    "/me",
    response_model=UserOut,
    summary="Obtener el perfil del usuario autenticado",
    description="Devuelve los datos del usuario actualmente autenticado (JWT Bearer o `X-API-Key`).",
    responses={
        401: {
            "description": "No autenticado: falta un token Bearer válido o una API key",
            "content": {"application/json": {"example": {"detail": "No autenticado"}}},
        }
    },
)
def me(current_user: User = Depends(get_current_user)):
    return current_user

@router.put(
    "/me",
    response_model=UserOut,
    summary="Actualizar el perfil del usuario autenticado",
    description="""Permite al usuario autenticado cambiar su propio `username` y/o `email`.

Requiere autenticación. Registra un evento `profile.update` en la bitácora de auditoría.""",
    responses={
        400: {
            "description": "El nuevo nombre de usuario o email ya está en uso por otra cuenta",
            "content": {"application/json": {"example": {"detail": "Nombre de usuario ya existe"}}},
        },
        401: {
            "description": "No autenticado",
            "content": {"application/json": {"example": {"detail": "No autenticado"}}},
        },
    },
)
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

@router.put(
    "/me/password",
    summary="Cambiar la contraseña del usuario autenticado",
    description="""Cambia la contraseña del usuario autenticado, verificando primero la contraseña actual.

Requiere autenticación. Sujeto a rate limiting (`password_change`: 3 solicitudes / 5 min, aplicado vía
`rate_limit_middleware` sobre la ruta `/auth/me/password`). Registra un evento `password.change` en la
bitácora de auditoría.""",
    responses={
        200: {
            "description": "Contraseña cambiada correctamente",
            "content": {
                "application/json": {"example": {"message": "Contraseña actualizada correctamente"}}
            },
        },
        400: {
            "description": "La contraseña actual proporcionada es incorrecta",
            "content": {"application/json": {"example": {"detail": "Contraseña actual incorrecta"}}},
        },
        401: {
            "description": "No autenticado",
            "content": {"application/json": {"example": {"detail": "No autenticado"}}},
        },
        429: {
            "description": "Demasiadas solicitudes de cambio de contraseña",
            "content": {
                "application/json": {
                    "example": {"detail": "Demasiadas solicitudes. Intente nuevamente más tarde."}
                }
            },
        },
    },
)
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

@router.post(
    "/refresh",
    summary="Renovar el access token usando un refresh token",
    description="""Valida un refresh token JWT (emitido por `/auth/login`) y emite un nuevo access token.

No requiere header `Authorization`: el refresh token se envía en el cuerpo de la solicitud.""",
    responses={
        200: {
            "description": "Nuevo access token emitido",
            "content": {
                "application/json": {
                    "example": {
                        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI3IiwidHlwZSI6ImFjY2VzcyJ9.4f6b1b4b3c9d2e5a7f8c0b1d9e3a6f2c",
                        "token_type": "bearer",
                    }
                }
            },
        },
        401: {
            "description": "Refresh token inválido o expirado, de tipo distinto a `refresh`, "
            "o usuario inexistente/desactivado",
            "content": {
                "application/json": {"example": {"detail": "Refresh token inválido o expirado"}}
            },
        },
    },
)
def refresh(data: RefreshRequest, db: Session = Depends(get_db)):
    try:
        # Mismo secreto que firma los access tokens (get_jwt_secret), incluido el aleatorio en dev.
        payload = jwt.decode(data.refresh_token, get_jwt_secret(), algorithms=[settings.JWT_ALGORITHM])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Refresh token inválido o expirado")

    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Tipo de token inválido")

    user = db.query(User).filter(User.id == int(payload["sub"])).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Usuario no encontrado o desactivado")
    if not token_matches_credentials(payload, user):
        # La contraseña cambió después de emitir este refresh token (PR-10).
        raise HTTPException(status_code=401, detail="Refresh token revocado: la contraseña cambió")

    new_access = create_access_token(user)
    return {"access_token": new_access, "token_type": "bearer"}

@router.get(
    "/check",
    summary="Verificar validez de la sesión actual",
    description="Endpoint ligero para que el frontend confirme que el token/API key actual sigue siendo válido.",
    responses={
        200: {
            "description": "Sesión válida",
            "content": {
                "application/json": {
                    "example": {
                        "authenticated": True,
                        "user": {"id": 7, "username": "jperez", "role": "analyst"},
                    }
                }
            },
        },
        401: {
            "description": "No autenticado",
            "content": {"application/json": {"example": {"detail": "No autenticado"}}},
        },
    },
)
def check(current_user: User = Depends(get_current_user)):
    return {"authenticated": True, "user": {"id": current_user.id, "username": current_user.username, "role": current_user.role}}
