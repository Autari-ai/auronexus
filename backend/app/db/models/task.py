from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
from app.db.types import pk_column


class TaskAbility(Base):
    __tablename__ = "task_abilities"
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True)
    ability_id: Mapped[str] = mapped_column(ForeignKey("abilities.id"), primary_key=True)


class TaskTool(Base):
    __tablename__ = "task_tools"
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True)
    tool_id: Mapped[str] = mapped_column(ForeignKey("tools.id"), primary_key=True)


class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    expected_output: Mapped[str] = mapped_column(Text, default="", nullable=False)
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id"), nullable=False)
    context_task_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    async_execution: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    schedule_kind: Mapped[str] = mapped_column(String(20), default="manual", nullable=False)
    cron_expr: Mapped[str | None] = mapped_column(String(120))
    interval_sec: Mapped[int | None] = mapped_column(Integer)
    event_name: Mapped[str | None] = mapped_column(String(120))
    oversight_mode: Mapped[str] = mapped_column(String(10), default="HOOTL", nullable=False)
    checkpoint_label: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    rationale: Mapped[str] = mapped_column(Text, default="", nullable=False)
    auto_approve_after_sec: Mapped[int | None] = mapped_column(Integer)
    required_abilities: Mapped[list[TaskAbility]] = relationship(TaskAbility, cascade="all, delete-orphan")
    tools_override: Mapped[list[TaskTool]] = relationship(TaskTool, cascade="all, delete-orphan")
