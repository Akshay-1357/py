
import queue
import threading

class EventBus:
    def __init__(self):
        self._queue = queue.Queue()

    def put(self, event):
        """Add an event to the queue. Safe to call from any thread."""
        self._queue.put(event)

    def get(self):
        """Get the next event. Returns None if empty."""
        try:
            return self._queue.get_nowait()
        except queue.Empty:
            return None

# Global instance
event_bus = EventBus()
