from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
from app.db.types import pk_column


class AgentAbility(Base):
    __tablename__ = "agent_abilities"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True)
    ability_id: Mapped[str] = mapped_column(ForeignKey("abilities.id"), primary_key=True)
    model_override_id: Mapped[str | None] = mapped_column(ForeignKey("models.id"))


class AgentTool(Base):
    __tablename__ = "agent_tools"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True)
    tool_id: Mapped[str] = mapped_column(ForeignKey("tools.id"), primary_key=True)


class AgentMCP(Base):
    __tablename__ = "agent_mcps"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True)
    mcp_server_id: Mapped[str] = mapped_column(ForeignKey("mcp_servers.id"), primary_key=True)


class AgentA2A(Base):
    __tablename__ = "agent_a2as"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True)
    a2a_endpoint_id: Mapped[str] = mapped_column(ForeignKey("a2a_endpoints.id"), primary_key=True)


class Agent(Base):
    __tablename__ = "agents"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(255), nullable=False)
    goal: Mapped[str] = mapped_column(Text, nullable=False)
    backstory: Mapped[str] = mapped_column(Text, default="", nullable=False)
    primary_model_id: Mapped[str] = mapped_column(ForeignKey("models.id"), nullable=False)
    allow_delegation: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    memory_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    abilities: Mapped[list[AgentAbility]] = relationship(AgentAbility, cascade="all, delete-orphan")
    tools: Mapped[list[AgentTool]] = relationship(AgentTool, cascade="all, delete-orphan")
    mcps: Mapped[list[AgentMCP]] = relationship(AgentMCP, cascade="all, delete-orphan")
    a2as: Mapped[list[AgentA2A]] = relationship(AgentA2A, cascade="all, delete-orphan")
