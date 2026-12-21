from pydantic import BaseModel, ConfigDict, field_validator, model_validator
from datetime import datetime
from typing import Optional, List

# PR-55: contraseñas triviales (p. ej. "1") se rechazaban en ningún punto.
MIN_PASSWORD_LENGTH = 10
COMMON_PASSWORDS = {"password", "contraseña", "12345678", "1234567890", "qwerty123", "admin12345", "osint12345"}


def check_password_policy(value: str, username: Optional[str] = None) -> str:
    if len(value) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"La contraseña debe tener al menos {MIN_PASSWORD_LENGTH} caracteres")
    if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
        raise ValueError("La contraseña debe combinar letras y números")
    if value.lower() in COMMON_PASSWORDS or (username and value.lower() == username.lower()):
        raise ValueError("La contraseña es demasiado común")
    return value


class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    role: str = "viewer"

    @field_validator("password")
    @classmethod
    def _policy(cls, v: str) -> str:
        return check_password_policy(v)

    @model_validator(mode="after")
    def _password_not_username(self):
        check_password_policy(self.password, self.username)
        return self

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "jperez",
                "email": "jperez@mindef.gob.pe",
                "password": "ClaveSegura123!",
                "role": "analyst",
            }
        }
    )


class UserUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None

    @field_validator("password")
    @classmethod
    def _policy(cls, v: Optional[str]) -> Optional[str]:
        return check_password_policy(v) if v is not None else v


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    role: str
    is_active: bool
    created_at: datetime
    last_login_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 7,
                "username": "jperez",
                "email": "jperez@mindef.gob.pe",
                "role": "analyst",
                "is_active": True,
                "created_at": "2026-01-15T14:32:00Z",
                "last_login_at": "2026-02-01T09:10:00Z",
            }
        },
    )


class UserListResponse(BaseModel):
    users: List[UserOut]
    total: int


class LoginRequest(BaseModel):
    username: str
    password: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "jperez",
                "password": "ClaveSegura123!",
            }
        }
    )


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI3IiwidHlwZSI6ImFjY2VzcyJ9.4f6b1b4b3c9d2e5a7f8c0b1d9e3a6f2c",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI3IiwidHlwZSI6InJlZnJlc2gifQ.1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d",
                "token_type": "bearer",
                "user": {
                    "id": 7,
                    "username": "jperez",
                    "email": "jperez@mindef.gob.pe",
                    "role": "analyst",
                    "is_active": True,
                    "created_at": "2026-01-15T14:32:00Z",
                    "last_login_at": "2026-02-01T09:10:00Z",
                },
            }
        }
    )


class ProfileUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[str] = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "jperez2",
                "email": "jperez2@mindef.gob.pe",
            }
        }
    )


class PasswordChange(BaseModel):
    current_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def _policy(cls, v: str) -> str:
        return check_password_policy(v)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "current_password": "ClaveSegura123!",
                "new_password": "NuevaClaveSegura456!",
            }
        }
    )


class RefreshRequest(BaseModel):
    refresh_token: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI3IiwidHlwZSI6InJlZnJlc2gifQ.1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d",
            }
        }
    )


class AuditLogOut(BaseModel):
    id: int
    user_id: Optional[int]
    username: Optional[str]
    action: str
    resource: Optional[str]
    detail: Optional[str]
    ip_address: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class AuditLogListResponse(BaseModel):
    logs: List[AuditLogOut]
    total: int
    page: int
    page_size: int
