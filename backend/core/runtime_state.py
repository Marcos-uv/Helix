from dataclasses import dataclass
from threading import Lock
from typing import Literal
from backend.core.settings import get_settings

AccessProfile = Literal["private", "public"]

@dataclass
class RuntimeState:
    access_profile: AccessProfile = "private"
    muted: bool = False

_initial = get_settings()
_state = RuntimeState(muted=_initial.muted, access_profile=_initial.access_profile)
_lock = Lock()

def get_runtime_state() -> RuntimeState:
    with _lock:
        return RuntimeState(
            access_profile= _state.access_profile,
            muted= _state.muted,
        )
    
def set_access_profile(profile: AccessProfile) -> RuntimeState:
    if profile not in ("private", "public"):
        raise ValueError("access_profile inválido")
    
    with _lock:
        _state.access_profile = profile
        return RuntimeState(
            access_profile= _state.access_profile,
            muted= _state.muted,
        )
    
def set_muted(value: bool) -> RuntimeState:
    with _lock:
        _state.muted = value
        return RuntimeState(
            access_profile= _state.access_profile,
            muted= _state.muted
        )
