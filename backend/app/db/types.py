from __future__ import annotations
import uuid
from sqlalchemy import String
from sqlalchemy.orm import mapped_column


def new_id() -> str:
    return uuid.uuid4().hex


def pk_column():
    return mapped_column(String(32), primary_key=True, default=new_id)
