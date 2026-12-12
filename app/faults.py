"""Thread-safe holder for the currently injected fault."""

import threading
from dataclasses import dataclass, field


@dataclass
class FaultState:
    latency_ms: int = 0
    error_rate: float = 0.0
    db_down: bool = False
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)

    def set(self, latency_ms: int, error_rate: float, db_down: bool) -> None:
        with self._lock:
            self.latency_ms = latency_ms
            self.error_rate = error_rate
            self.db_down = db_down

    def clear(self) -> None:
        self.set(0, 0.0, False)

    def as_dict(self) -> dict:
        with self._lock:
            return {"latency_ms": self.latency_ms, "error_rate": self.error_rate,
                    "db_down": self.db_down}
