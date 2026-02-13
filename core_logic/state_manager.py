
INIT = "INIT"
IDLE = "IDLE"  # = READY mode for Arduino ('W')
INITIALIZING = "INITIALIZING"
SCANNING = "SCANNING" # = CONTORL mode ('S')
COMPLETED = "COMPLETED"
STOPPING = "STOPPING"
STOPPED = "STOPPED"
EMERGENCY = "EMERGENCY" # = EMERGENCY ('E')
CALL = "CALL" # = CALL DOCTOR ('C')


class StateManager:
    """
    Central authority for managing system state.
    All modules (voice, gesture, dashboard, hardware)
    must read/update state ONLY through this class.
    """

    def __init__(self):
        self._state = INIT
        self._face_detected = False
        self._arduino_controller = None

    def set_arduino_controller(self, controller):
        self._arduino_controller = controller

    def set_face_detected(self, detected: bool):
        self._face_detected = detected

    def is_face_detected(self):
        return self._face_detected

    def get_state(self):
        return self._state

    def set_state(self, new_state):
        valid_states = [
            INIT,
            IDLE,
            INITIALIZING,
            SCANNING,
            COMPLETED,
            STOPPING,
            STOPPED,
            EMERGENCY,
            CALL
        ]

        if new_state in valid_states:
            if self._state != new_state:
                previous_state = self._state
                self._state = new_state
                self._handle_arduino_transition(previous_state, new_state)
            return True
        return False

    def _handle_arduino_transition(self, previous_state, new_state):
        """
        Sends hardware commands based on state transitions.
        """
        if not self._arduino_controller:
            return

        command = None

        if new_state == IDLE:
            # READY mode
            command = 'W'
        elif new_state == SCANNING:
            # CONTROL / Surgery mode
            command = 'S'
        elif new_state == CALL:
            # CALL Nurse
            command = 'C'
        elif new_state == EMERGENCY:
            # EMERGENCY
            command = 'E'
        elif new_state in [STOPPED, INIT]:
            # RESET / OFF
            command = 'R'
        
        # If transitioning FROM Scanning/Emergency to something else (e.g. STOPPING->IDLE), 
        # ensure we send the appropriate 'W' (Ready) or 'R' (Reset) signal.

        if command:
            print(f"[STATE] {previous_state} -> {new_state} | Arduino: {command}")
            self._arduino_controller.send(command)

    def reset(self):
        self.set_state(IDLE)

state_manager_instance = StateManager()