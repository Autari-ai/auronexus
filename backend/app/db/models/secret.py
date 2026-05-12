from sqlalchemy import LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column


class Secret(Base):
    __tablename__ = "secrets"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    encrypted_value: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
