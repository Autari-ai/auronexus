from __future__ import annotations

import inspect
from typing import Any, Type, TypeVar

from fastapi import APIRouter, Body, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.db.base import Base

TModel = TypeVar("TModel", bound=Base)
TIn = TypeVar("TIn", bound=BaseModel)
TOut = TypeVar("TOut", bound=BaseModel)


def build_crud_router(
    *,
    prefix: str,
    tag: str,
    model: Type[TModel],
    schema_in: Type[TIn],
    schema_out: Type[TOut],
    session_factory: sessionmaker,
    pk_attr: str = "id",
) -> APIRouter:
    """Generate a REST router that exposes list/create/read/update/delete.

    The caller supplies the SQLAlchemy model, a Pydantic input schema (the
    POST/PUT body), an output schema, and the request-scoped session factory.

    DECISION: Endpoint functions are built with explicit ``__annotations__``
    pointing at the concrete runtime types so that FastAPI's dependency
    injection can correctly classify parameters (body vs path vs query).
    Without this, FastAPI sees closure variables instead of resolvable type
    annotations and misclassifies body parameters as query parameters.
    TRADE-OFF: Slightly more boilerplate than simple ``payload: schema_in``,
    but necessary for correctness in a factory pattern.
    """

    router = APIRouter(prefix=prefix, tags=[tag])

    def _get_or_404(session: Any, pk: Any) -> Any:
        instance = session.get(model, pk)
        if instance is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        return instance

    # --- list ---

    @router.get("", response_model=list[schema_out])
    def list_items() -> list[Any]:
        with session_factory() as session:
            return list(session.execute(select(model)).scalars())

    # --- create ---
    # DECISION: Use inspect.Parameter to inject a correctly-typed ``payload``
    # parameter into the create/update closures so FastAPI resolves it as a
    # JSON request body rather than a query parameter.

    def _create(payload: Any) -> Any:
        with session_factory() as session:
            instance = model(**payload.model_dump())
            session.add(instance)
            session.commit()
            session.refresh(instance)
            return instance

    _create.__annotations__ = {"payload": schema_in, "return": schema_out}
    _create.__signature__ = inspect.Signature(  # type: ignore[attr-defined]
        parameters=[
            inspect.Parameter(
                "payload",
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
                annotation=schema_in,
            )
        ],
        return_annotation=schema_out,
    )
    router.add_api_route(
        "",
        _create,
        methods=["POST"],
        response_model=schema_out,
        status_code=status.HTTP_201_CREATED,
    )

    # --- read ---

    @router.get("/{item_id}", response_model=schema_out)
    def read_item(item_id: str) -> Any:
        with session_factory() as session:
            return _get_or_404(session, item_id)

    # --- update ---

    def _update(item_id: str, payload: Any) -> Any:
        with session_factory() as session:
            instance = _get_or_404(session, item_id)
            for k, v in payload.model_dump().items():
                setattr(instance, k, v)
            session.commit()
            session.refresh(instance)
            return instance

    _update.__annotations__ = {
        "item_id": str,
        "payload": schema_in,
        "return": schema_out,
    }
    _update.__signature__ = inspect.Signature(  # type: ignore[attr-defined]
        parameters=[
            inspect.Parameter(
                "item_id",
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
                annotation=str,
            ),
            inspect.Parameter(
                "payload",
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
                annotation=schema_in,
            ),
        ],
        return_annotation=schema_out,
    )
    router.add_api_route(
        "/{item_id}",
        _update,
        methods=["PUT"],
        response_model=schema_out,
    )

    # --- delete ---

    @router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT, response_model=None)
    def delete_item(item_id: str) -> None:
        with session_factory() as session:
            instance = _get_or_404(session, item_id)
            session.delete(instance)
            session.commit()

    return router
