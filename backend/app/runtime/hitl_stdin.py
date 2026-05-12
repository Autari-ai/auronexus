from __future__ import annotations

import builtins
import threading
from contextlib import contextmanager
from collections.abc import Generator

_orig_input = builtins.input
_local = threading.local()


@contextmanager
def redirect_human_input(provider: object) -> Generator[None, None, None]:
    """Replace ``builtins.input`` with ``provider`` for the calling thread only.

    CrewAI tasks configured with ``human_input=True`` call ``builtins.input()``
    to pause execution and request operator feedback.  This context manager
    swaps ``builtins.input`` with a thread-local-aware wrapper so that, within
    the worker thread that calls ``crew.kickoff``, every ``input()`` call is
    routed to ``provider`` instead of blocking on stdin.

    The thread-local design means concurrent worker threads each see their own
    provider without interfering with each other or with the main thread.

    DECISION: Using ``builtins.input`` replacement rather than OS-level stdin
    redirection because CrewAI resolves ``input`` at call time via the builtin
    namespace, making this the minimal-coupling intercept point.
    TRADE-OFF: ``builtins.input`` is a global — restoration in the ``finally``
    block is best-effort in a multi-threaded scenario.  For v1's single-runner
    design this is safe; a v2 refactor should use a per-thread override registry
    instead of the global builtin.

    Args:
        provider: A callable ``(prompt: str) -> str`` that handles operator
            input requests.  Called synchronously from the worker thread, so
            it may block until an operator responds.

    Yields:
        Nothing — used purely for its side effect.
    """
    setattr(_local, "provider", provider)
    builtins.input = _thread_aware_input
    try:
        yield
    finally:
        setattr(_local, "provider", None)
        # Restore the original builtin.  Safe in our single-runner setup.
        # See TRADE-OFF note above for the multi-thread caveat.
        builtins.input = _orig_input


def _thread_aware_input(prompt: str = "") -> str:
    """Dispatch ``input()`` to the thread-local provider or the original builtin.

    Args:
        prompt: The prompt string forwarded from the caller (e.g. CrewAI).

    Returns:
        The string returned by the active provider, or the original
        ``builtins.input`` result if no provider is registered for this thread.
    """
    provider = getattr(_local, "provider", None)
    if provider is None:
        return _orig_input(prompt)
    return provider(prompt)
