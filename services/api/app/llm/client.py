"""Guarded google-genai client with a circuit breaker.

RescueGrid by InitialCommitSiri. If Gemini fails (bad key, quota, network) the
breaker opens and callers fall back to mocks for the rest of the process, so a
broken key never adds seconds of latency per request.
"""

from __future__ import annotations

import logging
import os
import threading
import time

from app.config import get_settings

log = logging.getLogger(__name__)

_lock = threading.Lock()
_state = {"open_until": 0.0, "last_error": None}
COOL_OFF_S = 300
TRANSIENT_COOL_OFF_S = 60


def gemini_available() -> bool:
    s = get_settings()
    if not s.gemini_enabled:
        return False
    return time.time() >= _state["open_until"]


def _request_specific(exc: BaseException) -> bool:
    """400-class errors caused by one request (bad media, schema) must not disable Gemini for everyone."""
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    return code in (400, 413, 415)


def _transient(exc: BaseException) -> bool:
    """Overload, rate limit or timeout: retry Gemini sooner than after a hard failure."""
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    if code in (429, 500, 503, 504):
        return True
    name = type(exc).__name__.lower()
    return "timeout" in name or isinstance(exc, TimeoutError)


def generation_config(temperature: float):
    """GenerateContentConfig with a hard per-request timeout, so a slow model never stalls a report."""
    from google.genai import types

    timeout_ms = int(float(os.getenv("GEMINI_TIMEOUT_S") or 15) * 1000)
    return types.GenerateContentConfig(temperature=temperature, http_options=types.HttpOptions(timeout=timeout_ms))


def record_failure(exc: BaseException) -> None:
    if _request_specific(exc):
        with _lock:
            _state["last_error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
        log.warning("Gemini rejected one request (%s); falling back for this request only", type(exc).__name__)
        return
    cool = TRANSIENT_COOL_OFF_S if _transient(exc) else COOL_OFF_S
    with _lock:
        _state["open_until"] = time.time() + cool
        _state["last_error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
    log.warning("Gemini call failed; using mocks for %ss (%s)", cool, type(exc).__name__)


def record_success() -> None:
    with _lock:
        _state["open_until"] = 0.0
        _state["last_error"] = None


def status() -> dict:
    s = get_settings()
    return {
        "configured": bool(s.gemini_api_key),
        "mock_forced": s.mock_gemini,
        "available": gemini_available(),
        "model": s.gemini_model,
        "live_model": s.gemini_live_model,
        "last_error": _state["last_error"],
    }


def get_client():
    from google import genai

    return genai.Client(api_key=get_settings().gemini_api_key)
