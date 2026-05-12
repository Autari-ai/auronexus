from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column

TOOL_KINDS = ("builtin_crewai", "python_callable", "mcp_tool_ref")


class Tool(Base):
    __tablename__ = "tools"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(40), nullable=False)
    mcp_server_id: Mapped[str | None] = mapped_column(ForeignKey("mcp_servers.id"))
    mcp_tool_name: Mapped[str | None] = mapped_column(String(120))
    config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
