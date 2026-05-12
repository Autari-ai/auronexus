from sqlalchemy import JSON, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column

ABILITY_KINDS = ("writing", "thinking", "vision", "listening",
                 "speaking", "memorising", "access", "custom")


class Ability(Base):
    __tablename__ = "abilities"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    default_model_id: Mapped[str | None] = mapped_column(ForeignKey("models.id"))
    required_supports: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
