"""Secrets CRUD: stores API keys, bearer tokens, and headers encrypted at rest.

Plaintext values pass through `state.secrets.encrypt` on write. Read endpoints
NEVER return the plaintext — only `id`, `name`, and `kind`. Decryption happens
internally during runtime when the runner needs to authenticate against an LLM
or MCP server.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import AppState
from app.db.models.secret import Secret


class SecretIn(BaseModel):
    name: str
    kind: str = Field(pattern=r"^(api_key|bearer|header)$")
    value: str  # plaintext — encrypted before persistence; never echoed back


class SecretOut(BaseModel):
    id: str
    name: str
    kind: str


def build_secrets_router(state: AppState) -> APIRouter:
    router = APIRouter(prefix="/api/secrets", tags=["secrets"])

    def _require():
        if state.sessions is None or state.secrets is None:
            raise HTTPException(status_code=status.HTTP_423_LOCKED, detail="Vault locked")

    @router.get("", response_model=list[SecretOut])
    def list_secrets() -> list[SecretOut]:
        _require()
        with state.sessions() as s:
            return [
                SecretOut(id=row.id, name=row.name, kind=row.kind)
                for row in s.execute(select(Secret)).scalars()
            ]

    @router.post("", response_model=SecretOut, status_code=status.HTTP_201_CREATED)
    def create_secret(payload: SecretIn) -> SecretOut:
        _require()
        encrypted = state.secrets.encrypt(payload.value)
        with state.sessions() as s:
            row = Secret(name=payload.name, kind=payload.kind, encrypted_value=encrypted)
            s.add(row); s.commit(); s.refresh(row)
            return SecretOut(id=row.id, name=row.name, kind=row.kind)

    @router.put("/{secret_id}", response_model=SecretOut)
    def update_secret(secret_id: str, payload: SecretIn) -> SecretOut:
        _require()
        encrypted = state.secrets.encrypt(payload.value)
        with state.sessions() as s:
            row = s.get(Secret, secret_id)
            if not row:
                raise HTTPException(status_code=404)
            row.name = payload.name
            row.kind = payload.kind
            row.encrypted_value = encrypted
            s.commit(); s.refresh(row)
            return SecretOut(id=row.id, name=row.name, kind=row.kind)

    @router.delete("/{secret_id}", status_code=status.HTTP_204_NO_CONTENT, response_model=None)
    def delete_secret(secret_id: str) -> None:
        _require()
        with state.sessions() as s:
            row = s.get(Secret, secret_id)
            if not row:
                raise HTTPException(status_code=404)
            s.delete(row); s.commit()

    return router
