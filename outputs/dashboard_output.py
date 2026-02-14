
from ui.dashboard_server import update_dashboard_state, add_dashboard_event

class DashboardOutput:
    def update(self, state, face_detected, last_event="None"):
        # Map state/events to the specific format if needed
        # For now, just pass through
        update_dashboard_state(state=state, face_detected=face_detected)
        
        if last_event and last_event != "None":
            add_dashboard_event(last_event, state=state)
