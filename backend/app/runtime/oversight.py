from __future__ import annotations

import threading
import time
from typing import Callable

from sqlalchemy.orm import sessionmaker

from app.db.models.oversight_item import OversightItem
from app.db.models.task import Task
from app.runtime.event_bridge import EventRecorder

# in-memory map of pending HITL items → Event objects that block the worker thread
_pending: dict[str, "_Pending"] = {}
_lock = threading.Lock()


class _Pending:
    def __init__(self) -> None:
        self.event = threading.Event()
        self.decision: str | None = None
        self.revised_output: str | None = None


def oversight_callback_for(
    task_row: Task,
    run_id: str,
    recorder: EventRecorder,
    sessions: sessionmaker,
) -> Callable:
    """Return a CrewAI task callback that enforces the configured oversight mode.

    HITL: blocks the worker thread until an operator approves or rejects the
    item via the oversight REST API.  HOTL: persists the item for post-run
    review (optionally auto-approving after ``auto_approve_after_sec``).
    HOOTL: passes through immediately with no persistence.

    Args:
        task_row: The Task ORM row whose oversight settings apply.
        run_id: The active Run primary key, used to link OversightItems.
        recorder: EventRecorder for emitting lifecycle events.
        sessions: SQLAlchemy sessionmaker for DB writes.

    Returns:
        A callable ``(output) -> str`` suitable for CrewAI's ``Task.callback``.
    """
    mode = task_row.oversight_mode
    task_id = task_row.id
    auto_approve = task_row.auto_approve_after_sec

    def _callback(output: object) -> str:
        text = str(output)

        if mode == "HOOTL":
            return text

        with sessions() as s:
            item = OversightItem(
                run_id=run_id,
                task_id=task_id,
                mode=mode,
                state="pending",
                draft_output=text,
            )
            s.add(item)
            s.commit()
            s.refresh(item)
            item_id = item.id

        recorder.emit(
            "oversight.pending",
            {"oversight_item_id": item_id, "mode": mode, "task_id": task_id},
        )

        if mode == "HITL":
            pending = _Pending()
            with _lock:
                _pending[item_id] = pending
            pending.event.wait()
            with _lock:
                _pending.pop(item_id, None)
            if pending.decision == "rejected":
                recorder.emit("oversight.rejected", {"oversight_item_id": item_id})
                raise RuntimeError("Operator rejected task output")
            recorder.emit("oversight.approved", {"oversight_item_id": item_id})
            return pending.revised_output or text

        # HOTL: post-run review, optional auto-approve timer
        if auto_approve:
            def _expire() -> None:
                time.sleep(auto_approve)
                with sessions() as s:
                    it = s.get(OversightItem, item_id)
                    if it and it.state == "pending":
                        it.state = "timed_out"
                        s.commit()
                        recorder.emit(
                            "oversight.timed_out",
                            {"oversight_item_id": item_id},
                        )

            threading.Thread(target=_expire, daemon=True).start()

        return text

    return _callback


def resolve_pending(
    item_id: str,
    *,
    decision: str,
    revised_output: str | None,
) -> bool:
    """Unblock a HITL-waiting worker thread for the given oversight item.

    Args:
        item_id: Primary key of the OversightItem row.
        decision: ``"approved"`` or ``"rejected"``.
        revised_output: Optional operator-supplied replacement text.

    Returns:
        ``True`` if a waiting thread was found and unblocked, ``False`` if the
        item was not pending (already resolved or never HITL).
    """
    with _lock:
        p = _pending.get(item_id)
    if not p:
        return False
    p.decision = decision
    p.revised_output = revised_output
    p.event.set()
    return True
