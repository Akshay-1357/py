
import time
from config import TIMEOUT_TO_READY, TIMEOUT_TO_OFF, EVENT_TIMEOUT_READY, EVENT_TIMEOUT_OFF

class InactivityTimer:
    def __init__(self, event_bus):
        self.last_activity_time = time.time()
        self.event_bus = event_bus
        self._sent_ready = False
        self._sent_off = False

    def reset(self):
        """Call this whenever a user interacts."""
        self.last_activity_time = time.time()
        self._sent_ready = False
        self._sent_off = False

    def check(self):
        """Check timers and emit events if needed. Call this in main loop."""
        elapsed = time.time() - self.last_activity_time

        if elapsed > TIMEOUT_TO_OFF and not self._sent_off:
            self.event_bus.put(EVENT_TIMEOUT_OFF)
            self._sent_off = True
        elif elapsed > TIMEOUT_TO_READY and not self._sent_ready and not self._sent_off:
            self.event_bus.put(EVENT_TIMEOUT_READY)
            self._sent_ready = True
