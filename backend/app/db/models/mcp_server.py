from datetime import datetime
from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column

MCP_TRANSPORTS = ("stdio", "sse", "streamable_http")


class MCPServer(Base):
    __tablename__ = "mcp_servers"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    transport: Mapped[str] = mapped_column(String(20), nullable=False)
    command: Mapped[str | None] = mapped_column(String(255))
    args: Mapped[list | None] = mapped_column(JSON)
    env: Mapped[dict | None] = mapped_column(JSON)
    url: Mapped[str | None] = mapped_column(String(255))
    headers: Mapped[dict | None] = mapped_column(JSON)
    auth_ref: Mapped[str | None] = mapped_column(ForeignKey("secrets.id"))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_health_check: Mapped[datetime | None] = mapped_column(DateTime)
    available_tools: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
