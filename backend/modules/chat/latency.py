"""Request-scoped chat timings, without logging conversation contents."""
from contextvars import ContextVar
from functools import wraps
import logging
from time import perf_counter
from uuid import uuid4

_trace = ContextVar("chat_latency", default=None)
logger = logging.getLogger(__name__)


def mark(name):
    trace = _trace.get()
    if trace is not None and name not in trace:
        trace[name] = round((perf_counter() - trace["started"]) * 1000, 1)


def record(**values):
    trace = _trace.get()
    if trace is not None:
        trace.update(values)


def measured_chat(function):
    @wraps(function)
    async def wrapped(*args, **kwargs):
        request = args[0] if args else kwargs.get("request")
        trace = {"started": perf_counter(), "request_id": getattr(request, "request_id", None) or uuid4().hex}
        token = _trace.set(trace)
        failed = True
        try:
            result = await function(*args, **kwargs)
            failed = False
            mark("total_ms")
            timings = {key: value for key, value in trace.items() if key != "started"}
            if isinstance(result, dict):
                result["timings"] = timings
            return result
        finally:
            mark("total_ms")
            from backend.core.session_monitor import session
            session.chat(trace, failed)
            logger.info("latency chat %s", {k: v for k, v in trace.items() if k != "started"})
            _trace.reset(token)
    return wrapped
