from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column


class CrewAgent(Base):
    __tablename__ = "crew_agents"
    crew_id: Mapped[str] = mapped_column(ForeignKey("crews.id", ondelete="CASCADE"), primary_key=True)
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id"), primary_key=True)


class Crew(Base):
    __tablename__ = "crews"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    process: Mapped[str] = mapped_column(String(20), default="sequential", nullable=False)
    manager_model_id: Mapped[str | None] = mapped_column(ForeignKey("models.id"))
    task_order: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    memory_config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
