import queue
from typing import Callable, Dict, Any, List

class SignalHub:
    """Thread-safe event dispatcher for communication between backend workers and PyWebView."""
    def __init__(self):
        self._listeners: List[Callable[[Dict[str, Any]], None]] = []
        self._log_queue: queue.Queue = queue.Queue(maxsize=1000)

    def subscribe(self, callback: Callable[[Dict[str, Any]], None]):
        if callback not in self._listeners:
            self._listeners.append(callback)

    def unsubscribe(self, callback: Callable[[Dict[str, Any]], None]):
        if callback in self._listeners:
            self._listeners.remove(callback)

    def emit(self, event_type: str, data: Any):
        payload = {"event": event_type, "data": data}
        # Push to log queue if it's a log event
        if event_type == "log":
            if self._log_queue.full():
                try:
                    self._log_queue.get_nowait()
                except queue.Empty:
                    pass
            self._log_queue.put(payload)

        for listener in self._listeners:
            try:
                listener(payload)
            except Exception:
                pass

    def get_recent_logs(self, limit: int = 50) -> List[Dict[str, Any]]:
        items = list(self._log_queue.queue)
        return items[-limit:]

signals = SignalHub()
