from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column


class Model(Base):
    __tablename__ = "models"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    model_id: Mapped[str] = mapped_column(String(120), nullable=False)
    base_url: Mapped[str | None] = mapped_column(String(255))
    api_key_ref: Mapped[str | None] = mapped_column(ForeignKey("secrets.id"))
    supports: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    pricing_hint: Mapped[dict | None] = mapped_column(JSON)
