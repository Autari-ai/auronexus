from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column

A2A_DIRECTIONS = ("client", "server")


class A2AEndpoint(Base):
    __tablename__ = "a2a_endpoints"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    direction: Mapped[str] = mapped_column(String(10), nullable=False)
    agent_card_url: Mapped[str | None] = mapped_column(String(500))
    public_url: Mapped[str | None] = mapped_column(String(500))
    timeout_sec: Mapped[int] = mapped_column(Integer, default=120, nullable=False)
    max_turns: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    auth_ref: Mapped[str | None] = mapped_column(ForeignKey("secrets.id"))
