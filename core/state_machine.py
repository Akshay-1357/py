import time
from config import *

class StateMachine:
    def __init__(self, arduino, dashboard, timer, whatsapp):
        self.state = STATE_OFF
        self.arduino = arduino
        self.dashboard = dashboard
        self.timer = timer
        self.whatsapp = whatsapp # Add Whatsapp Output
        self.face_detected = False
        self.call_start_time = 0

    def handle_face(self, detected):
        if self.face_detected != detected:
            self.face_detected = detected
        
        # Timed state check (Emergency return to READY if in CALL for > 3s)
        if self.state == STATE_CALL:
            if time.time() - self.call_start_time >= 3:
                print("[STATE] CALL timeout reached (3s). Returning to READY.")
                self.process_event(EVENT_TIMEOUT_READY)

    def process_event(self, event):
        """
        Process incoming event and transition state.
        Returns True if state changed, False otherwise.
        """
        if not event:
            return False

        old_state = self.state
        new_state = old_state
        action_msg = event

        # Reset timer on user interaction events
        if event not in [EVENT_TIMEOUT_READY, EVENT_TIMEOUT_OFF]:
            self.timer.reset()

        # State Transitions
        if event == EVENT_RESET:
            new_state = STATE_OFF

        elif self.state == STATE_OFF:
            if event == EVENT_DOUBLE_CLAP:
                new_state = STATE_READY # Double clap -> READY

        elif self.state == STATE_READY:
            if event == EVENT_TIMEOUT_OFF:
                new_state = STATE_OFF
            elif event == EVENT_PALM_OPEN:
                new_state = STATE_CONTROL
            elif event == EVENT_VOICE_CALL: # "Call" -> CALL
                new_state = STATE_CALL
            elif event == EVENT_VOICE_EMERGENCY:
                new_state = STATE_EMERGENCY

        elif self.state == STATE_CONTROL:
            if event == EVENT_TIMEOUT_READY: # 10s inactivity -> READY
                new_state = STATE_READY
            elif event == EVENT_FIST: # Stop / return to READY
                new_state = STATE_READY 
            elif event == EVENT_SWIPE_LEFT or event == EVENT_SWIPE_RIGHT:
                pass 
            elif event == EVENT_VOICE_CALL:
                new_state = STATE_CALL
            elif event == EVENT_VOICE_EMERGENCY:
                new_state = STATE_EMERGENCY

        elif self.state == STATE_CALL:
            # Automatically returns to READY after 3s via handle_face check.
            # Also allow manual transition via timeout/reset event.
            if event == EVENT_TIMEOUT_READY:
                new_state = STATE_READY

        elif self.state == STATE_EMERGENCY:
            if event == EVENT_RESET: # Only RESET exits emergency
                new_state = STATE_OFF
        
        # Determine if transition happened
        if new_state != old_state:
            self.state = new_state
            self._on_transition(old_state, new_state)
            return True
        else:
            # Just update dashboard with event
            self.dashboard.update(self.state, self.face_detected, last_event=action_msg)
            return False

    def _on_transition(self, old_state, new_state):
        print(f"[STATE] {old_state} -> {new_state}")
        
        # Dashboard update
        self.dashboard.update(new_state, self.face_detected, f"State: {new_state}")
        
        # Arduino command
        cmd = None
        if new_state == STATE_READY:
            cmd = CMD_READY
        elif new_state == STATE_CONTROL:
            cmd = CMD_CONTROL
        elif new_state == STATE_CALL:
            cmd = CMD_CALL
            self.call_start_time = time.time() # Start 3s timer
            try:
                self.whatsapp.send_help_message() # Trigger WhatsApp once
            except Exception as e:
                print(f"⚠️ WhatsApp fire failed: {e}")
        elif new_state == STATE_EMERGENCY:
            cmd = CMD_EMERGENCY
        elif new_state == STATE_OFF:
            cmd = CMD_OFF
            
        if cmd:
            self.arduino.send(cmd)

