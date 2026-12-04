"""
API de Registro de Usuarios con FastAPI
"""

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
import re

# Inicializar la aplicación FastAPI
app = FastAPI(
    title="API de Registro de Usuarios",
    description="Endpoint para registrar nuevos usuarios con validación robusta",
    version="1.0.0"
)

# Almacenamiento en memoria (simulando una base de datos)
# En producción, se debería usar una base de datos real
usuarios_db: dict = {}


# --- Modelos Pydantic ---

class UsuarioCreate(BaseModel):
    """Modelo para la creación de un nuevo usuario."""
    nombre: str
    email: EmailStr
    password: str
    rol: str = "usuario"

    @field_validator("nombre")
    @classmethod
    def validar_nombre(cls, v: str) -> str:
        """Valida que el nombre no esté vacío y tenga longitud mínima."""
        if not v or not v.strip():
            raise ValueError("El nombre no puede estar vacío")
        if len(v.strip()) < 2:
            raise ValueError("El nombre debe tener al menos 2 caracteres")
        return v.strip()

    @field_validator("password")
    @classmethod
    def validar_password(cls, v: str) -> str:
        """Valida que la contraseña tenga al menos 8 caracteres."""
        if len(v) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres")
        return v

    @field_validator("rol")
    @classmethod
    def validar_rol(cls, v: str) -> str:
        """Valida que el rol sea 'usuario' o 'admin'."""
        roles_permitidos = ["usuario", "admin"]
        if v not in roles_permitidos:
            raise ValueError(f"El rol debe ser uno de: {roles_permitidos}")
        return v


class UsuarioResponse(BaseModel):
    """Modelo para la respuesta exitosa de registro."""
    id: int
    nombre: str
    email: str
    rol: str
    message: str


class ErrorDetail(BaseModel):
    """Modelo para detalles de error."""
    detail: str


# --- Endpoints ---

@app.post(
    "/usuarios",
    response_model=UsuarioResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un nuevo usuario",
    description="Registra un nuevo usuario en el sistema. El email debe ser único."
)
def registrar_usuario(usuario: UsuarioCreate):
    """
    Registra un nuevo usuario.

    - **nombre**: Nombre del usuario (mínimo 2 caracteres)
    - **email**: Correo electrónico válido y único
    - **password**: Contraseña de al menos 8 caracteres
    - **rol**: Rol del usuario, por defecto 'usuario'. Solo puede ser 'usuario' o 'admin'

    Retorna:
        UsuarioResponse con los datos del usuario registrado y un mensaje de éxito.

    Excepciones:
        400: Si los datos de entrada son inválidos.
        409: Si el email ya está registrado.
    """
    # Verificar si el email ya existe
    email_normalizado = usuario.email.lower()
    for existing_user in usuarios_db.values():
        if existing_user["email"].lower() == email_normalizado:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El email '{usuario.email}' ya está registrado"
            )

    # Generar un ID único para el usuario
    nuevo_id = max(usuarios_db.keys(), default=0) + 1

    # Guardar el usuario en la base de datos simulada
    # Nota: En producción, la contraseña debería ser hasheada (ej. con bcrypt)
    usuarios_db[nuevo_id] = {
        "id": nuevo_id,
        "nombre": usuario.nombre,
        "email": usuario.email,
        "password": usuario.password,  # En producción: hash de la contraseña
        "rol": usuario.rol
    }

    return UsuarioResponse(
        id=nuevo_id,
        nombre=usuario.nombre,
        email=usuario.email,
        rol=usuario.rol,
        message="Usuario registrado exitosamente"
    )


@app.get(
    "/usuarios",
    summary="Listar todos los usuarios",
    description="Retorna la lista de todos los usuarios registrados."
)
def listar_usuarios():
    """Retorna todos los usuarios registrados (sin contraseñas)."""
    usuarios = [
        {
            "id": u["id"],
            "nombre": u["nombre"],
            "email": u["email"],
            "rol": u["rol"]
        }
        for u in usuarios_db.values()
    ]
    return {"usuarios": usuarios, "total": len(usuarios)}


@app.get(
    "/usuarios/{usuario_id}",
    summary="Obtener un usuario por ID",
    description="Retorna los datos de un usuario específico por su ID."
)
def obtener_usuario(usuario_id: int):
    """Retorna un usuario por su ID."""
    if usuario_id not in usuarios_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuario con ID {usuario_id} no encontrado"
        )
    u = usuarios_db[usuario_id]
    return {
        "id": u["id"],
        "nombre": u["nombre"],
        "email": u["email"],
        "rol": u["rol"]
    }


# --- Manejo de errores global ---

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """Maneja excepciones HTTP de forma consistente."""
    return {
        "status_code": exc.status_code,
        "detail": exc.detail
    }
