import hashlib
import hmac
import os
import secrets
from datetime import datetime, timezone
from typing import Optional

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
from pydantic import BaseModel, Field


load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")


class UsuarioCriacao(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)


class UsuarioAtualizacao(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=120)
    email: Optional[str] = Field(None, min_length=3, max_length=254)
    password: Optional[str] = Field(None, min_length=8, max_length=128)


class UsuarioLogin(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)


class UsuarioResposta(BaseModel):
    id: int
    name: str
    email: str
    creation_date: datetime


def conectar():
    if not DATABASE_URL:
        raise RuntimeError("Defina a variável de ambiente DATABASE_URL")
    return psycopg2.connect(DATABASE_URL)


def inicializar_banco() -> None:
    with conectar() as conexao:
        with conexao.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS usuarios (
                    id BIGSERIAL PRIMARY KEY,
                    name VARCHAR(120) NOT NULL,
                    email VARCHAR(254) NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    is_admin BOOLEAN NOT NULL DEFAULT FALSE,
                    creation_date TIMESTAMPTZ NOT NULL
                )
                """
            )


def normalizar_email(email: str) -> str:
    return email.strip().lower()


def gerar_hash_senha(senha: str) -> str:
    salt = secrets.token_bytes(16)
    derivada = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt, 120_000)
    return f"{salt.hex()}${derivada.hex()}"


def verificar_senha(senha: str, senha_hash: str) -> bool:
    try:
        salt_hex, derivada_hex = senha_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        derivada = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt, 120_000)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(derivada.hex(), derivada_hex)


def usuario_publico(usuario: dict) -> dict:
    return {
        "id": usuario["id"],
        "name": usuario["name"],
        "email": usuario["email"],
        "creation_date": usuario["creation_date"],
    }


def criar_usuario(dados: UsuarioCriacao) -> dict:
    nome = dados.name.strip()
    email = normalizar_email(dados.email)
    if not nome or "@" not in email:
        raise ValueError("Nome e e-mail são obrigatórios e válidos")

    try:
        with conectar() as conexao:
            with conexao.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    """
                    INSERT INTO usuarios (name, email, password_hash, creation_date)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id, name, email, creation_date
                    """,
                    (
                        nome,
                        email,
                        gerar_hash_senha(dados.password),
                        datetime.now(timezone.utc),
                    ),
                )
                usuario = cursor.fetchone()
    except psycopg2.IntegrityError as erro:
        raise ValueError("E-mail já cadastrado") from erro

    return usuario_publico(usuario)


def buscar_usuario(usuario_id: int) -> Optional[dict]:
    with conectar() as conexao:
        with conexao.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT id, name, email, creation_date FROM usuarios WHERE id = %s",
                (usuario_id,),
            )
            usuario = cursor.fetchone()
    return usuario_publico(usuario) if usuario else None


def listar_usuarios() -> list[dict]:
    with conectar() as conexao:
        with conexao.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("SELECT id, name, email, creation_date FROM usuarios ORDER BY id")
            usuarios = cursor.fetchall()
    return [usuario_publico(usuario) for usuario in usuarios]


def atualizar_usuario(usuario_id: int, dados: UsuarioAtualizacao) -> Optional[dict]:
    if hasattr(dados, "model_dump"):
        valores = dados.model_dump(exclude_unset=True)
    else:
        valores = dados.dict(exclude_unset=True)
    if not valores:
        return buscar_usuario(usuario_id)
    if "name" in valores:
        valores["name"] = valores["name"].strip()
    if "email" in valores:
        valores["email"] = normalizar_email(valores["email"])
    if "password" in valores:
        valores["password_hash"] = gerar_hash_senha(valores.pop("password"))

    try:
        with conectar() as conexao:
            with conexao.cursor(cursor_factory=RealDictCursor) as cursor:
                campos = ", ".join(f"{campo} = %s" for campo in valores)
                cursor.execute(
                    f"UPDATE usuarios SET {campos} WHERE id = %s RETURNING id, name, email, creation_date",
                    [*valores.values(), usuario_id],
                )
                usuario = cursor.fetchone()
    except psycopg2.IntegrityError as erro:
        raise ValueError("E-mail já cadastrado") from erro
    return usuario_publico(usuario)


def excluir_usuario(usuario_id: int) -> bool:
    with conectar() as conexao:
        with conexao.cursor() as cursor:
            cursor.execute("DELETE FROM usuarios WHERE id = %s", (usuario_id,))
            return cursor.rowcount > 0


def autenticar_usuario(email: str, senha: str) -> Optional[dict]:
    with conectar() as conexao:
        with conexao.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("SELECT * FROM usuarios WHERE email = %s", (normalizar_email(email),))
            usuario = cursor.fetchone()
    if not usuario or not verificar_senha(senha, usuario["password_hash"]):
        return None
    return usuario_publico(usuario)

